# 0004: The backend is built with Flask

- **Status:** accepted
- **Date:** 2026-12-10
- **Involved:** Konrad

## Context

In milestone M3 a backend is to receive measurements from the clients,
check them and store them (see [Roadmap](../Roadmap.md#m3-backend-and-database)).
For that we need a web framework, i.e. a library that accepts HTTP requests
and passes them on to our Python functions. Before the first backend code is
written in `src/backend/`, we have to decide which one.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| Flask | Small and easy to learn; few concepts; many tutorials for beginners | We have to check input ourselves; we have to write the API description ourselves |
| FastAPI | Checks input automatically through Python types (Pydantic); creates the API description under `/docs` itself | More concepts at once (type hints, Pydantic, asynchronous functions) |

## Decision

We take **Flask**, because it is easy to learn and the team understands the
code quickly.

## Consequences

- `flask` goes into [`requirements.txt`](../../requirements.txt).
- The backend code is written in `src/backend/`, the tests in
  `tests/backend/`. For tests we use the built-in test client of Flask
  (`app.test_client()`), so that no real server has to run.
- We check input (e.g. missing or wrong values) ourselves and reject invalid
  data with a matching error message. That needs tests of its own.
- We write the API description for M3 by hand in `docs/`.
- API and data format, authentication of the clients and the database stay
  open. They need decisions of their own.
