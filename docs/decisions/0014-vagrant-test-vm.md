# 0014: A Vagrant VM with VirtualBox and Ubuntu 24.04 runs K3s

- **Status:** accepted
- **Date:** 2026-12-16
- **Involved:** Konrad

## Context

The backend and the frontend must run in a Kubernetes cluster (K3s) the way
they will run later, and the team has to be able to try this without a server
in the internet. Team members use Windows and Linux (decision 0001). The
machine that runs the cluster must be the same for everybody, so that a
problem can be reproduced.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Vagrant with VirtualBox and Ubuntu 24.04 (`bento/ubuntu-24.04`) | One command (`vagrant up`) builds the same VM on Windows and Linux; free; the VM is isolated from the host | VirtualBox must be installed; a VM needs RAM (4 GB here); first start takes about 10 minutes |
| B: Docker Desktop with its own Kubernetes | Already known by many; fast | Different behaviour on Windows, Linux and macOS; K3s is not used, so the setup differs from the later server |
| C: K3s directly on the own computer | No VM | Only Linux; the setup changes the computer; hard to remove cleanly |
| D: A cloud server | Closest to the real operation | Costs money; needs an account and access rights; the team cannot try it alone |

## Decision

We take **option A**, because one command gives every team member the same
cluster on Windows and on Linux, and the VM can be deleted at any time with
`vagrant destroy`. The VM has the fixed address `192.168.56.10` in the
host-only network, so the clients and the hosts file can always use it.

## Consequences

- The setup lives in `Vagrantfile` and `deploy/vagrant/`. The steps run in a
  fixed order: K3s, secrets, database, Keel, deploy.
- `deploy/vagrant/setup_vm.py` starts the VM and checks the apps, so that
  Windows users do not have to type the Vagrant commands.
- `vagrant destroy` also deletes the database, because the database lives in
  the VM (decision 0016). Until there are backups, this must be said clearly
  in the guide ([Deployment](../Deployment.md)).
- The version of K3s is fixed in the `Vagrantfile`. Upgrading K3s is a
  deliberate change of that line.
- The VM does not replace a real server. The team still has to decide where
  the software runs in the long term (see [Infrastructure and lock-in](../Infrastructure-and-Lock-in.md)).
