# 0006: API and data format follow the mock data of the frontend

- **Status:** accepted
- **Date:** 2026-12-15
- **Involved:** Konrad

## Context

Client, backend and frontend must speak the same language. The frontend
already works with made-up data in `src/frontend/mock_data.json` and queries
it through `get_clients()` and `get_history()`
([Frontend plan](../Frontend-Plan.md)). At that time the client wrote a nested
JSON of its own (`src/client/mowato.py`). For the backend (M3) it must be
clear which format the API accepts and delivers.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Format of the frontend mock data, flat | The frontend only needs an `ApiDataSource` with the same methods; easy to check; easy to read | The client has to rebuild its JSON in M4 |
| B: JSON of the client from `mowato.py` | Nothing changes for the client | The backend has to convert nested data; the frontend format does not fit |

## Decision

We take **option A**, because the frontend format is already proven and the
later `ApiDataSource` then only has to pass JSON on. The exact endpoints and
fields are in the [API description](../API.md).

## Consequences

- The backend offers `POST /measurements`, `GET /clients`,
  `GET /clients/<id>/measurements` and `GET /status`. (The paths were German
  at first and became English with [decision 0011](0011-project-language-english.md).)
- The client has to rebuild its JSON into this format in M4 and send a
  `client_id` along.
- Timestamps are without a time zone for now, because the frontend
  calculates that way. Still open: time zone, schema version and a unique
  client ID (see
  [Client open questions](../Client-Open-Questions.md#6-data-format-for-the-backend-important-for-m4))
  as well as the authentication of the clients. Until then, anyone who
  reaches the backend can send measurements. So it must not be openly on the
  internet.
