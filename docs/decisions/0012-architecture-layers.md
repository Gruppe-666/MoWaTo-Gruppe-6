# 0012: Three programs, one shared package, folders by layer

- **Status:** accepted
- **Date:** 2026-12-16
- **Involved:** Konrad

## Context

Client, backend and frontend grew in flat folders. The frontend took the
alarm levels from the client (`check_value()` in the client's `alarm.py`),
the limits were written down twice, and the field names of a measurement
were known to client and backend separately. All tests lay next to each
other in `tests/`. With more code it got hard to see what belongs where and
what may use what.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Keep flat folders | Nothing to move | Cross imports between the programs grow, limits and field names drift apart |
| B: Folders by layer per program, a shared package `src/common/`, tests mirror `src/` | Clear place for every file, one source for levels, limits and fields, rule can be tested | Many files move once, longer import paths |
| C: Separate repositories or installable packages per program | Strongest separation | Too much overhead for a training project, harder to run locally |

## Decision

We take **B**, because it gives every file a clear place without new tools.

- `src/client/`, `src/backend/` and `src/frontend/` never import each
  other. What two of them need goes into `src/common/`, and `src/common/`
  imports nothing from the three.
- The client is split by task (`collect/`, `alerting/`, `transport/`,
  `system/`), the backend into `api/` (HTTP), `domain/` (rules) and `db/`
  (database), the frontend into `web/` (Flask), `logic/` (calculations) and
  `data/` (data sources).
- `tests/` has the same folders as `src/`. Every test folder has an
  `__init__.py`.

## Consequences

- `tests/test_architecture.py` fails when a program imports another one or
  `src/common/` imports one of them.
- `tests/test_contract.py` checks that agent and backend use the same fields
  from `src/common/contract.py`.
- The backend image also copies `src/__init__.py` and `src/common/`; the
  cleanup job runs `python -m src.backend.db.cleanup`.
- Open branches that still use the old paths have to adapt their imports
  when they are merged.
- Details and folder tree: [Architecture](../Architecture.md#the-rule-three-programs-one-shared-package).
