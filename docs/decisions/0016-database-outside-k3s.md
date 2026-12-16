# 0016: PostgreSQL runs as a Docker container outside K3s

- **Status:** accepted
- **Date:** 2026-12-16
- **Involved:** Konrad

## Context

The first draft ran PostgreSQL as a StatefulSet inside K3s (decision 0005
chose PostgreSQL, not where it runs). The measurements are the data that
must not be lost. K3s is a test environment that is rebuilt from time to
time, and a database inside it would be deleted together with the cluster.
A storage class of K3s (local-path) also ties the data to the cluster.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: StatefulSet in K3s | Everything in one place; `kubectl` shows the database | The data depends on the cluster; reinstalling K3s can remove it; more YAML for the team |
| B: Docker container in the VM with a named volume, outside K3s | Survives a reinstall of K3s; one `docker` command to look at; `--restart unless-stopped` after a reboot | Not in `kubectl get all`; a second tool (Docker) runs in the VM |
| C: Database on the own computer or in a cloud service | Managed backups in the cloud | Not reproducible for the team; cloud costs and accounts |

## Decision

We take **option B**, because the measurements then do not depend on K3s.
`deploy/vagrant/start-database.sh` starts the container `mowato-db` with the
image `postgres:17` and the volume `mowato-db-data`. The port is published
only on `192.168.56.10:5432`. The backend in K3s reaches it at that address
through `MOWATO_DATABASE_URL` in the secret `mowato-secrets`.

## Consequences

- The secret `mowato-secrets` contains no database password, only the
  `MOWATO_*` values for the apps. `POSTGRES_PASSWORD` stays in
  `/etc/mowato/secrets.env` (readable only by root) for the container.
- `vagrant destroy` still deletes the VM and with it the volume. A backup
  is open (see [Deployment](../Deployment.md#still-open)).
- Docker and K3s run on the same VM. The Docker firewall rules can block
  traffic to the database; if the backend is not ready, check the connection
  first (see the troubleshooting table in [Deployment](../Deployment.md)).
- Updating PostgreSQL to another major version needs a planned migration,
  because the volume keeps the old data format.
