# Backend API

The backend (`src/backend/app.py`) receives measurements from the clients and
passes them on to the frontend. All data is JSON. Basis:
[decision 0006](decisions/0006-api-data-format.md), field names in English
since [decision 0011](decisions/0011-project-language-english.md).

## Authentication

Every request except `/status` needs the header
`Authorization: Bearer <key>` ([decision 0007](decisions/0007-client-authentication.md)):

- `POST /measurements` with the client key (`MOWATO_CLIENT_KEY`),
- `GET /clients...` with the read key of the frontend (`MOWATO_READ_KEY`).

A missing or wrong key gives **401**.

## Configuration

The backend reads its settings from environment variables. Passwords and keys
never go into the code or a commit.

| Variable | Required | Meaning |
|---|---|---|
| `MOWATO_DATABASE_URL` | yes | Connection to PostgreSQL, e.g. `postgresql://mowato:PASSWORD@localhost:5432/mowato` |
| `MOWATO_CLIENT_KEY` | yes | Key of the clients for `POST /measurements`, at least 16 characters |
| `MOWATO_READ_KEY` | yes | Key of the frontend for `GET /clients...`, at least 16 characters |
| `MOWATO_HOST` | no | Address the server listens on, default `127.0.0.1` (in the container `0.0.0.0`) |
| `MOWATO_PORT` | no | Port, default `5001` (the frontend uses 5000) |
| `MOWATO_RETENTION_DAYS` | no | Only for `python -m src.backend.db.cleanup`: how many days measurements are kept, default 30 |
| `MOWATO_TEST_DATABASE_URL` | no | Only for the tests, see [Tests](Tests.md#database-tests) |

## Starting

```bash
# Linux
export MOWATO_DATABASE_URL=postgresql://mowato:PASSWORD@localhost:5432/mowato
export MOWATO_CLIENT_KEY=client-key-0123456789
export MOWATO_READ_KEY=read-key-0123456789
python -m src.backend.app
```

```powershell
# Windows (PowerShell)
$env:MOWATO_DATABASE_URL = "postgresql://mowato:PASSWORD@localhost:5432/mowato"
$env:MOWATO_CLIENT_KEY = "client-key-0123456789"
$env:MOWATO_READ_KEY = "read-key-0123456789"
python -m src.backend.app
```

`PASSWORD` and the keys are placeholders. The backend creates the tables
itself at startup and runs on port **5001**. A database to try things out is
started with Docker as in [Tests](Tests.md#database-tests).

The backend runs with [waitress](https://docs.pylonsproject.org/projects/waitress/),
a production server that works on Windows and Linux. `app.run()`, the
development server of Flask, is not meant for operation.

## Overview

| Method | Address | What for | Answers |
|---|---|---|---|
| GET | `/status` | Are server and database running? | 200, 503 |
| POST | `/measurements` | A client sends a measurement | 201, 400, 401 |
| GET | `/clients` | All clients with their last measurement | 200, 401 |
| GET | `/clients/<id>/measurements` | History of a client | 200, 401, 404 |

## A measurement

This is what a measurement looks like that a client sends to
`POST /measurements`:

```json
{
  "client_id": "pc-lab-01",
  "hostname": "pc-lab-01",
  "operating_system": "Windows",
  "timestamp": "2026-12-10T09:00:00",
  "disk_percent": 72.5,
  "process_count": 180,
  "cpu_percent": 35.0,
  "ram_percent": 61.2,
  "temperature_celsius": null
}
```

| Field | Type | Rule |
|---|---|---|
| `client_id` | text | Required, not empty. Recognises the client again. |
| `hostname` | text | Required, not empty. If it changes, it is updated for the client. |
| `operating_system` | text | Required, not empty, e.g. `Windows` or `Linux`. |
| `timestamp` | text | Required. ISO format **without** a time zone, e.g. `2026-12-10T09:00:00`. |
| `disk_percent` | number | Required, 0 to 100. |
| `cpu_percent` | number | Required, 0 to 100. |
| `ram_percent` | number | Required, 0 to 100. |
| `process_count` | integer | Required, from 0. |
| `temperature_celsius` | number or `null` | Required, but may be `null` (e.g. Windows without admin rights). |

Further fields are allowed, but not stored. The agent
(`src/client/transport/message.py`) sends all other measurements (per drive, network,
processes, users, battery …) along under `details`.

## Answers

**201 Created**, measurement saved:

```json
{"message": "Measurement saved"}
```

**400 Bad Request**, measurement invalid. The backend lists all errors at
once, nothing is saved:

```json
{"errors": ["cpu_percent must be a number from 0 to 100.", "timestamp is missing."]}
```

All other errors have the same format `{"errors": [...]}`, also for unknown
addresses and wrong methods:

| Code | When |
|---|---|
| 401 | Key missing or wrong (see [Authentication](#authentication)) |
| 404 | Unknown address or unknown client ID |
| 405 | Wrong method, e.g. `GET /measurements` |
| 503 | Database unreachable: `{"errors": ["Database currently unavailable."]}`. The reason is only written to the log. |
| 500 | Unexpected error: `{"errors": ["Internal error in the backend."]}`, the full traceback is in the log |

**`GET /clients`** returns a list. `last_measurement` is `null` if there is no
measurement for a client yet:

```json
[
  {
    "id": "pc-lab-01",
    "hostname": "pc-lab-01",
    "operating_system": "Windows",
    "last_measurement": {
      "timestamp": "2026-12-10T09:00:00",
      "disk_percent": 72.5,
      "process_count": 180,
      "cpu_percent": 35.0,
      "ram_percent": 61.2,
      "temperature_celsius": null
    }
  }
]
```

**`GET /clients/<id>/measurements`** returns all measurements of this client,
the oldest first, in the same format as `last_measurement`. For an unknown ID
it answers **404** with `{"errors": ["Unknown client ID: <id>"]}`.

This is exactly what `MockDataSource.get_clients()` and `get_history()` in
the frontend return.

**`GET /status`** needs no key. It answers `200 {"status": "OK", "message": "Server running"}`
or, without a database, `503 {"status": "ERROR", "message": "Database unavailable"}`.
K3s uses it as readiness probe.

## Trying it with curl

```bash
curl http://127.0.0.1:5001/status

curl -X POST http://127.0.0.1:5001/measurements \
  -H "Authorization: Bearer client-key-0123456789" \
  -H "Content-Type: application/json" \
  -d '{"client_id": "pc-test", "hostname": "pc-test", "operating_system": "Linux", "timestamp": "2026-12-15T19:00:00", "disk_percent": 50, "process_count": 120, "cpu_percent": 12.5, "ram_percent": 40, "temperature_celsius": null}'

curl -H "Authorization: Bearer read-key-0123456789" http://127.0.0.1:5001/clients
curl -H "Authorization: Bearer read-key-0123456789" http://127.0.0.1:5001/clients/pc-test/measurements
```

## Database

Two tables in PostgreSQL ([decision 0005](decisions/0005-database-postgresql.md)),
created in `src/backend/db/database.py`:

```mermaid
erDiagram
    clients ||--o{ measurements : has
    clients {
        TEXT id PK
        TEXT hostname
        TEXT operating_system
    }
    measurements {
        SERIAL id PK
        TEXT client_id FK
        TIMESTAMP timestamp
        DOUBLE disk_percent
        INTEGER process_count
        DOUBLE cpu_percent
        DOUBLE ram_percent
        DOUBLE temperature_celsius "may be empty"
    }
```

A database that was created before [decision 0011](decisions/0011-project-language-english.md)
still has German tables (`messungen`). There is no migration: create the
database again.
