# 0008: Measurements are kept for 30 days and deleted at night

- **Status:** accepted
- **Date:** 2026-12-15
- **Involved:** Konrad

## Context

Every client sends a measurement about every minute. With 20 clients that is
around 28 000 rows a day. Without deleting, the database grows without
limit. It must be clear how long measurements stay and who deletes the old
ones.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: 30 days, a command of its own, at night through a K3s CronJob | Deleting and accepting are separate; requests of the clients do not get slower; can also be called by hand | One more manifest in K3s |
| B: 30 days, delete along with saving every measurement | No job of its own | Every request gets slower; two tasks in one function |
| C: 90 days, like A | Longer history | Three times as much data |

## Decision

We take **option A**, because 30 days are enough for troubleshooting and
deleting thus stays a task of its own that is easy to test.

## Consequences

- `python -m src.backend.cleanup` deletes measurements older than
  `MOWATO_RETENTION_DAYS` days (default 30, at least 1).
- In K3s the CronJob `deploy/k3s/40-cleanup.yaml` starts it every day at
  03:00.
- Clients without measurements stay in the table `clients`. The frontend
  then shows them without a last measurement.
- The command compares the time with the clock of the container (in K3s
  usually UTC), the measurements have the local time of the client. With 30
  days, one or two hours of difference do not matter. This is solved with the
  still open question about time zones in the data format.
