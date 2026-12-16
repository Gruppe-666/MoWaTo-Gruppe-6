# 0015: Keel in K3s rolls out new images (pull instead of push)

- **Status:** accepted
- **Date:** 2026-12-16
- **Involved:** Konrad

## Context

After a merge to `main`, GitHub builds new images of the backend and the
frontend (decision 0010). Something must then start them in the VM. The
usual way is a GitHub job that connects to the VM (push). That needs a way
into the VM from the internet, or a self-hosted runner that lives in the VM.
Both are more to maintain and less safe for a training project.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Keel in K3s polls GHCR and restarts the deployment (pull) | The VM makes only outgoing connections; nothing to configure in GitHub; works behind any router | A new image arrives with a delay (poll interval, 2 minutes for the backend); Keel is one more program to know |
| B: GitHub job connects to the VM with SSH (push) | Immediate | The VM must be reachable from the internet; SSH keys in GitHub |
| C: Self-hosted runner in the VM | No open port needed | The runner is a permanent program with access to the VM; more setup on Windows and Linux |
| D: Only manual `kubectl rollout restart` | Nothing to install | Somebody has to remember it after every merge |

## Decision

We take **option A**, because the VM never has to be reachable from the
internet, and the team needs no secrets in GitHub for it. Keel is installed
by `deploy/vagrant/keel.yaml` and switched on per deployment with the
annotations `keel.sh/policy: force`, `keel.sh/trigger: poll` and
`keel.sh/pollSchedule` in `deploy/k3s/`. The deployments use the tag `latest`
and `imagePullPolicy: Always`.

## Consequences

- A merge to `main` reaches the VM after the image build and at most one
  poll interval (2 minutes for the backend, 5 minutes for the default of
  Keel).
- Keel only sees public images, so it needs no access token. The packages
  on GHCR must stay public (see [Deployment](../Deployment.md)).
- Keel decides on its own when to restart. Who wants to see what is running
  looks at `kubectl logs -n keel deploy/keel` and `kubectl get pods -n mowato`.
- The manifests (`deploy/k3s/`) are not rolled out by Keel. They are applied
  again with `vagrant provision --provision-with deploy`.
- Moving the workflow to another platform means changing the annotations
  and the image names, not the build.
