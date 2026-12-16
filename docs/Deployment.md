# Deployment: the VM with K3s

This guide describes how MoWaTo runs on a test server: a virtual machine (VM)
with K3s (a small Kubernetes). The backend and the frontend run in K3s, the
database runs as a Docker container next to it. New versions arrive by
themselves after every merge to `main`.

> **Status:** The files are written and checked as far as possible without a
> VM (YAML parsed, shell scripts checked, `vagrant validate`). The first real
> `vagrant up` is still open, see [Roadmap M6](Roadmap.md).

## The big picture

```mermaid
flowchart LR
    DEV[Push to main] --> GH[GitHub Actions]
    GH -->|"image backend and frontend"| GHCR[(ghcr.io, public)]
    GH -->|"client release latest"| REL[(GitHub release)]
    subgraph VM["VM 192.168.56.10 (Vagrant)"]
        KEEL[Keel] -.->|"asks every 2 min"| GHCR
        KEEL -->|"rolls out"| APPS
        subgraph K3s["K3s, namespace mowato"]
            APPS["backend, frontend<br/>(Ingress)"]
        end
        APPS -->|"MOWATO_DATABASE_URL"| DB[(PostgreSQL<br/>Docker container mowato-db)]
    end
    CL[Clients] -->|"HTTP, client key"| APPS
    CL -.->|"download"| REL
```

GitHub never connects to the VM. Keel inside the VM asks GHCR for new images
(pull). See [decision 0015](decisions/0015-keel-pull-deployment.md).

## What is where

| Part | Where | Decision |
|---|---|---|
| VM with Ubuntu 24.04 and K3s | `Vagrantfile`, `deploy/vagrant/install-k3s.sh` | [0014](decisions/0014-vagrant-test-vm.md) |
| Secrets (random values) | `deploy/vagrant/create-secrets.sh`, only in the VM | |
| PostgreSQL 17 in Docker, outside K3s | `deploy/vagrant/start-database.sh` | [0016](decisions/0016-database-outside-k3s.md) |
| Keel (rolls out new images) | `deploy/vagrant/keel.yaml`, `install-keel.sh` | [0015](decisions/0015-keel-pull-deployment.md) |
| Backend, frontend, ingress, cleanup | `deploy/k3s/` (applied by `deploy.sh`) | [0010](decisions/0010-image-registry-ghcr.md), [0008](decisions/0008-measurement-retention.md) |
| Client release `latest` | `.github/workflows/client-build.yml` | [0017](decisions/0017-client-release-latest.md) |

The five steps of `vagrant up` run in this order (see the `Vagrantfile`):
K3s, secrets, database, Keel, deploy. Each step can be run again with
`vagrant provision --provision-with <name>`, for example `deploy`.

## Before the first start (once)

1. **Make the images public.** GitHub builds the images at every push to
   `main`. Set the packages `mowato-backend` and `mowato-frontend` to
   **Public** under *Packages → package → Package settings*. Otherwise K3s
   cannot pull them.
2. **Allow the release job.** Under *Settings → Actions → General → Workflow
   permissions* the GITHUB_TOKEN must be allowed to write (for the release
   `latest`). An organisation rule can block this.
3. **Install the tools** on the computer: Vagrant 2.4 or newer and VirtualBox
   7.x. Vagrant downloads the box `bento/ubuntu-24.04` on the first start.

## Start the VM

From the main folder of the repository:

```bash
python deploy/vagrant/setup_vm.py
```

This is the same as `vagrant up`, with a check of the tools before and of the
apps after the start. The first start takes about 10 minutes.

Expected output (shortened):

```text
==> default: Running provisioner: k3s (shell)...
    default: ==> K3s v1.37.3+k3s1 on 192.168.56.10
    default: K3s is ready.
==> default: Running provisioner: secrets (shell)...
    default: ==> Creating new random values in /etc/mowato/secrets.env
    default: Secret mowato-secrets is ready.
==> default: Running provisioner: database (shell)...
    default: Database is ready (192.168.56.10:5432, volume mowato-db-data).
==> default: Running provisioner: keel (shell)...
    default: Keel is running.
==> default: Running provisioner: deploy (shell)...
    default: deployment "backend" successfully rolled out
    default: deployment "frontend" successfully rolled out
[OK  ] backend  http://backend.mowato.local/status  HTTP 200
[OK  ] frontend http://frontend.mowato.local/  HTTP 200
```

### The hosts entry (once per computer)

The apps are reached by name. Add this line to the hosts file:

```text
192.168.56.10  backend.mowato.local frontend.mowato.local
```

- **Linux:** `/etc/hosts`, edit with `sudo nano /etc/hosts`
- **Windows:** `C:\Windows\System32\drivers\etc\hosts`, edit with Notepad
  **as administrator**

Then check:

- Frontend: `http://frontend.mowato.local/` in the browser
- Backend: `curl http://backend.mowato.local/status` answers with 200

## Client

The client program is in the GitHub release `latest`. After the first start
with the command `config` it is written to `config.json`:

- `backend_url`: `http://backend.mowato.local`
- `client_key`: shown only in your own terminal, with
  `vagrant ssh -c "sudo grep MOWATO_CLIENT_KEY /etc/mowato/secrets.env"`

## Frontend login

`http://frontend.mowato.local/` asks for a user name and password (basic auth
of Traefik, [decision 0018](decisions/0018-frontend-chartjs-basic-auth.md)).
`create-secrets.sh` creates them: user `admin`, the password is shown only in
your own terminal with
`vagrant ssh -c "sudo grep FRONTEND_PASSWORD /etc/mowato/secrets.env"`.

Basic auth without HTTPS sends the password readable over the network. That is
fine for the test VM on the host-only network, not for a real network.

Check: `curl -i http://frontend.mowato.local/` answers 401,
`curl -u admin:PASSWORD http://frontend.mowato.local/status` answers 200.

## Checks inside the VM

```bash
vagrant ssh
kubectl get pods -A          # all Running, including keel in namespace keel
sudo docker ps               # shows mowato-db
kubectl logs -n keel deploy/keel
```

## Automatic updates

After a merge to `main` and a finished image build, Keel rolls out the new
backend within about 2 minutes (poll interval, see the annotations in
`deploy/k3s/20-backend.yaml`). Check with:

```bash
kubectl get pods -n mowato   # a new backend pod with a young age
```

Changes to the manifests in `deploy/k3s/` are **not** rolled out by Keel. Apply
them with:

```bash
vagrant provision --provision-with deploy
```

## Reset

```bash
vagrant destroy -f            # deletes the VM, including the database
python deploy/vagrant/setup_vm.py
```

## Troubleshooting

| Observation | Possible cause / what to do |
|---|---|
| VirtualBox reports an error about VT-x or KVM | KVM takes the virtualization: `sudo modprobe -r kvm_intel kvm`, then try again |
| `$'\r': command not found` in the VM | Scripts with Windows line endings. `.gitattributes` forces LF; check out again or run `git add --renormalize .` |
| Provisioner `k3s` hangs or fails on download | No internet in the VM: `vagrant provision --provision-with k3s` again |
| Pod `backend` in `ImagePullBackOff` | Image not built yet, or the package on GHCR is not public |
| Pod in `CreateContainerConfigError` | A key is missing in the secret `mowato-secrets`: run `vagrant provision --provision-with secrets` |
| Backend `Running`, but `READY 0/1` | Database not reachable: `sudo docker ps`, `sudo docker logs mowato-db`, in the VM `nc -zv 192.168.56.10 5432` |
| Backend `CrashLoopBackOff` | `kubectl logs -n mowato deploy/backend`, mostly a value is missing or a key is shorter than 16 characters |
| `[FAIL] frontend ... HTTP 404` | The ingress name does not match `SERVICES` in `setup_vm.py` |
| Keel does not roll out | `kubectl logs -n keel deploy/keel`. Is the image on GHCR really changed? Are the annotations in `deploy/k3s/20-backend.yaml` there? |
| Clients get 401 | `client_key` in `config.json` does not match `MOWATO_CLIENT_KEY` |

## Still open

- **Backup of the database:** there is none yet. `vagrant destroy` deletes
  the measurements.
- **HTTPS:** clients still send the key unencrypted. Outside a protected
  network, the ingress needs a certificate.
- **Real test:** the first `vagrant up` has not been run yet. The Windows
  temperature has to be checked on a Windows computer.
