# 0005: Measurements are stored in PostgreSQL

- **Status:** accepted
- **Date:** 2026-12-15
- **Involved:** Konrad

## Context

In milestone M3 the backend is to store the measurements of the clients (see
[Roadmap](../Roadmap.md#m3-backend-and-database)). The frontend should then
be able to query them, even after a restart of the backend. Later, backend,
database and frontend run in K3s
([Infrastructure](../Infrastructure-and-Lock-in.md)). Before the backend
accepts data, it must be clear where it ends up.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| Only in memory (Python list) | Simplest, no dependency | Everything is gone after every restart; useless for production |
| SQLite | Comes with Python (`sqlite3`), one file, no server; real SQL | Bad for several backend instances and for K3s (a file in the pod); a later move is needed |
| PostgreSQL | Widespread, free database; runs well in K3s; several backend instances possible; many tutorials | Needs a running server; new dependency `psycopg`; tests against the real database need Docker or a service in the CI |

## Decision

We take **PostgreSQL**, because we will run the backend in K3s later and
want to work with the same database as in production from the start. That
saves a later move away from SQLite.

## Consequences

- New dependency `psycopg[binary]` (driver for PostgreSQL, version 3) in
  [`requirements.txt`](../../requirements.txt). The extra `[binary]` brings
  the necessary C library along, so that it runs on Windows and Linux without
  an additional installation ([0001](0001-operating-systems.md)).
- Access is in `src/backend/database.py`. The connection data comes from the
  environment variable `MOWATO_DATABASE_URL` and is never in the code.
- The backend creates the tables itself at startup (`CREATE TABLE IF NOT
  EXISTS`). There is no tool for later changes to the schema (migrations)
  yet.
- Database tests only run with `MOWATO_TEST_DATABASE_URL` set. The Linux CI
  starts a PostgreSQL service for them; locally it works with Docker (see
  [Tests](../Tests.md#database-tests)). On Windows they are skipped.
- Still open: retention period of the measurements and operation in K3s
  (storage space, backup).
