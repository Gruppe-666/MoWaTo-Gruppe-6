# Architecture and project structure

## Target architecture

The following architecture is a proposal for the planned solution. It is only
partly implemented. Frontend and backend are built with Flask
([decision 0002](decisions/0002-frontend-technology.md),
[0004](decisions/0004-backend-technology.md)). The measurements are stored in
PostgreSQL ([decision 0005](decisions/0005-database-postgresql.md)), the
interface is described in [API.md](API.md).
The agent runs on Windows and Linux
([decision 0001](decisions/0001-operating-systems.md)).

```mermaid
flowchart LR
    C1["Client 1 (Windows)<br/>monitoring agent"]
    C2["Client 2 (Linux)<br/>monitoring agent"]
    API["Backend service"]
    DB[("Database")]
    UI["Web frontend<br/>monitoring overview"]

    C1 -->|"measurements"| API
    C2 -->|"measurements"| API
    API -->|"stores and reads"| DB
    UI -->|"requests data"| API

    subgraph VM["Vagrant VM (Linux)"]
        subgraph K3s
            API
            DB
            UI
        end
    end
```

### Planned responsibilities

| Part | Task | Status |
|---|---|---|
| Client agent | Collect measurements on a client (Windows or Linux), check them against limits and send them to the backend | Done in `src/client/`, see [Client package](#client-package) |
| Backend service | Receive client data, check it and provide it to the frontend | Flask in `src/backend/`, see [API.md](API.md); clients authenticate with a key ([0007](decisions/0007-client-authentication.md)) |
| Database | Store measurements and the device information needed | PostgreSQL ([0005](decisions/0005-database-postgresql.md)); tables `clients` and `measurements` |
| Web frontend | Provide a monitoring overview of the stored data | Flask in `src/frontend/`; runs with mock data or against the backend, see [Frontend plan](Frontend-Plan.md) and [decision 0002](decisions/0002-frontend-technology.md) |
| K3s deployment | Run backend and database in the cluster | Manifests in `deploy/k3s/`, not tried in a cluster yet, see [Deployment](Deployment.md) |

Network security (HTTPS) still has to be settled before the backend runs
outside a protected network.

## Client package

The agent is **one** program with one entry point: `python mowato.py`. It is
split into small modules with one task each:

| Module | Responsibility |
|---|---|
| `agent.py` | Command line (`measure`, `run`, `config`, `autostart`) and the course of a run |
| `measurement.py` | Collect all measurements with psutil: system, CPU, RAM and swap, disks, network, processes, users, uptime, battery |
| `temperature.py` | Temperature sensors on Linux (psutil) and Windows (LibreHardwareMonitor) |
| `message.py` | Bring the measurements into the format of the API ([API.md](API.md)) |
| `checks.py` | Pass every measurement with its limit to `alarm.py` |
| `alarm.py` | Alarm levels, logging and optional email (also used by the frontend) |
| `delivery.py` | Send the measurement to the backend over HTTP, buffer it on errors and send it later |
| `storage.py` | Write JSON files atomically, manage the buffer |
| `config.py` | Read `config.json`, default values |
| `autostart.py` | Start every minute: Windows Task Scheduler or systemd timer |
| `output.py` | Readable terminal output |
| `paths.py` | Default data folder on Windows and Linux |

A run (`python mowato.py run`) goes like this:

```mermaid
flowchart LR
    M[measurement.measure_all] --> N[message.build_message]
    N --> S[storage: last_measurement.json]
    N --> P[checks + alarm: alarm.log, email]
    N --> V[delivery.deliver_measurement]
    V -->|201| B[(Backend)]
    V -->|unreachable| PU[(buffer/)]
    PU -->|next run| V
```

The modules import each other by their full name (`from src.client import
measurement`). That is why the program has to start from the main folder. The
start file `mowato.py` takes care of that.

## Project structure

```text
.
├── .github/
│   ├── ISSUE_TEMPLATE/       Templates for tasks and bugs
│   ├── skills/               Skills for AI assistants
│   ├── workflows/            CI on Linux and Windows, backend image
│   └── pull_request_template.md
├── docs/
│   ├── decisions/            Architecture decisions (ADR)
│   ├── README.md             Overview of all documents
│   └── *.md                  Architecture, API, Inventory, Roadmap, Tests …
├── .vscode/                  Editor settings, recommended extensions, MCP for Copilot
├── deploy/
│   └── k3s/                  Manifests for the cluster
├── experiments/              Scripts to try things out, not part of the product
├── src/
│   ├── backend/              Flask app (app.py), PostgreSQL access (database.py), cleanup
│   ├── client/               Local agent and its modules
│   └── frontend/             Flask app, templates, CSS, data source, status logic, mock data
├── tests/
│   ├── backend/              Tests for validation, endpoints and database
│   ├── frontend/             Tests for app, data source and status logic
│   ├── test_integration.py   Integration tests: agent and backend together
│   └── test_*.py             Tests of the client modules from src/client/
├── mowato.py                 Start file of the agent
├── deployment-diagram.md     Deployment diagram
├── AGENTS.md                 Instructions for AI assistants
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── requirements.txt
└── Vagrantfile               (planned) VM with K3s for the deployment
```

The agent lives in `src/client/`. Only its start file `mowato.py` is in the
main folder. The client tests also stay directly in `tests/` for now.

## Open architecture decisions

The complete, maintained list is in
[Decisions](decisions/README.md#open-questions-that-need-a-decision).

- How is the client installed on many computers?
- Time zone and schema version in the data format
  (basic format: [decision 0006](decisions/0006-api-data-format.md))
- How are configuration, secrets, updates and outages handled?
- Which Vagrant provider (e.g. VirtualBox) and which box (Linux distribution)
  for the K3s VM?
