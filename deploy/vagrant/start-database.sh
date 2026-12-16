#!/usr/bin/env bash
# Step 3 of the VM setup (see Vagrantfile): starts PostgreSQL in Docker.
#
# The database runs OUTSIDE of K3s, as a plain Docker container with a
# named volume. That way it does not depend on the cluster: K3s can be
# reinstalled or reset without touching the measurements.
#
# Runs as root inside the VM. Safe to repeat.
#
# Environment variable (set by the Vagrantfile):
#   VM_IP  the database listens only on this address

set -euo pipefail

: "${VM_IP:?VM_IP is missing}"

SECRETS_FILE=/etc/mowato/secrets.env
DATABASE_ENV=/etc/mowato/database.env
CONTAINER=mowato-db
VOLUME=mowato-db-data
# Same major version as in the CI (.github/workflows/ci.yml).
IMAGE=postgres:17

umask 077

if ! command -v docker >/dev/null 2>&1; then
    echo "==> Installing Docker"
    # docker.io is the Docker package of Ubuntu itself, no extra source needed.
    apt-get update -q
    DEBIAN_FRONTEND=noninteractive apt-get install -y -q docker.io
fi
systemctl enable --now docker

if [ ! -f "${SECRETS_FILE}" ]; then
    echo "${SECRETS_FILE} is missing. Run create-secrets.sh first." >&2
    exit 1
fi

# Only the values the container needs, in a file only root can read.
# --env-file keeps the password out of the process list.
password=$(grep '^POSTGRES_PASSWORD=' "${SECRETS_FILE}" | cut -d= -f2-)
cat > "${DATABASE_ENV}" <<EOF
POSTGRES_USER=mowato
POSTGRES_DB=mowato
POSTGRES_PASSWORD=${password}
EOF

if docker container inspect "${CONTAINER}" >/dev/null 2>&1; then
    echo "==> Container ${CONTAINER} exists, starting it if it is stopped."
    docker start "${CONTAINER}" >/dev/null
else
    echo "==> Starting ${CONTAINER} (${IMAGE})"
    # --restart unless-stopped: Docker starts the database again after a
    #   reboot of the VM.
    # -v: the data lives in the named volume, not in the container. A new
    #   container (e.g. a newer image) finds the old data again.
    # -p VM_IP:5432:5432: reachable for the backend in K3s via the VM
    #   address. Port 5432 is not published to other networks.
    docker run --detach --name "${CONTAINER}" \
        --restart unless-stopped \
        --env-file "${DATABASE_ENV}" \
        -v "${VOLUME}:/var/lib/postgresql/data" \
        -p "${VM_IP}:5432:5432" \
        "${IMAGE}"
fi

echo "Waiting for the database ..."
for _ in $(seq 1 30); do
    if docker exec "${CONTAINER}" pg_isready -U mowato -d mowato >/dev/null 2>&1; then
        echo "Database is ready (${VM_IP}:5432, volume ${VOLUME})."
        exit 0
    fi
    sleep 2
done
echo "The database did not become ready. Look at: docker logs ${CONTAINER}" >&2
exit 1
