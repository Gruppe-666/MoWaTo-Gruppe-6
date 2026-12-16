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
| Client agent | Collect measurements on a client (Windows or Linux), check them against limits and send them to the backend | Done in `src/client/`, see [Client](#client) |
| Backend service | Receive client data, check it and provide it to the frontend | Flask in `src/backend/`, see [API.md](API.md); clients authenticate with a key ([0007](decisions/0007-client-authentication.md)) |
| Database | Store measurements and the device information needed | PostgreSQL ([0005](decisions/0005-database-postgresql.md)); tables `clients` and `measurements` |
| Web frontend | Provide a monitoring overview of the stored data | Flask in `src/frontend/`; runs with mock data or against the backend, see [Frontend plan](Frontend-Plan.md) and [decision 0002](decisions/0002-frontend-technology.md) |
| K3s deployment | Run backend and database in the cluster | Manifests in `deploy/k3s/`, not tried in a cluster yet, see [Deployment](Deployment.md) |

Network security (HTTPS) still has to be settled before the backend runs
outside a protected network.

## The rule: three programs, one shared package

Client, backend and frontend are three programs. They run on different
computers and talk to each other **only over HTTP**, never by importing each
other's code ([decision 0012](decisions/0012-architecture-layers.md)).
Whatever more than one of them needs lives in `src/common/`.

```mermaid
flowchart LR
    CL[src/client] --> CO[src/common<br/>levels · thresholds · contract]
    BE[src/backend] --> CO
    FE[src/frontend] --> CO
    CL -. "HTTP POST /measurements" .-> BE
    FE -. "HTTP GET /clients" .-> BE
```

| May import | `common` | `client` | `backend` | `frontend` |
|---|---|---|---|---|
| `src/common/` | ✅ | ❌ | ❌ | ❌ |
| `src/client/` | ✅ | ✅ | ❌ | ❌ |
| `src/backend/` | ✅ | ❌ | ✅ | ❌ |
| `src/frontend/` | ✅ | ❌ | ❌ | ✅ |

`tests/test_architecture.py` checks this table on every test run.
`tests/test_contract.py` checks that client, backend and frontend use the
field names from `src/common/contract.py`.

## Common package

| Module | Responsibility |
|---|---|
| `levels.py` | The levels `ok`, `soft`, `hard` and the rule `check_value()`. The agent decides with it whether to log or send mail, the frontend colours the values with it |
| `thresholds.py` | Default soft and hard limits per value (`DEFAULT_THRESHOLDS`), plus the not yet decided temperature limits (`TEMPERATURE_THRESHOLDS`, only used by the agent) |
| `contract.py` | Field names of a measurement: `TEXT_FIELDS`, `PERCENT_FIELDS`, `METRIC_FIELDS`, `REQUIRED_FIELDS` ([API.md](API.md#a-measurement)) |

## Client

The agent is **one** program with one entry point: `python mowato.py`. Its
modules are grouped by task:

| Folder | Module | Responsibility |
|---|---|---|
| `client/` | `agent.py` | Command line (`measure`, `run`, `config`, `autostart`) and the course of a run |
| | `output.py` | Readable terminal output |
| `collect/` | `measurement.py` | Collect all measurements with psutil: system, CPU, RAM and swap, disks, network, processes, users, uptime, battery |
| | `temperature.py` | Temperature sensors on Linux (psutil); on Windows no temperature is measured |
| `alerting/` | `checks.py` | Pass every measurement with its limit to `alarm.py` |
| | `alarm.py` | Logging and optional email; the levels come from `src/common/levels.py` |
| `transport/` | `message.py` | Bring the measurements into the format of the API ([API.md](API.md)) |
| | `delivery.py` | Send the measurement to the backend over HTTP, buffer it on errors and send it later |
| | `storage.py` | Write JSON files atomically, manage the buffer |
| `system/` | `config.py` | Read `config.json`, default values (thresholds from `src/common/`) |
| | `paths.py` | Default data folder on Windows and Linux |
| | `autostart.py` | Start every minute: Windows Task Scheduler or systemd timer |

A run (`python mowato.py run`) goes like this:

```mermaid
flowchart LR
    M[collect: measure_all] --> N[transport: build_message]
    N --> S[transport/storage: last_measurement.json]
    N --> P[alerting: checks + alarm → alarm.log, email]
    N --> V[transport/delivery: deliver_measurement]
    V -->|201| B[(Backend)]
    V -->|unreachable| PU[(buffer/)]
    PU -->|next run| V
```

The modules import each other by their full name (`from src.client.collect
import measurement`). That is why the program has to start from the main
folder. The start file `mowato.py` takes care of that.

## Backend

Three layers. Each layer only uses the ones below it:

| Layer | Folder | Content |
|---|---|---|
| HTTP | `api/` | One Flask *blueprint* (group of routes) per topic: `status.py` (`GET /status`), `measurements.py` (`POST /measurements`), `clients.py` (`GET /clients`, `GET /clients/<id>/measurements`); `auth.py` (bearer key), `errors.py` (every error as JSON) |
| Rules | `domain/` | `validation.py`: is a measurement valid? No Flask, no database |
| Storage | `db/` | `database.py` (`PostgresStorage`), `cleanup.py` (deletes old measurements, nightly CronJob) |

`app.py` only puts the parts together (`create_app(storage, config)`) and
starts the server; `config.py` reads the environment variables. Because
`create_app` gets the storage from outside, the tests pass in a fake storage
and need no database.

## Frontend

Also three layers:

| Layer | Folder | Content |
|---|---|---|
| Web | `web/` | `routes.py` (blueprint `pages`: `/`, `/clients/<id>`, `/alarms.json`, `/demo/test-alarm`, `/status`), `errors.py` (error pages), `security.py` (security headers) |
| Logic | `logic/` | `status.py` (level per measurement and client, offline), `display.py` (symbols, names, values as text, table cells), `overview.py` (overview page), `alarms.py` (which problems play a sound), `detail.py` (detail page, charts) – no Flask |
| Data | `data/` | `datasource.py` (`MockDataSource`, `ApiDataSource`, `CachingDataSource`), `mock_data.json` |

`app.py` chooses data source and clock, puts the parts together and starts
the server. `templates/` and `static/` stay next to `app.py`, where Flask
looks for them.

## Project structure

```text
.
├── .github/
│   ├── ISSUE_TEMPLATE/       Templates for tasks and bugs
│   ├── skills/               Skills for AI assistants
│   ├── workflows/            CI on Linux and Windows, backend image, client build
│   └── pull_request_template.md
├── docs/
│   ├── decisions/            Architecture decisions (ADR)
│   ├── README.md             Overview of all documents
│   └── *.md                  Architecture, API, Inventory, Roadmap, Tests …
├── .vscode/                  Editor settings, recommended extensions, MCP for Copilot
├── deploy/
│   ├── k3s/                  Manifests for the cluster
│   └── vagrant/              Scripts for the VM
├── experiments/              Scripts to try things out, not part of the product
├── src/
│   ├── common/               Shared by all three: levels, thresholds, field names
│   ├── client/               Agent: collect/, alerting/, transport/, system/
│   ├── backend/              api/ (HTTP), domain/ (rules), db/ (PostgreSQL)
│   └── frontend/             web/ (Flask), logic/ (calculation), data/ (data sources), templates/, static/
├── tests/                    Same folders as src/, plus:
│   ├── integration/          Agent and backend together over real HTTP
│   ├── test_architecture.py  Checks the import rule above
│   ├── test_contract.py      Checks the shared field names
│   └── test_start_local.py   Tests of start_local.py
├── mowato.py                 Start file of the agent
├── start_local.py            Starts everything locally for trying out
├── pyproject.toml            Settings for pytest and ruff
├── AGENTS.md                 Instructions for AI assistants
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── requirements.txt          Packages to run the programs
├── requirements-dev.txt      Plus pytest and ruff, for development and CI
└── Vagrantfile               VM with K3s for the deployment
```

Code lives in `src/`; only start files (`mowato.py`, `start_local.py`) are in
the main folder. Every test lies in the folder that mirrors its module, e.g.
the test of `src/backend/api/auth.py` is `tests/backend/api/test_auth.py`.

## Open architecture decisions

The complete, maintained list is in
[Decisions](decisions/README.md#open-questions-that-need-a-decision).

- How is the client installed on many computers?
- Time zone and schema version in the data format
  (basic format: [decision 0006](decisions/0006-api-data-format.md))
- How are configuration, secrets, updates and outages handled?
- Which Vagrant provider (e.g. VirtualBox) and which box (Linux distribution)
  for the K3s VM?
