# Frontend plan: first with mock data, then with real data

As of December 2026. Steps 1 to 5 and 7 are implemented, see
[Progress](#progress).

Technology: Python with **Flask** and pages generated on the server, see
[decision 0002](decisions/0002-frontend-technology.md).

## Goal

According to the [Roadmap](Roadmap.md#m5-web-frontend) the frontend should:

1. show all clients with their current status (`ok`, `soft`, `hard`),
2. show the history of the measurements for one client,
3. highlight exceeded limits.

## Why mock data first?

When the frontend work started, backend and database (M3) did not exist yet.
Had we waited for them, nobody could have worked on the frontend. That is why
a **mock data source** returns made-up but realistic data from a JSON file.
This has three advantages:

- The frontend can be built and tested right away.
- We can build in difficult cases on purpose (hard limit, client offline,
  missing temperature) that rarely happen in real data.
- The data format of the mock data was a first proposal for what the backend
  has to return.

## Structure

The pages **never** fetch their data directly, but always through a data
source. The data source exists in two versions with the same methods:

```mermaid
flowchart LR
    S["Pages<br/>(web/routes.py + logic/ + templates)"] --> ST["logic/status.py<br/>calculate status"]
    S --> DS{"Data source"}
    ST --> AL["src/common/levels.py<br/>check_value()"]
    DS -->|mock| M["MockDataSource<br/>reads mock_data.json"]
    DS -->|api| A["ApiDataSource<br/>asks the backend"]
```

This is the same pattern as `mail_sender` in `alarm.py`: in the test,
`check_alarm` gets a fake instead of the real mail delivery. Here the pages
get a mock data source instead of the real backend. For real data, only
`ApiDataSource` had to be written; the pages stayed unchanged.

### Files

```text
src/frontend/
├── app.py              Builds the application: data source, clock, blueprint
├── config.py           Read the environment variables
├── web/                Everything that knows Flask
│   ├── routes.py       The pages and /alarms.json as a blueprint
│   ├── errors.py       Error pages (404, backend unreachable)
│   └── security.py     Security headers
├── logic/              Calculations for the pages, no Flask
│   ├── status.py       Status per measurement and client, detect offline
│   ├── display.py      Symbols, names, values as text, table cells
│   ├── overview.py     Tiles, current problems, table
│   ├── alarms.py       Which problems play a sound, test alarm
│   └── detail.py       Detail page, time ranges, charts
├── data/
│   ├── datasource.py   MockDataSource, ApiDataSource, CachingDataSource
│   └── mock_data.json  Made-up clients and measurements
├── static/
│   ├── style.css       Look of the pages, colours per status
│   ├── alarm.js        Sound and notice on a new alarm
│   ├── history.js      Charts on the detail page
│   └── vendor/         Chart.js
└── templates/
    ├── base.html       Frame of every page
    ├── _macros.html    Reused pieces (badge, table cell)
    ├── overview.html   List of all clients
    ├── client.html     History of a client
    └── error.html      Error pages (404, backend unreachable)
```

The tests in `tests/frontend/` have the same folders (`web/`, `logic/`,
`data/`).

`data/` and `logic/` do **not** depend on Flask.
Only `app.py`, `web/` and the templates know Flask. That way data source, status logic
and display can be tested without a web server.

### Methods of the data source

| Method | Returns |
|---|---|
| `get_clients()` | List of all clients with their last measurement |
| `get_history(client_id)` | All measurements of a client, sorted by time. Unknown ID: `KeyError` |

## Configuration

The frontend reads its settings from environment variables
(`src/frontend/config.py`):

| Variable | Default | Meaning |
|---|---|---|
| `MOWATO_DATA_SOURCE` | `mock` | `mock` (data from `mock_data.json`) or `api` (data from the backend) |
| `MOWATO_BACKEND_URL` | – | Address of the backend, e.g. `http://127.0.0.1:5001`. Required for `api` |
| `MOWATO_READ_KEY` | – | Read key of the backend ([decision 0007](decisions/0007-client-authentication.md)). Required for `api`. **Secret** |
| `MOWATO_HOST` | `127.0.0.1` | Address the frontend listens on |
| `MOWATO_PORT` | `5000` | Port |
| `MOWATO_CACHE_SECONDS` | `5` | How long answers of the backend are kept, so that several browsers share one request |
| `MOWATO_BEHIND_PROXY` | off | `1` if the frontend runs behind a proxy (e.g. Traefik in K3s) |

Real data, with the backend running locally (see [API.md](API.md#starting)):

```bash
# Linux
export MOWATO_DATA_SOURCE=api
export MOWATO_BACKEND_URL=http://127.0.0.1:5001
export MOWATO_READ_KEY=read-key-0123456789
python -m src.frontend.app
```

```powershell
# Windows (PowerShell)
$env:MOWATO_DATA_SOURCE = "api"
$env:MOWATO_BACKEND_URL = "http://127.0.0.1:5001"
$env:MOWATO_READ_KEY = "read-key-0123456789"
python -m src.frontend.app
```

The key is a placeholder and must match `MOWATO_READ_KEY` of the backend.

## Container image and K3s

- **Image:** `src/frontend/Dockerfile`, built by
  `.github/workflows/frontend-image.yml` as
  `ghcr.io/gruppe-666/mowato-frontend:latest` (and with the commit ID). Same
  pattern as the backend ([decision 0010](decisions/0010-image-registry-ghcr.md)).
  The image starts `python -m src.frontend.app` with waitress as a
  non-root user.
- **Local test with Docker** (mock data, no backend needed):

  ```bash
  docker build -f src/frontend/Dockerfile -t mowato-frontend .
  docker run --rm -p 5000:5000 -e MOWATO_DATA_SOURCE=mock mowato-frontend
  curl localhost:5000/status
  ```

- **Cluster:** `deploy/k3s/50-frontend.yaml` contains Deployment, Service,
  Traefik middleware and Ingress for `frontend.mowato.local`. Keel rolls out new
  images every 2 minutes (annotations on the Deployment).
- **Only one pod** (`replicas: 1`): each pod has its own cache, so two pods
  could show slightly different data for a few seconds.
- **Probes** both on `/status`. That page deliberately does not ask the
  backend: if the backend is gone, the frontend still answers and shows
  "backend not reachable".
- **Read-only file system:** the container cannot write to its own file system,
  only to `/tmp` (memory volume). Python does not write `.pyc` files.
- **Login:** Traefik basic auth in front of the ingress, secret
  `mowato-frontend-auth` (type `kubernetes.io/basic-auth`, created by hand).
  The frontend code has no login. See
  [decision 0018](decisions/0018-frontend-chartjs-basic-auth.md) and
  [Deployment](Deployment.md).
- **Key:** `MOWATO_READ_KEY` is taken from the secret `mowato-secrets` only
  as this one key, not with `envFrom`, so the frontend does not see the
  database password.

## Data format

The same format as the answers of the backend ([API.md](API.md#answers)):

```json
{
  "clients": [
    {
      "id": "pc-lab-01",
      "hostname": "pc-lab-01",
      "operating_system": "Windows",
      "measurements": [
        {
          "timestamp": "2026-12-10T09:00:00",
          "disk_percent": 72.5,
          "process_count": 180,
          "cpu_percent": 35.0,
          "ram_percent": 61.2,
          "temperature_celsius": null
        }
      ]
    }
  ]
}
```

Rules:

- Timestamps in ISO 8601 format (`YYYY-MM-DDThh:mm:ss`), which Python can read
  with `datetime.fromisoformat`.
- If a measurement is missing (e.g. temperature on Windows), it is `null`
  ([decision 0001](decisions/0001-operating-systems.md): "not available"
  instead of a crash).
- The **status is not in the data**, it is calculated with `check_value()`
  from `alarm.py`. That way the same rule applies everywhere.

## Status and limits

- Status of a measurement per value: `check_value(value, soft_limit, hard_limit)`.
- Status of a client: the **worst** level of its last measurement
  (`hard` before `soft` before `ok`).
- **Offline:** the last measurement is older than a fixed time. The function
  gets the current time as a parameter (`now`), so that tests always end the
  same way.

Provisional limits, collected in one place in `DEFAULT_THRESHOLDS` in `src/common/thresholds.py` (used as `THRESHOLDS` in `logic/status.py`):

| Measurement | Soft limit | Hard limit | Origin |
|---|---|---|---|
| Disk % | 80 | 90 | Shared default (`src/common/thresholds.py`) |
| Process count | 250 | 400 | Shared default (`src/common/thresholds.py`) |
| CPU % | 80 | 95 | **provisional**, not decided yet |
| RAM % | 80 | 95 | **provisional**, not decided yet |
| Offline after | 5 minutes | | **provisional**, depends on the measuring interval |

The final values are an open question in the
[decisions](decisions/README.md#open-questions-that-need-a-decision).

## Cases that must appear in the mock data

| Case | Why |
|---|---|
| Client with all values in the green range | Normal case |
| Client exactly on the soft limit (e.g. disk 80.0 %) | Edge case: is this still `ok`? (Yes, according to `check_value`) |
| Client above the soft limit | Highlighting `soft` |
| Client above the hard limit | Highlighting `hard` |
| Linux client with temperature, Windows client without | Missing values (`null`) |
| Client without measurements | An empty list must not crash anything |
| Client whose last measurement is hours old | Detection of "offline" |

## Steps

Every step is its own issue with its own branch and pull request.

```mermaid
flowchart LR
    S1[1 Vote on ADR] --> S3
    S2[2 Mock data +<br/>data source] --> S3[3 Overview]
    SS[2b Status logic] --> S3
    S3 --> S4[4 Highlighting]
    S3 --> S5[5 Detail view]
    S4 --> S6[6 Docs]
    S5 --> S6
    S6 -.->|after M3| S7[7 Real data]
```

Steps 2 and 2b can be worked on in parallel by different people.

### Progress

- [x] 1 Vote on decision 0002 (team): accepted, web framework Flask
- [x] 2 Mock data and data source: `src/frontend/data/mock_data.json`,
      `src/frontend/data/datasource.py`
- [x] 2b Status logic: `src/frontend/logic/status.py`
- [x] 3 Overview: `src/frontend/app.py`,
      `src/frontend/templates/overview.html`
- [x] 4 Highlighting: `src/frontend/static/style.css`, `APPEARANCE` in `logic/display.py`
- [x] 5 Detail view: `templates/client.html`, `build_detail()` in `logic/detail.py`,
      charts with Chart.js (`static/history.js`)
- [ ] 6 Docs (largely done in [Inventory](Inventory.md#frontend))
- [x] 7 Real data: `ApiDataSource` and `CachingDataSource`, see
      [Configuration](#configuration)

Settled while implementing 2 and 2b:

- `get_clients()` returns per client `id`, `hostname`, `operating_system`
  and `last_measurement`. Without measurements `last_measurement` is `None`.
- `client_status(None)` returns `None` (shown e.g. as "no data").
- `is_offline(None, now)` returns `True`: a client that never reported has no
  current report.
- Exactly `OFFLINE_AFTER` old still counts as online (as with `check_value`:
  it only becomes critical *above* the limit).
- The temperature is shown but not rated yet, because there are no limits for
  it in the frontend.
- **Chart.js drawing order** (`static/history.js`): Chart.js draws datasets
  with a *lower* `order` on top. The limit lines have `order: 0`, the
  measurement `order: 1`. Without this the filled area covered the dashed
  limit lines on disk and processes once the value was above the limit.

Settled while implementing 3:

- `create_app(data_source, clock)` builds the Flask application (app
  factory). Data source and clock come from outside, like `mail_sender` in
  `alarm.py`. Without them, the data source is chosen through
  `MOWATO_DATA_SOURCE`.
- **Fixed clock for mock data:** the mock data has fixed timestamps
  (2026-12-10). With the real time, all clients would be offline. That is why
  the page uses `MOCK_NOW` (2026-12-10 09:05) with mock data, and
  `datetime.now` with the backend.
- `build_overview(clients, now)` calculates the table rows, the template only
  shows them. That way the logic can be tested without Flask.
- For a client without measurements the status says "no data".

Settled while implementing 4 (including the rework of the overview):

- **Layout of the page:** header with the time of the data, tiles "At a
  glance" (total, ok, soft, hard, offline, no data), list "Current problems",
  table "All clients", legend.
- **One level per client** (`display_level()` in `status.py`): no data,
  offline, hard, soft or ok. **Offline comes first**: a client with an old
  measurement is no longer shown green, but grey as "offline (last: ok)". That
  way the tiles add up exactly to "total".
- **Current problems** (`current_problems()` in `logic/overview.py`): one entry per
  exceeded limit, e.g. "Disk 95.5 % (hard limit 90 %)", plus offline clients
  with their duration. Sorted hard, soft, offline, then by hostname. Offline
  clients only appear with "offline for …", not with their outdated limits.
  "No data" is not a problem (new client).
- **Table:** columns CPU, RAM, Disk, Processes, Temperature with value and
  bar (pure CSS), coloured by the level of the single value. Missing values:
  "not available". The status column names the reason ("hard: Disk"), but
  only the values of the worst level. "Last report" relative ("5 min ago"),
  the exact date as a tooltip. Sorted: hard, soft, offline, no data, ok.
- **Bars:** for percentages as wide as the value, for processes relative to
  the hard limit, none for the temperature (no limits). The width is in the
  HTML as `style="width: …%"`, everything else is in `style.css`.
- `APPEARANCE` in `logic/display.py` sets symbol and CSS class per level:
  ✔ ok, ⚠ soft, ✖ hard, ⊘ offline, ? no data. Colour is only an addition.
- `METRICS` in `logic/display.py` only contains names and units of the
  measurements. The limits are only in `THRESHOLDS` in `status.py`.
- The hostname is a link to `/clients/<id>`.
- Tests that search the HTML only check one section (`table_body()`,
  `problem_list()` in `tests/frontend/helpers.py`). Legend and problem list contain the same
  classes and texts and would otherwise always make such tests green.

In addition (not in the original plan): **alarm sound in the browser**

- If a new alarm comes in while the overview is open, there is a notice at
  the top of the page and two falling tones in the style of an error message
  (`ALARM_TONES` in `alarm.js`). Sound only on **hard** and **offline**
  (`SOUND_FOR` in `logic/alarms.py`), not on soft, matching `alarm.py`, where also
  only hard triggers an email.
- **First JavaScript in the project:** `static/alarm.js`. A page that is only
  generated by the server does not notice that something changes. For that,
  the browser itself must ask regularly (polling). Decision 0002 allows "some
  JavaScript" for such cases.
- `alarm.js` asks the address `/alarms.json` every `POLL_SECONDS` (10). Which
  problems trigger a sound is decided by Python (`alarm_messages()`), so that
  pytest can check it. The script only compares which keys are new.
- **Key per problem** (`problem_key()`): `id|metric|level`, for offline
  `id|offline|offline`. The text is not suited for comparing, because it
  contains the value and changes with every measurement.
- **Autoplay block:** browsers only play sounds after a click. That is why
  there is the button "Sound on/off" with a test sound. After a reload it is
  off again.
- **Test alarm for demonstrations:** button "🧪 Test alarm" →
  `POST /demo/test-alarm` → the server remembers a made-up alarm
  (`build_test_alarm()`, every time with a new number in the key) →
  `/alarms.json` returns it. Button and address only exist with mock data
  (`with_test_alarm` in `create_app`); with real data the address answers 404.
  POST instead of GET, because something changes on the server.
- Only the delivery of `alarm.js` is tested automatically, not the behaviour
  in the browser. Guide for testing by hand: see
  [Inventory](Inventory.md#frontend).

## Issue texts

To copy into GitHub (template "Task", milestone M5).

### Issue 1: Vote on decision 0002 frontend technology

**What should be done?**
Read the draft `docs/decisions/0002-frontend-technology.md` in the team,
discuss it in the pull request and set the status to "accepted".

**Why?**
Before frontend code is written, the technology must be fixed (M2).

**Done when …**
- [ ] Everyone in the team had the chance to comment in the PR
- [ ] Status is "accepted" and entered in `docs/decisions/README.md`
- [ ] Docs updated

**Hints / starting points**
Done: the web framework is Flask, agreed with the backend team.

### Issue 2: Mock data and data source for the frontend

**What should be done?**
Create `src/frontend/data/mock_data.json` with made-up clients and write
`src/frontend/data/datasource.py` with the class `MockDataSource` (methods
`get_clients()` and `get_history(client_id)`).

**Why?**
The frontend should be able to work before backend and database exist (M5).

**Done when …**
- [ ] The mock data contains all cases from the table in
      [Frontend plan](Frontend-Plan.md#cases-that-must-appear-in-the-mock-data)
- [ ] The path to the JSON file is a parameter (tests use `tmp_path`)
- [ ] An unknown `client_id` raises `KeyError`
- [ ] Tests in `tests/frontend/data/test_datasource.py`: normal case, client without
      measurements, unknown ID
- [ ] Docstrings present
- [ ] Docs updated

**Hints / starting points**
- Read JSON with the standard module `json`, paths with `pathlib`.
- Do not open a file on import ([Coding guidelines](Coding-Guidelines.md)),
  only in the method.
- Data format: [Frontend plan](Frontend-Plan.md#data-format).

### Issue 2b: Status logic for the frontend

**What should be done?**
`src/frontend/logic/status.py` with functions that calculate the status for a
measurement and for a client and detect whether a client is offline.

**Why?**
Overview and highlighting need the status. It should be calculated by the
same rule as in the agent.

**Done when …**
- [ ] Uses `check_value()` from `alarm.py` instead of writing the rule again
- [ ] Missing values (`None`) are skipped, not treated as errors
- [ ] Client status = worst level of the last measurement
- [ ] The offline check gets `now` as a parameter
- [ ] Tests in `tests/frontend/logic/test_status.py`: value exactly on the limit,
      above it, `None`, no measurements, offline/online
- [ ] Docs updated

**Hints / starting points**
Model for tests: `tests/client/alerting/test_alarm.py`. Limits as a constant at the top of
the file, see [Frontend plan](Frontend-Plan.md#status-and-limits).

### Issue 3: Overview page of all clients

**What should be done?**
Set up the web framework (`src/frontend/app.py`) and build a page that shows
all clients as a table: hostname, operating system, last report, status.

**Why?**
First requirement from M5.

**Done when …**
- [ ] The page starts locally on Windows and Linux, the start command is in the docs
- [ ] Data only comes through the data source
- [ ] New dependencies in `requirements.txt` are justified in the PR
- [ ] A test in `tests/frontend/web/test_routes.py` calls the page with the test
      client of the framework and checks that all hostnames appear
- [ ] Docs updated

**Hints / starting points**
Requires issues 1, 2 and 2b. The template is in `templates/overview.html`.

### Issue 4: Highlight exceeded limits

**What should be done?**
Show the status in colour in the overview and mark clients without a current
report as "offline".

**Why?**
Third requirement from M5: problems should stand out at a glance.

**Done when …**
- [ ] `ok`, `soft`, `hard` and "offline" can be told apart
- [ ] Not only by colour, but also by text or symbol (for people with colour
      vision deficiency)
- [ ] A test checks that the hard limit client is marked as `hard`
- [ ] Docs updated

**Hints / starting points**
Simple CSS with one class per level, e.g. `class="level-hard"`. Status and
connection are already text in the table (`build_overview` in `display.py`);
only the presentation is added here.

### Issue 5: Detail view of a client

**What should be done?**
A page per client that shows all measurements as a table. Values above the
limit are highlighted. A chart is a separate, later step.

**Why?**
Second requirement from M5.

**Done when …**
- [ ] Link from the overview to the detail page
- [ ] An unknown client ID gives an understandable error page (HTTP 404)
- [ ] Missing values are shown as "not available"
- [ ] Tests for a known ID, an unknown ID, a client without measurements
- [ ] Docs updated

**Hints / starting points**
`get_history()` from issue 2 returns the data.

### Issue 6: Document the frontend

**What should be done?**
Add the frontend to Inventory, Architecture and Getting started: what exists,
how to start it, how to change the mock data.

**Why?**
Definition of done: the docs match the code.

**Done when …**
- [ ] `docs/Inventory.md` lists the new modules
- [ ] `docs/Getting-Started.md` explains how to start the frontend
- [ ] This plan is updated (finished steps ticked)

## Switching to real data (after M3)

Done in step 7:

1. `ApiDataSource` with the same methods asks the backend with the read key.
   `CachingDataSource` keeps its answers for `MOWATO_CACHE_SECONDS`.
2. Tests with a fake for the HTTP requests (no real network in tests, see
   [Tests](Tests.md#checklist-for-new-tests)).
3. Set `MOWATO_DATA_SOURCE=api`, see [Configuration](#configuration). The
   pages stayed unchanged.

The mock data source stays: it is still useful for tests and for development
without a running backend.
