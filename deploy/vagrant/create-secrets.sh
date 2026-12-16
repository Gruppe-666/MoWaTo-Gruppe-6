#!/usr/bin/env bash
# Step 2 of the VM setup (see Vagrantfile): creates passwords and keys.
#
# Runs as root inside the VM. Safe to repeat: existing values are kept.
# That matters, because the database keeps its password from the first
# start; a new password would lock the backend out.
#
# Where the values end up:
#   /etc/mowato/secrets.env       all values, only root can read it
#   Secret mowato-secrets in K3s  only the MOWATO_* values for the backend
#                                 and the frontend (envFrom)
#   Secret mowato-frontend-auth   login (admin + FRONTEND_PASSWORD) for the
#                                 frontend in the browser
#
# The values are never printed. How to read one, e.g. the client key for
# the config.json of the clients: docs/Deployment.md.
#
# Environment variable (set by the Vagrantfile):
#   VM_IP  address of the VM; the backend reaches the database there

set -euo pipefail

: "${VM_IP:?VM_IP is missing}"

SECRETS_FILE=/etc/mowato/secrets.env

# umask 077: new files can only be read by their owner (root).
umask 077
mkdir -p /etc/mowato

# 24 random bytes as 48 hex characters. Hex only has 0-9 and a-f, so the
# value can never break the database URL (unlike @, / or :).
random_value() {
    openssl rand -hex 24
}

if [ -f "${SECRETS_FILE}" ]; then
    echo "==> ${SECRETS_FILE} exists, keeping the values."
else
    echo "==> Creating new random values in ${SECRETS_FILE}"
    password=$(random_value)
    cat > "${SECRETS_FILE}" <<EOF
POSTGRES_PASSWORD=${password}
MOWATO_DATABASE_URL=postgresql://mowato:${password}@${VM_IP}:5432/mowato
MOWATO_CLIENT_KEY=$(random_value)
MOWATO_READ_KEY=$(random_value)
EOF
fi

# The namespace must exist before the secret can be put into it.
# "--dry-run=client -o yaml | kubectl apply" creates it only if it is missing.
kubectl create namespace mowato --dry-run=client -o yaml | kubectl apply -f -

# The pods only get the MOWATO_* values, not the database admin password.
# A temporary file instead of --from-literal: values on the command line
# would be visible to every user of the VM in the process list.
pod_values=$(mktemp)
trap 'rm -f "${pod_values}"' EXIT
grep '^MOWATO_' "${SECRETS_FILE}" > "${pod_values}"

kubectl create secret generic mowato-secrets --namespace mowato \
    --from-env-file="${pod_values}" --dry-run=client -o yaml \
    | kubectl apply -f -

echo "Secret mowato-secrets is ready."

# Login for the frontend (Traefik basic auth, see deploy/k3s/50-frontend.yaml).
# The password is kept in the same root-only file, but without the MOWATO_
# prefix, so it never reaches a pod as an environment variable.
# "grep -q || echo >>" adds it also to a secrets.env from an older setup.
if ! grep -q '^FRONTEND_PASSWORD=' "${SECRETS_FILE}"; then
    echo "FRONTEND_PASSWORD=$(random_value)" >> "${SECRETS_FILE}"
fi

# Again files instead of --from-literal, so the password is not visible
# in the process list.
auth_dir=$(mktemp -d)
trap 'rm -f "${pod_values}"; rm -rf "${auth_dir}"' EXIT
printf 'admin' > "${auth_dir}/username"
grep '^FRONTEND_PASSWORD=' "${SECRETS_FILE}" | cut -d= -f2- | tr -d '\n' \
    > "${auth_dir}/password"

kubectl create secret generic mowato-frontend-auth --namespace mowato \
    --type=kubernetes.io/basic-auth \
    --from-file=username="${auth_dir}/username" \
    --from-file=password="${auth_dir}/password" \
    --dry-run=client -o yaml \
    | kubectl apply -f -

echo "Secret mowato-frontend-auth is ready (user admin)."
