# 0011: The project language is English

- **Status:** accepted
- **Date:** 2026-12-15
- **Involved:** Konrad

## Context

Until now, identifiers, comments, docs and commit messages were German
(without umlauts in identifiers). Python, its libraries, error messages and
almost all documentation and examples on the web are English. Code that
mixes `def pruefe_wert` with `psutil.virtual_memory()` reads in two
languages at once. Before the project grows further (K3s, more clients), it
should be clear which language the project uses.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Stay German | Nothing to change; easier for team members who read English less well | Mixed language in every file; foreign names in error messages and libraries; harder to share or show the code |
| B: English for code, German for docs | Code reads in one language | Two languages in the project; comments and docs drift apart |
| C: English for everything (code, API, docs, commits, PRs) | One language everywhere; matches Python, libraries and tutorials; good practice for working in teams later | A one-time big change; an existing database with German tables no longer works |

## Decision

We take **option C, English for everything**, because one language everywhere
is easier to read than a mix, and it matches the tools the team uses every
day.

## Consequences

- Identifiers, comments, docs, commit messages, pull requests and issues are
  English. Old commit messages stay German.
- File and folder names are English too: e.g. `docs/decisions/` instead of
  `docs/entscheidungen/`, `src/client/measurement.py` instead of
  `messung.py`.
- The API is English: `POST /measurements`, `GET /clients/<id>/measurements`,
  fields such as `hostname`, `disk_percent`, `temperature_celsius`, errors as
  `{"errors": [...]}`. Details: [API](../API.md).
- Environment variables are English: `MOWATO_DATABASE_URL`,
  `MOWATO_CLIENT_KEY`, `MOWATO_READ_KEY`, `MOWATO_RETENTION_DAYS`,
  `MOWATO_DATA_SOURCE`, `MOWATO_CACHE_SECONDS`, `MOWATO_BEHIND_PROXY`,
  `MOWATO_TEST_DATABASE_URL`. The K3s secret is called `mowato-secrets`.
- The commands of the agent are English: `measure`, `run`, `config`,
  `autostart setup|remove`, with `--data-dir`, `--interval`, `--runs`. The
  keys in `config.json` are English too (`client_key`, `thresholds`,
  `soft_limit`, …). An old `config.json` must be recreated.
- There is no migration for the database: tables and the K3s secret have to
  be created again (`measurements` instead of `messungen`). For development
  that is fine; there is no production data yet.
- The web pages of the frontend are English too.
