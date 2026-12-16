# Inventory: what exists already?

As of December 2026. Please update when scripts are added, changed or moved.

## Overview

```mermaid
flowchart LR
    START[mowato.py] --> AG[src/client/agent.py]
    AG --> ME[measurement.py]
    ME --> TE[temperature.py]
    AG --> MS[message.py]
    AG --> CH[checks.py]
    CH --> AL[alarm.py]
    AL --> LV[src/common/levels.py<br/>check_value]
    AL -->|writes| LOG[(logs/alarm.log)]
    AL -.->|on hard limit| SMTP[SMTP server]
    AG --> DE[delivery.py]
    DE -->|POST /measurements| BE[Backend]
    DE --> ST[storage.py]
    ST -->|unreachable| BU[(buffer/)]
    AG --> CO[config.py]
    CO -->|reads| CFG[(config.json)]
    AG --> AU[autostart.py]
    AU -.-> TASK[Task Scheduler / systemd timer]
    MT[experiments/mailtest.py] --> AL
```

The agent is one program with one entry point (`python mowato.py`). It
measures everything, checks the limits and sends to the backend. If a
measurement does not arrive, it buffers it and sends it with the next run.

## Modules and scripts

| File | Purpose | Call | Platform | Tests |
|---|---|---|---|---|
| `src/common/levels.py` | The levels `OK`, `SOFT`, `HARD` and `check_value()`, shared by client, backend and frontend | Imported | all | ✅ `tests/common/test_qs_limits.py` |
| `src/common/thresholds.py` | Default soft and hard limits per metric (`DEFAULT_THRESHOLDS`), temperature limit of the agent | Imported | all | ✅ through `tests/client/system/test_config.py`, `tests/frontend/logic/test_status.py` |
| `src/common/contract.py` | Field names of a measurement (`REQUIRED_FIELDS`, `METRIC_FIELDS` …), shared by agent and backend | Imported | all | ✅ `tests/test_contract.py` |
| `src/client/alerting/alarm.py` | Two-level alarm system: check a value against soft and hard limit (`check_value()` from `src/common/levels.py`), log the message, send an email on the hard limit | Imported by other modules | all | ✅ `tests/client/alerting/test_alarm.py` |
| `mowato.py` | Start file of the agent in the main folder | `python mowato.py --help` | Windows and Linux | ✅ through `tests/integration/test_agent_backend.py` |
| `start_local.py` | Starts PostgreSQL (Docker), backend, frontend and agent together for trying things out; new random keys on every start, agent data in `.local/agent/`; `Ctrl+C` stops everything | `python start_local.py` (`--mock-only`, `--interval N`) | Windows and Linux (Windows not tried by hand yet) | ✅ `tests/test_start_local.py` (environment, config, options; Docker and processes tried by hand) |
| `src/client/agent.py` | Command line and flow: `measure` (show), `run` (measure, check, send; repeated with `--interval`), `config`, `autostart setup/remove`; exit code 0 sent, 1 buffered/rejected, 2 error | `python mowato.py run` | Windows and Linux | ✅ `tests/client/test_agent.py`, `tests/integration/test_agent_backend.py` |
| `src/client/collect/measurement.py` | Collects all measurements: system, CPU (total, per core, frequency, load average), RAM and swap, real disks (without snap/CD), network, processes with correct CPU load (without Linux kernel threads), users (from `loginctl` if there is no `utmp`), uptime, battery | Imported | Windows and Linux | ✅ `tests/client/collect/test_measurement.py` |
| `src/client/collect/temperature.py` | Temperatures through psutil on Linux; on Windows no temperature is measured (decision 0019); highest CPU value as `cpu_celsius` | Imported | Linux (Windows: no temperature, see 0019) | ✅ `tests/client/collect/test_temperature.py` |
| `src/client/transport/message.py` | Builds the message in the API format; `disk_percent` is the fullest drive; everything else under `details` | Imported | all | ✅ `tests/client/transport/test_message.py` (also checks against `validate_measurement` of the backend) |
| `src/client/alerting/checks.py` | Passes every measurement with a limit to `alarm.py` | Imported | all | ✅ `tests/client/alerting/test_checks.py` |
| `src/client/transport/delivery.py` | Sends over HTTP (`urllib`) with a bearer key; sends the buffer first, then the new measurement; buffers on network errors, 401/403 and 5xx, discards on 400 | Imported | all | ✅ `tests/client/transport/test_delivery.py`, `tests/integration/test_agent_backend.py` |
| `src/client/transport/storage.py` | Writes JSON atomically; buffer with one file per measurement, at most one week (10 080 files) | Imported | all | ✅ `tests/client/transport/test_storage.py` |
| `src/client/system/config.py` | Reads `config.json`, adds default values, reports typos in setting names | Imported | all | ✅ `tests/client/system/test_config.py` |
| `src/client/system/autostart.py` | Windows task `MoWaTo-Agent` (every minute, without admin rights) or systemd timer `mowato-agent.timer` | `python mowato.py autostart setup` | Windows and Linux | ✅ `tests/client/system/test_autostart.py` (only commands and files, not really set up) |
| `src/client/output.py` | Readable terminal output of the measurements | Imported | all | ✅ `tests/client/test_output.py` |
| `src/client/system/paths.py` | Per-user data folder on Windows and Linux | Imported | Windows and Linux | ✅ `tests/client/system/test_paths.py` |
| `experiments/mailtest.py` | Tests sending mail against a local SMTP test server (port 1025) | see below | all | – |
| `src/frontend/config.py` | Reads the environment variables of the frontend (`MOWATO_DATA_SOURCE`, `MOWATO_BACKEND_URL`, `MOWATO_READ_KEY` …) | Imported by the frontend | all | ✅ `tests/frontend/test_config.py` |
| `src/frontend/data/datasource.py` | `MockDataSource` (clients and measurements from `mock_data.json`), `ApiDataSource` (from the backend with the read key), `CachingDataSource` (keeps answers for a few seconds); methods `get_clients()`, `get_history(client_id)` | Imported by the frontend | all | ✅ `tests/frontend/data/test_datasource.py` |
| `src/frontend/data/mock_data.json` | Made-up clients and measurements, contains all test cases from the [Frontend plan](Frontend-Plan.md#cases-that-must-appear-in-the-mock-data) | – | – | ✅ checked in `tests/frontend/logic/test_status.py` |
| `src/frontend/logic/status.py` | Calculate the status per measurement and client (through `check_value()` from `src/common/levels.py`, limits from `src/common/thresholds.py`), detect offline clients, list exceeded limits (`measurement_problems`), display level per client (`display_level`); provisional limits | Imported by the frontend | all | ✅ `tests/frontend/logic/test_status.py` |
| `src/frontend/logic/display.py` | Formatting shared by all pages: values, times, bars, appearance per level, table cells, sort order | Imported by the frontend | all | ✅ `tests/frontend/logic/test_display.py` |
| `src/frontend/logic/overview.py` | Data of the overview page: tiles, current problems, table | Imported by the frontend | all | ✅ `tests/frontend/logic/test_overview.py` |
| `src/frontend/logic/alarms.py` | Alarms for the sound (`alarm_messages`, `SOUND_FOR`), test alarm (`build_test_alarm`) | Imported by the frontend | all | ✅ `tests/frontend/logic/test_alarms.py` |
| `src/frontend/logic/detail.py` | Detail page with time ranges and charts (`build_detail`, `build_charts`) | Imported by the frontend | all | ✅ `tests/frontend/logic/test_detail.py` |
| `src/frontend/web/routes.py` | The pages as a Flask blueprint: `/` overview, `/clients/<id>` detail page, `/alarms.json` with the problems that trigger the alarm sound, `/status`; only with mock data `POST /demo/test-alarm` for demonstrations | Imported by `app.py` | all | ✅ `tests/frontend/web/test_routes.py` |
| `src/frontend/web/errors.py`, `src/frontend/web/security.py` | Error pages and security headers | Imported by `app.py` | all | ✅ `tests/frontend/web/test_routes.py` |
| `src/frontend/app.py` | Builds the Flask application (`create_app(data_source, clock)`): picks the data source and clock, registers the blueprint | `python -m src.frontend.app` | all | ✅ `tests/frontend/test_app.py` |
| `src/frontend/templates/` | Jinja2 templates: `base.html` (header with the buttons "Sound on/off" and, only with mock data, "Test alarm"), `overview.html`, `client.html` (detail page), `error.html`, `_macros.html` | Used by `web/routes.py` | all | ✅ checked in `tests/frontend/web/test_routes.py` |
| `src/frontend/static/style.css` | Look of the pages: colours as variables, tiles, badges per level, bars, grey row for offline, narrow window | Loaded by the browser | all | ✅ delivery checked in `tests/frontend/web/test_routes.py` |
| `src/frontend/static/alarm.js` | Asks `/alarms.json` every 10 seconds, shows a notice on a new hard or offline alarm and plays a sound (only after a click on "Sound on") | Loaded by the browser | all | ⚠️ only delivery checked, test the behaviour in the browser by hand |
| `src/frontend/static/history.js` | Draws the charts of the detail page with Chart.js (`static/vendor/`) | Loaded by the browser | all | ⚠️ only delivery checked |
| `src/backend/app.py` | Builds the backend (Flask, `create_app(storage, config)`) from the blueprints in `api/`; port 5001 | `python -m src.backend.app` (needs `MOWATO_DATABASE_URL`, `MOWATO_CLIENT_KEY`, `MOWATO_READ_KEY`) | all | ✅ `tests/backend/test_app.py` |
| `src/backend/api/status.py`, `measurements.py`, `clients.py` | The endpoints as blueprints: `GET /status`, `POST /measurements` with a check of all fields (`validate_measurement`), `GET /clients`, `GET /clients/<id>/measurements` | Imported by `app.py` | all | ✅ `tests/backend/test_app.py` |
| `src/backend/api/errors.py` | Error answers as JSON, logging | Imported by `app.py` | all | ✅ `tests/backend/test_app.py` |
| `src/backend/api/auth.py` | Checks the `Authorization: Bearer <key>` header | Imported by the backend | all | ✅ `tests/backend/api/test_auth.py` |
| `src/backend/domain/validation.py` | Checks a measurement and lists all errors | Imported by the backend | all | ✅ `tests/backend/domain/test_validation.py` |
| `src/backend/config.py` | Reads the environment variables of the backend | Imported by the backend | all | ✅ `tests/backend/test_config.py` |
| `src/backend/db/database.py` | `PostgresStorage`: creates the tables `clients` and `measurements`, stores measurements, returns clients and history in the format of the frontend | Imported by the backend | all | ✅ `tests/backend/db/test_database.py` (only with a test database) |
| `src/backend/db/cleanup.py` | Deletes measurements older than `MOWATO_RETENTION_DAYS` (default 30, [decision 0008](decisions/0008-measurement-retention.md)) | `python -m src.backend.db.cleanup` | all | ✅ `tests/backend/db/test_cleanup.py` |
| `src/backend/Dockerfile` | Container image of the backend: copies `src/__init__.py`, `src/common/`, `src/backend/`; runs as user 10001 with waitress on port 5001 | `docker build -f src/backend/Dockerfile -t mowato-backend .` | Linux container | ⚠️ built by the workflow on every PR |
| `src/frontend/Dockerfile` | Container image of the frontend, same pattern, port 5000 | `docker build -f src/frontend/Dockerfile -t mowato-frontend .` | Linux container | ⚠️ built and started by hand (mock data, `/status` 200) |
| `.github/workflows/backend-image.yml`, `frontend-image.yml` | Build the images on PRs; on `main` push them to `ghcr.io/gruppe-666/mowato-backend` / `mowato-frontend` (public) | runs on GitHub | – | ✅ backend build runs in every PR |
| `.github/workflows/client-build.yml` | Builds the agent with PyInstaller for Linux and Windows, real measurement as smoke test; on `main` uploads to the release `latest` ([0017](decisions/0017-client-release-latest.md)) | runs on GitHub | Linux, Windows | ✅ build green on both, release only on `main` |
| `deploy/k3s/` | Manifests: namespace, backend (Keel annotations), ingress `backend.mowato.local`, CronJob `cleanup` at 03:00, frontend with basic auth on `frontend.mowato.local`; `secrets.yaml.example` without real values | `kubectl apply -f deploy/k3s/` (done by `deploy.sh`) | K3s | ⚠️ YAML parsed only, not tried in the VM yet |
| `Vagrantfile`, `deploy/vagrant/` | Test VM (VirtualBox, Ubuntu 24.04): K3s, PostgreSQL as Docker container outside K3s, secrets, Keel, first deploy ([0014](decisions/0014-vagrant-test-vm.md)–[0016](decisions/0016-database-outside-k3s.md)) | `python deploy/vagrant/setup_vm.py`, see [Deployment](Deployment.md) | host: Windows and Linux | ⚠️ `vagrant validate`, `bash -n` only; first `vagrant up` open |
| `pyproject.toml` | Settings for pytest (import path, test folder) and ruff (rules, line length, `src` counts as our own code); no build settings, MoWaTo is not installed as a package. The start commands do not change | read by `pytest` and `ruff check .` | all | – (configuration) |
| `requirements.txt`, `requirements-dev.txt`, `src/backend/requirements.txt`, `src/frontend/requirements.txt` | Packages with minimum versions. `requirements.txt`: runtime packages (includes the backend and frontend lists). `requirements-dev.txt`: adds pytest and ruff (ruff pinned to a minor version) | `pip install -r requirements-dev.txt` | all | – (configuration) |

The data folder comes from `src/client/system/paths.py`: on Windows
`%LOCALAPPDATA%\MoWaTo\`, on Linux `$XDG_STATE_HOME/MoWaTo/` (otherwise
`~/.local/state/MoWaTo/`). It can be changed with `--data-dir`. Inside:

| File / folder | Content |
|---|---|
| `config.json` | Settings (optional, create with `python mowato.py config`) |
| `last_measurement.json` | Last measurement as it went to the backend (overwritten every time) |
| `buffer/` | Measurements that have not reached the backend yet |
| `logs/agent.log` | What every run did, errors with traceback |
| `logs/alarm.log` | Exceeded limits |

`python mowato.py autostart setup` starts the run every minute
([decision 0003](decisions/0003-scheduled-measurement.md)): on Windows as the
task `MoWaTo-Agent` with `pythonw.exe` (no window), on Linux as a systemd
timer of the user. Both run without administrator rights
([decision 0009](decisions/0009-agent-client-id-privileges-disk.md)) and only
while the user is logged in. On Linux, `loginctl enable-linger` makes the
timer run without a login too. The old task `MoWaTo-Monitoring` is removed
during setup.

Temperature on Windows: without administrator rights Windows mostly reports
no CPU temperature. Then `temperature_celsius` is `null`, and the reason is
in `details.temperature.hint`.

### Frontend

The frontend is built with Flask following the [Frontend plan](Frontend-Plan.md).
The overview page shows tiles with the number of clients per level, a list of
the current problems with their reason and a table with all measurements,
highlighted with colour and symbol. A click on a client opens the detail page
with charts of the history. If a new alarm (hard or offline) comes in while
the page is open, it shows a notice and plays a sound.

```mermaid
flowchart LR
    APP[src/frontend/app.py] --> WEB[src/frontend/web/routes.py]
    APP --> DS[src/frontend/data/datasource.py]
    WEB --> LO[src/frontend/logic/<br/>overview, detail, alarms, display]
    LO --> ST[src/frontend/logic/status.py]
    WEB -->|fills| TPL[templates/*.html]
    TPL -->|includes| CSS[static/style.css]
    TPL -->|includes| JS[static/alarm.js]
    JS -->|asks every 10 s| API["/alarms.json (web/routes.py)"]
    ST --> LV[src/common/levels.py<br/>check_value]
    DS -->|reads| MD[(mock_data.json)]
    DS -.->|MOWATO_DATA_SOURCE=api| BE[Backend]
```

Starting (from the main folder, venv activated):

```bash
python -m src.frontend.app
```

Then open <http://127.0.0.1:5000> in the browser, stop with `Ctrl+C`. With
mock data the page uses the fixed time 2026-12-10 09:05 (`MOCK_NOW` in
`app.py`), so that not all clients appear offline. Real data from the backend:
see [Frontend plan](Frontend-Plan.md#configuration).

Changing the mock data: edit `src/frontend/data/mock_data.json` and then run
`python -m pytest tests/frontend`. A test checks that all cases from the plan
still appear.

**Demonstrating or testing the alarm sound by hand.** pytest does not check
the JavaScript, so do it like this:

1. Start the frontend, open the page, click "🔕 Sound off" at the top right.
   The button shows "🔔 Sound on", and a test sound plays.
2. Click "🧪 Test alarm". At once: a falling "dong-dong" and a red notice at
   the top "New alarm: demo-pc – Test alarm no. 1 (demo only)". Every further
   click triggers a new test alarm.

The test alarm takes the same way as a real one: the browser sends
`POST /demo/test-alarm`, the server remembers a made-up alarm, and
`/alarms.json` returns it with the next request. The button and the address
exist **only with mock data**. After a restart of the server the test alarms
are gone.

Without the button, with changed data: in `src/frontend/data/mock_data.json`, for
`pc-lab-01` in the last measurement (09:00) set `disk_percent` from `72.5` to
`95` and save. After at most 10 seconds it beeps with
"pc-lab-01 – Disk 95 % (hard limit 90 %)". Afterwards set the value back to
`72.5`, the test for the mock data expects exactly this value.

After changes to the code, stop the server with `Ctrl+C` and start it again.
A running server otherwise only knows the old state.

Good to know:

- Browsers only play sounds after a click on the page (autoplay block). After
  "reload page" the sound is off again and must be switched on again.
- What was already a problem when the page was opened does not beep. If only
  the value rises (95 % → 96 %), it does not beep either, it is the same
  problem. If soft becomes hard, or a problem disappears and comes back, it
  beeps.
- If the page is in a background tab, some browsers ask less often. The sound
  can then come up to about a minute later.

### Backend

The backend receives measurements through `POST /measurements`, checks them
and stores them in PostgreSQL. The frontend can request them through
`GET /clients` and `GET /clients/<id>/measurements` in the format of the mock
data. Clients and frontend log in with a key
([decision 0007](decisions/0007-client-authentication.md)). Endpoints,
fields and examples: [API.md](API.md).

```mermaid
flowchart LR
    CL[Client] -->|POST /measurements| API[src/backend/api/]
    FE[Frontend] -->|GET /clients| API
    API --> VA[src/backend/domain/validation.py<br/>validate_measurement]
    API --> DB[src/backend/db/database.py<br/>PostgresStorage]
    DB -->|SQL| PG[(PostgreSQL)]
```

Starting: see [API.md](API.md#starting). A database to try things out is
started with Docker as in [Tests](Tests.md#database-tests). Running in K3s:
[Deployment](Deployment.md).

Tested on 2026-12-15 on Linux (Python 3.14, PostgreSQL 17 in Docker): all
unit tests, all database tests and a run by hand with `curl`. Not tried by
hand on Windows yet.

### Alarm levels in `alarm.py`

| Level | Condition | Reaction |
|---|---|---|
| `ok` | value ≤ soft limit | nothing |
| `soft` | soft limit < value ≤ hard limit | entry in `alarm.log` |
| `hard` | value > hard limit | like `soft` + email, if mail settings were given |

Format of a message: `date time | hostname | info text | value`

### Commands and settings of the agent

Full help with `python mowato.py --help` and e.g.
`python mowato.py run --help`.

| Command | Meaning |
|---|---|
| `python mowato.py measure` | Measure once and show it readably, send nothing |
| `python mowato.py measure --json` | Show the message as it would go to the backend |
| `python mowato.py run` | Measure once, check, store and send |
| `python mowato.py run --interval 60` | Every minute until Ctrl+C (for demonstrations) |
| `python mowato.py run --interval 5 --runs 3` | Three times, 5 seconds apart |
| `python mowato.py run --backend-url http://…:5001` | Another backend than in `config.json` |
| `python mowato.py config` | Create `config.json` with default values and show it |
| `python mowato.py autostart setup` / `remove` | Switch the background run every minute on or off |

Settings in `config.json` (missing entries have the default value):

| Setting | Default | Meaning |
|---|---|---|
| `backend_url` | `http://127.0.0.1:5001` | Address of the backend |
| `client_key` | `null` | Key for the login, must match `MOWATO_CLIENT_KEY` in the backend. **Secret** |
| `client_id` | `null` = hostname | Name under which the client appears in the frontend |
| `process_limit` | 5 | How many processes per list (CPU, RAM) are sent along |
| `thresholds` | as in the frontend (`status.py`), temperature 80 / 90 °C | Soft and hard limit per measurement, e.g. `{"cpu_percent": {"soft_limit": 70, "hard_limit": 90}}` |
| `mail` | `null` = no mail | Settings as for `alarm.send_email`: `server`, `port`, `tls`, `sender`, `recipient`, optionally `user`, `password` |

The temperature limits 80 / 90 °C are a first proposal and not decided yet.

A `config.json` from before [decision 0011](decisions/0011-project-language-english.md)
with German names (`client_schluessel`, `grenzwerte` …) is no longer
understood: create it again with `python mowato.py config`.

### Testing mail locally

For tests you need no real mail server. A local test server accepts mails and
only shows them, e.g. with [aiosmtpd](https://aiosmtpd.aio-libs.org/) (must be
installed separately):

```bash
python -m aiosmtpd -n -l localhost:1025
```

In a second terminal (from the main folder):

```bash
python -m experiments.mailtest
```

Or with the real agent. To do so, create a `config.json` in a data folder of
its own, whose very low limits surely exceed the hard limit:

```json
{
  "thresholds": {"process_count": {"soft_limit": 1, "hard_limit": 2}},
  "mail": {"server": "localhost", "port": 1025, "tls": false,
           "sender": "agent@test.local", "recipient": "admin@test.local"}
}
```

```bash
python mowato.py --data-dir mailtest run
```

`"tls": false` is needed because the test server offers no encryption
(STARTTLS). Otherwise no mail is sent, and the log says
`STARTTLS extension not supported by server`.

#### Result of the test (7 December 2026)

Tested on Windows 11 (Python 3.12) and Linux (Python 3.13):

| Case | Result |
|---|---|
| `python -m experimente.mailtest` (old name) | ✅ Mail arrives at the test server |
| the former `monitoring.py` with a low hard limit and `--kein-tls` | ✅ Message in the terminal, entry in the log, mail with the message text arrives |
| As above, but without `--kein-tls` | ✅ No crash, the error is printed and logged |
| As above, but the test server is not running | ✅ No crash, the error "connection refused" is printed and logged |

Not tested: sending through a real mail server with TLS and login.

Real credentials for mail servers **never** belong in the repository.

## Known construction sites

These points were noticed while looking through the code. They are good
issues. Please tick them off or remove them when done.

- [ ] Not all functions have docstrings.
- [x] `deployment-diagram.md` is in `docs/` now (it was in the main folder).
- [x] The CI tests on Linux and Windows
      ([decision 0001](decisions/0001-operating-systems.md)).
- [ ] The CI uses a fixed Python version. Agree in the team which version
      everyone uses locally, and record it as a [decision](decisions/README.md).
- [ ] The new agent was only tried by hand on Linux. On Windows, test
      `python mowato.py measure` and `autostart setup` (the CI only runs the
      automatic tests on Windows).
- [ ] `autostart setup` is only tested with fakes, not really set up on a
      computer.
- [ ] When the hard limit is exceeded, every run sends a mail, so up to one
      per minute. A quiet period ("at most one mail per hour") is missing.
