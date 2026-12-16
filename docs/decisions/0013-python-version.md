# 0013: Python 3.14 is the minimum, CI tests 3.14 and 3.15

- **Status:** accepted
- **Date:** 2026-12-16
- **Involved:** Konrad

## Context

Nothing fixed the Python version. On the development computers MoWaTo ran
with Python 3.14, while the CI (`.github/workflows/ci.yml`, `ci-windows.yaml`),
the client build (`client-build.yml`) and both Docker images
(`src/backend/Dockerfile`, `src/frontend/Dockerfile`) used Python 3.15. Code
that only works in one version could pass on one computer and fail in the
other. The Ruff settings (`target-version`) need a version as well.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Only 3.15 everywhere | One version, same as the Docker images | Team computers and Windows clients must upgrade first |
| B: At least 3.14, CI tests 3.14 and 3.15, Docker images use 3.15 | Team computers can stay on 3.14; the CI shows early when code only works in one version; the images get the newest version | Two versions to test; the CI takes a little longer on Linux |
| C: Only 3.14 | Matches the team computers | The images and the client build would have to move back from 3.15 |

## Decision

We take **B**, because it lets everyone keep their computer and still
catches version differences in the CI.

- The **minimum** is Python 3.14. `target-version = "py314"` in
  `pyproject.toml` follows it.
- The CI on Linux (`ci.yml`) tests **3.14 and 3.15**. The CI on Windows
  (`ci-windows.yaml`) tests **3.14 only**, because Windows runs are slower.
- The Docker images use **`python:3.15-slim`**, the newest version.

## Consequences

- Code must run on Python 3.14. Newer syntax of 3.15 may only be used if
  the 3.14 job of the CI stays green.
- The client build (`client-build.yml`) still uses 3.15, so the built file
  is made with 3.15. Moving it to 3.14 is a separate change and not part of
  this decision.
- If a version is dropped or added, change this decision and the list in
  [decisions/README.md](README.md).
- The README and [Getting-Started](../Getting-Started.md) say
  "Python 3.14 or newer".
