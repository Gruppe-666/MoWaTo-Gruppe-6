# Roadmap

The milestones build on each other. Dates are not fixed yet. As soon as a
submission or presentation date is known, it is entered here.

Every milestone should be created on GitHub as a **milestone**, with its tasks
as issues in it. That way the progress is visible at any time.

There are no fixed roles: everyone can work on every milestone. The tasks are
handed out through issues.

```mermaid
flowchart LR
    M0[M0<br/>Basics] --> M1[M1<br/>Local agent]
    M1 --> M2[M2<br/>Decisions]
    M2 --> M3[M3<br/>Backend + DB]
    M3 --> M4[M4<br/>Agent sends]
    M4 --> M5[M5<br/>Frontend]
    M5 --> M6[M6<br/>K3s deployment]
```

## M0: Basics and way of working

Goal: Everyone can work on the project.

- [x] Repository, licence and CI pipeline
- [x] Documentation skeleton (`docs/`, `CONTRIBUTING.md`, templates)
- [ ] Everyone has the project running locally ([Getting started](Getting-Started.md))
- [ ] Everyone has opened at least one pull request and reviewed one
- [ ] Branch protection for `main` enabled on GitHub (only via PR, CI must be green)

**Learning focus:** Git, GitHub, pytest

## M1: Local agent for Windows and Linux

Goal: A program measures all [measurements](Goals.md#measurements) locally on
both operating systems and checks them against limits.

- [ ] Work through the [known construction sites](Inventory.md#known-construction-sites)
- [ ] Add missing measurements: CPU, RAM, resource-hungry processes,
      uptime, temperature, logged-in users
- [ ] Log paths and limits configurable instead of fixed in the code
- [ ] All measuring functions have tests
- [ ] CI tests on Windows and Linux

**Learning focus:** Python modules, testable code, platform-independent paths

## M2: Architecture decisions

Goal: Before server code is written, the big questions are answered and
recorded as [decisions](decisions/README.md).

- [ ] Measurement interval
- [x] Data format and API between agent and backend ([0006](decisions/0006-api-data-format.md))
- [x] Authentication of the clients ([0007](decisions/0007-client-authentication.md))
- [x] Database ([0005](decisions/0005-database-postgresql.md))
- [x] Retention period of the measurements ([0008](decisions/0008-measurement-retention.md))
- [x] Backend technology ([0004](decisions/0004-backend-technology.md))
- [ ] Frontend technology (draft: [decision 0002](decisions/0002-frontend-technology.md))
- [ ] Python version
- [ ] Plan the target structure `src/` and the move of the existing scripts

**Learning focus:** Comparing options, deciding with reasons

## M3: Backend and database

Goal: A backend receives measurements and stores them.

- [x] API endpoint to receive measurements
- [x] Database schema for clients and measurements
- [x] Check input (reject invalid data)
- [x] Tests for the backend in `tests/backend/`
- [x] API description in `docs/` ([API.md](API.md))

**Learning focus:** HTTP, APIs, databases

## M4: Agent sends to the backend

Goal: The agent runs in the background and transmits data regularly.

- [x] Move the agent to `src/client/` (one entry point: `python mowato.py`)
- [x] Send measurements in the agreed interval (every minute, decision 0003)
- [x] Behaviour when the backend is unreachable (buffer, send again later):
      folder `buffer/`, see `src/client/transport/delivery.py`
- [ ] Start the agent as a background service on Windows and Linux
      (implemented with `python mowato.py autostart setup`, but not tried on
      a real computer yet)
- [ ] Installation guide

**Learning focus:** Network communication, error handling, services

## M5: Web frontend

Goal: View measurements in the browser.

This milestone can start before M3: the frontend first works with mock data
and is connected to the backend later. Steps and issue texts:
[Frontend plan](Frontend-Plan.md).

- [ ] Overview of all clients with their current status (ok, soft, hard)
- [ ] Detail view of a client with the history of its measurements
- [ ] Highlighting of exceeded limits

**Learning focus:** Web interfaces, presenting data

## M6: Deployment in K3s

Goal: Backend, database and frontend run in the cluster. The cluster runs in a
Vagrant VM.

- [ ] `Vagrantfile` and `deploy/vagrant/`: VM with K3s, database and Keel ([0014](decisions/0014-vagrant-test-vm.md); files done, first `vagrant up` open)
- [ ] Container images for backend and frontend (GHCR, built on every push to `main`; files done, first build on `main` open)
- [ ] K3s manifests in `deploy/k3s/` (PostgreSQL outside K3s, [0016](decisions/0016-database-outside-k3s.md))
- [ ] Automatic rollout with Keel ([0015](decisions/0015-keel-pull-deployment.md))
- [x] Secrets are created only inside the VM (`deploy/vagrant/create-secrets.sh`)
- [x] Operations guide: [Deployment](Deployment.md)
- [ ] Test: first `vagrant up`, then one merge to `main` rolls out by itself
- [ ] Prepare the final presentation

**Learning focus:** Virtual machines, containers, Kubernetes, operations
