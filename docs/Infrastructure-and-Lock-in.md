# Infrastructure and lock-in effects

**Lock-in** means: you depend so strongly on a provider or a technology that
a switch becomes expensive or laborious. This document records where that is
the case for MoWaTo and what we do about it.

## Infrastructure in use

- Git: version control
- GitHub: repository, issues and pull requests
- GitHub Actions: CI pipeline on Linux (`ci.yml`) and Windows
  (`ci-windows.yaml`), backend image (`backend-image.yml`)
- GitHub Container Registry: container image of the backend
  ([decision 0010](decisions/0010-image-registry-ghcr.md))
- Python and psutil: collecting measurements
- PyLibreHardwareMonitor: temperature sensors, only on Windows
- Flask: web frontend and backend ([decision 0002](decisions/0002-frontend-technology.md),
  [0004](decisions/0004-backend-technology.md))
- PostgreSQL: database ([decision 0005](decisions/0005-database-postgresql.md))
- pytest: automated tests
- Ruff: automated code checks in the CI
- Windows and Linux: operating systems of the clients
  ([decision 0001](decisions/0001-operating-systems.md))
- Windows Task Scheduler and systemd timer: start the measurement regularly
  ([decision 0003](decisions/0003-scheduled-measurement.md))
- SMTP: sending alarm emails
- Log files and JSON files: storing measurements and alarms on the client
- K3s: backend, database and frontend

## Analysis of the lock-in effects

| Technology | Risk | Reason |
|---|---|---|
| Git | Low | Repository and history can be taken to any provider. |
| GitHub | Medium | Issues, pull requests and settings are tied to the provider. |
| GitHub Actions | High | The pipeline syntax only exists at GitHub. |
| GitHub Container Registry | Low | Any other registry works; only the workflow and `image:` in `deploy/k3s/` change. |
| Python, psutil, pytest, Ruff | Low | Run on any computer, independent of the Git provider. |
| PyLibreHardwareMonitor | Medium | Only exists for Windows; on Linux psutil reads the temperature. |
| Flask | Low | Widespread open-source framework; data source and status logic are separate from it. |
| PostgreSQL | Low | Open source, runs anywhere; access is wrapped in `src/backend/db/database.py`. |
| Task Scheduler / systemd timer | Medium | Different per operating system; wrapped in `src/client/system/autostart.py`. |
| Log files, JSON | Low | Readable text formats without vendor ties. |
| SMTP | Low | Standardised protocol, any mail server works. |
| K3s | Low | Uses the Kubernetes standards, runs on own hardware. |

## Cloud dependency

GitHub provides repository, CI and the image registry. The monitoring itself
runs on the clients and in our own K3s. There is no further cloud dependency
so far.

## Measures to reduce lock-in

- Write platform-independent Python code and build file paths with
  `pathlib`.
- Put operating-system-specific code into modules of its own, as
  `src/client/system/autostart.py` and `src/client/collect/temperature.py` already do. Then
  a switch only touches these places.
- Keep tests and code checks runnable locally (`python -m pytest`,
  `python -m ruff check .`). The CI only calls the same commands.
- Use open data formats such as TXT, CSV or JSON.
- Document pipeline configuration and dependencies
  (`.github/workflows/`, `requirements.txt`).

## Conclusion

The biggest provider dependency is GitHub Actions. A switch to GitLab or
another CI platform is possible, but requires rewriting the pipeline. Because
it only calls `pip install` and `pytest`, that is manageable.

The monitoring itself is largely provider-independent. The tests run in the
CI on Linux and Windows.

## Sources

- [GitHub Actions: workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
- [GitLab CI: YAML syntax](https://docs.gitlab.com/ci/yaml/)
- [Git book: version control](https://git-scm.com/book/en/v2/Getting-Started-About-Version-Control)
