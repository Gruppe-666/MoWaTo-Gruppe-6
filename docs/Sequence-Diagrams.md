# Sequence diagrams: pipeline and program flow

This page shows in three sequence diagrams how code is written and checked at
MoWaTo, how the finished program works in operation, and how the deployment
in K3s on a Vagrant VM is meant to work later.

A **sequence diagram** shows who (vertical lines) sends a message to whom
(arrows) in which order (top to bottom). The arrows carry the action and,
where the network is involved, the protocol. All protocols in detail are in
the table "Protocols" at the bottom.

Symbols in the diagram:

| Symbol | Meaning |
|---|---|
| `->>` solid arrow | Call or request |
| `-->>` dashed arrow | Answer or return value |
| Arrow to itself | The participant works on its own, without asking others |
| `alt … else` | Either–or (only one branch happens) |
| `loop` | Runs several times |
| Note "QA: …" | Quality assurance measure (for the test concept) |

The numbers on the arrows (`autonumber`) help to point at a certain step in
class.

## Diagram 1: Pipeline (development, CI, quality assurance)

```mermaid
sequenceDiagram
    autonumber
    actor DEV as Developer
    participant GIT as Local Git
    participant GH as GitHub
    participant CI as GitHub Actions<br/>(Linux + Windows)
    actor REV as Reviewer

    rect rgba(70, 130, 230, 0.12)
    Note over DEV,GH: 1. Development
    DEV->>GIT: Branch, code + tests, pytest, commit
    GIT->>GH: git push (HTTPS)
    end

    rect rgba(60, 170, 90, 0.12)
    Note over GH,CI: 2. Continuous integration
    GH->>CI: push starts workflows
    CI->>CI: pip install (HTTPS to PyPI)
    CI->>CI: Ruff check
    CI->>CI: Unit tests + integration tests
    CI-->>GH: Result green / red (HTTPS)
    Note right of CI: QA: Ruff + CI on 2 operating systems
    end

    rect rgba(230, 150, 40, 0.12)
    Note over DEV,REV: 3. Quality assurance
    DEV->>GH: Pull request against main (HTTPS)
    REV->>GH: Review by the definition of done (HTTPS)
    Note right of REV: QA: Code review
    alt CI red or changes needed
        GH-->>DEV: back to step 1
    else CI green + review ok
        DEV->>GH: Merge into main (HTTPS)
    end
    end
```

## Diagram 2: Program flow (operation)

```mermaid
sequenceDiagram
    autonumber
    participant PLAN as Scheduler<br/>(Windows / systemd)
    participant AG as Agent<br/>(mowato.py run)
    participant ALA as alarm.py
    participant LOG as alarm.log
    participant SMTP as SMTP server
    participant BUF as buffer/
    participant BE as Backend

    PLAN->>AG: start every minute
    AG->>AG: measure (psutil), build message
    loop for every measurement with a limit
        AG->>ALA: check_alarm(value, soft, hard, text)
        alt value > soft limit
            ALA->>LOG: append warning or alarm (file)
        end
        opt value > hard limit and mail configured
            ALA->>SMTP: send email (SMTP, STARTTLS)
        end
    end
    loop for every buffered measurement, oldest first
        AG->>BE: POST /measurements (HTTP, bearer key)
        BE-->>AG: 201
    end
    AG->>BE: POST /measurements (new measurement)
    alt 201 Created
        BE-->>AG: saved, exit code 0
    else unreachable, 401/403 or 5xx
        AG->>BUF: store the measurement, exit code 1
    else 400 Bad Request
        BE-->>AG: list of errors, measurement discarded, exit code 1
    end
```

## Diagram 3: Deployment in K3s on Vagrant (planned, M6)

> **Planned:** Vagrant and the `Vagrantfile` do not exist yet. The manifests
> in `deploy/k3s/` are written, but not tried in a cluster yet
> ([Deployment](Deployment.md)). The diagram describes the intended flow for
> [M6](Roadmap.md#m6-deployment-in-k3s). Provider and box are still open and
> should be recorded as a decision (see [Decisions](decisions/README.md)).

```mermaid
sequenceDiagram
    autonumber
    actor ADM as Admin
    participant VAG as Vagrant
    participant VM as Linux VM<br/>(provider, e.g. VirtualBox)
    participant K3S as K3s in the VM
    participant REG as Container registry
    participant NET as Internet<br/>(package sources, get.k3s.io)

    rect rgba(70, 130, 230, 0.12)
    Note over ADM,VM: 1. Create the VM
    ADM->>VAG: vagrant up (in the project folder)
    VAG->>VAG: read Vagrantfile
    VAG->>NET: download the box (VM image) if missing (HTTPS)
    VAG->>VM: create and start the VM
    VAG->>VM: mount the project folder at /vagrant (shared folder)
    end

    rect rgba(60, 170, 90, 0.12)
    Note over VAG,NET: 2. Provisioning
    VAG->>VM: run the provisioning script (SSH)
    VM->>NET: download the K3s install script (HTTPS)
    VM->>K3S: install and start K3s
    K3S-->>VAG: cluster ready
    end

    rect rgba(230, 150, 40, 0.12)
    Note over ADM,REG: 3. Roll out the application
    ADM->>VM: vagrant ssh (SSH)
    ADM->>K3S: kubectl apply -f /vagrant/deploy/k3s/ (HTTPS, port 6443)
    K3S->>REG: pull images for backend, database, frontend (HTTPS)
    REG-->>K3S: images
    K3S->>K3S: start pods
    K3S-->>ADM: status via kubectl get pods
    alt pod does not start
        ADM->>K3S: kubectl logs / describe (troubleshooting)
    else all pods running
        Note right of K3S: QA: test run in a disposable VM,<br/>vagrant destroy resets everything
    end
    end
```

## Explanation of the sections

### 1. Development

The developer fetches the latest state of `main` and creates their own
feature branch. Then they write code and tests and run the tests locally with
`python -m pytest` before pushing. Commits first stay in the local Git. Only
`git push` sends them to GitHub over HTTPS, because our remote has an
`https://` address. This is based on steps 1–4 in
[CONTRIBUTING.md](../CONTRIBUTING.md#how-a-task-runs).

### 2. Continuous integration

Every push, on every branch, triggers an event at GitHub. This event starts
the two workflows [ci.yml](../.github/workflows/ci.yml) (Linux) and
[ci-windows.yaml](../.github/workflows/ci-windows.yaml) (Windows). They run at
the same time and do exactly the same steps. In the diagram both are combined
into one participant "GitHub Actions (Linux + Windows)". The runners fetch
their job from GitHub themselves over HTTPS. Ruff only checks the rules
`E9,F63,F7,F82`, that is syntax errors and undefined names, but no style.
Unit and integration tests are separate steps, so that GitHub shows at once
which kind is red (see [Tests.md](Tests.md)). If the CI is red, the developer
fixes the error and pushes again.

### 3. Quality assurance

The developer opens a pull request against `main`. The
[PR template](../.github/pull_request_template.md) contains the checklist of
the definition of done. The `pull_request` event starts both workflows once
more. At least one other person reviews by the
[definition of done](../CONTRIBUTING.md#definition-of-done). Merging only
happens when the CI is green and the review is finished. This is a **team
rule** from `CONTRIBUTING.md`. Whether GitHub also enforces it technically
(branch protection) is not shown here. The merge creates a new commit on
`main`, and because `push` applies to all branches, the CI then also runs on
`main`. Only the backend image is built automatically after a push to `main`
([decision 0010](decisions/0010-image-registry-ghcr.md)); installing it in
the cluster is still done by hand, so it is missing in the diagram.

### 4. Operation (software)

The scheduler of the operating system starts `python mowato.py run` every
minute ([decision 0003](decisions/0003-scheduled-measurement.md)). The agent
measures all values with `psutil`. It only asks its own operating system,
without network traffic. It passes every measurement with a limit by function
call to `check_alarm` in [alarm.py](../src/client/alerting/alarm.py). `check_value`
compares with `>`. A value **exactly** on the limit is therefore not yet an
excess.

- **≤ soft limit:** nothing except the return value `"ok"`.
- **> soft limit:** one line in `logs/alarm.log`.
- **> hard limit:** additionally an email over SMTP, but only if a mail
  server is entered under `mail` in `config.json`. If sending fails, the
  error message goes to the log and the run continues (not in the diagram).

Then the agent sends the measurement over HTTP to the backend
([API.md](API.md)). Before that, it sends all measurements still in the
buffer, so that the backend gets them in chronological order. If the backend
is unreachable, the new measurement goes into the buffer and is sent with the
next run.

### 5. Deployment in K3s on Vagrant (planned)

**Vagrant** is a tool that creates virtual machines (VMs) from a text file,
the `Vagrantfile`. It says which operating system (the "box"), how much memory
and which installation steps the VM gets. The actual VM is started by a
**provider** such as VirtualBox. Because everything is in one file in the
repo, every team member gets the same environment with `vagrant up`, whether
they work on Windows or Linux
([decision 0001](decisions/0001-operating-systems.md)).

Flow:

- **Create the VM:** `vagrant up` reads the `Vagrantfile`, downloads the box
  from the internet the first time and starts the VM. By default Vagrant
  mounts the project folder at `/vagrant` in the VM. That way the manifests
  from `deploy/k3s/` are visible in the VM without copying.
- **Provisioning:** Vagrant connects to the VM over SSH and runs the install
  script. It downloads K3s over HTTPS and starts the cluster. This step only
  runs automatically at the first `vagrant up`.
- **Roll out the application:** The admin logs in with `vagrant ssh` and
  hands the manifests to K3s with `kubectl apply`. `kubectl` talks to the
  Kubernetes API of K3s (HTTPS, port 6443). K3s pulls the container images
  from a registry and starts them as pods.

The advantage for quality assurance: the VM is **disposable**. With
`vagrant destroy` and `vagrant up` a fresh environment is created at any
time. That shows whether the deployment really works only with the files in
the repo and does not depend on manual work on a single computer.

Still open: the provider and the box (Linux distribution) (Roadmap M6).

## QA measures at a glance

| QA measure | Where in the diagram | What it finds |
|---|---|---|
| CI on Linux and Windows | Section 2 | Errors that only happen on one operating system ([decision 0001](decisions/0001-operating-systems.md)) |
| Ruff check | Section 2 | Syntax errors and undefined names, before tests run |
| Code review by the definition of done | Section 3 | Code that is hard to understand, missing tests or docs, files that do not belong to the task |
| Deployment test in a fresh Vagrant VM (planned) | Section 5 | Missing deployment steps that only work on a computer that is already set up |

## Protocols

| Protocol | Where | What for |
|---|---|---|
| HTTPS | Local Git ↔ GitHub | `git pull` and `git push` (our remote is an `https://` address) |
| SSH | Local Git ↔ GitHub | Alternative to HTTPS for Git, **not** used by us |
| HTTPS | Browser ↔ GitHub | Open pull request, review, approve, merge, view CI status |
| HTTPS | Runner ↔ GitHub | Fetch job, check out code, report result |
| HTTPS | Runner → PyPI | `pip install -r requirements.txt` downloads pytest, psutil, ruff |
| Event (GitHub-internal) | inside GitHub | `push` and `pull_request` start the workflows |
| SMTP (TCP, port 25 or 587) | alarm.py → SMTP server | Email when the hard limit is exceeded |
| STARTTLS / TLS | alarm.py → SMTP server | Encrypts the SMTP connection after it is set up |
| IMAP (example) | Mailbox → admin | The admin fetches the mail, not part of our code |
| HTTP (port 5001) | Agent → backend | `POST /measurements` with JSON and `Authorization: Bearer <key>` |
| *no network protocol:* function call | checks.py → alarm.py | Pass measurement, limits and message text (same Python process) |
| *no network protocol:* file access | alarm.py → alarm.log | Append the message as a line (UTF-8) |
| *no network protocol:* system query | measurement.py → operating system | `psutil` reads CPU, RAM, disks, network, processes, users |
| HTTPS | Vagrant → internet | Download the box (VM image) at the first `vagrant up` (planned) |
| SSH | Vagrant / admin → VM | Provisioning and `vagrant ssh` (planned) |
| HTTPS | VM → get.k3s.io | Download the K3s install script (planned) |
| HTTPS (port 6443) | kubectl → K3s | Kubernetes API: apply manifests, query status (planned) |
| HTTPS | K3s → container registry | Pull container images (planned) |
| *no network protocol:* shared folder | Host → VM | The project folder appears in the VM at `/vagrant` (planned) |
