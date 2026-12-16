# MoWaTo – monitoring project of group 6

[![CI](https://github.com/Gruppe-666/MoWaTo-Gruppe-6/actions/workflows/ci.yml/badge.svg)](https://github.com/Gruppe-666/MoWaTo-Gruppe-6/actions/workflows/ci.yml)

MoWaTo is a training project of group 6. In the long run it is to become a
client-server solution: a background program on several computers (Windows
and Linux) records measurements such as disk, CPU, RAM, processes, logged-in
users, uptime and temperature. It sends them to a central service that
stores them and shows them in a web interface.

> **Status:** Prototype. The agent measures and sends to the backend, the
> backend stores in PostgreSQL, the frontend shows the measurements. The
> deployment in K3s is being built.

## Quick start

Needs Python 3.14 or newer (see [decision 0013](docs/decisions/0013-python-version.md)).

```bash
git clone https://github.com/Gruppe-666/MoWaTo-Gruppe-6.git
cd MoWaTo-Gruppe-6
python -m venv .venv
# Windows:      .venv\Scripts\activate
# Linux/macOS:  source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
ruff check .
```

Try the agent (from the main folder):

```bash
python mowato.py measure          # show all measurements readably
python mowato.py measure --json   # as they go to the backend
python mowato.py --help           # all commands
```

Detailed guide: [docs/Getting-Started.md](docs/Getting-Started.md)

## Documentation

| Document | What for? |
|---|---|
| [Getting started](docs/Getting-Started.md) | Set up your computer, start the project, first steps in the team |
| [Goals](docs/Goals.md) | What is to be built in the end? |
| [Architecture](docs/Architecture.md) | Building blocks and folder structure |
| [Roadmap](docs/Roadmap.md) | Milestones from the prototype to the cluster |
| [Inventory](docs/Inventory.md) | What does which script do today? What is still open? |
| [Coding guidelines](docs/Coding-Guidelines.md) | How we write and name code |
| [Tests](docs/Tests.md) | How we write and run tests |
| [Decisions](docs/decisions/README.md) | Recorded architecture and technology decisions |
| [Glossary](docs/Glossary.md) | Terms used in the project |
| [AI usage](docs/AI-Usage.md) | How we use AI assistants sensibly |
| [Contributing](CONTRIBUTING.md) | Branches, commits, pull requests, definition of done |
| [Licences and costs](docs/Licenses.md) | Project licence, dependencies and running costs |

All documents at a glance: [docs/README.md](docs/README.md)

## Project structure (short version)

```text
.
├── .github/            CI pipeline and templates for issues and pull requests
├── deploy/k3s/         Deployment in the K3s cluster
├── docs/               Project documentation
├── experiments/        Scripts for trying things out, not part of the product
├── src/
│   ├── common/         Shared by all three: levels, thresholds, field names
│   ├── client/         Monitoring agent (collect, alerting, transport, system)
│   ├── backend/        Backend: api/ (Flask), domain/ (rules), db/ (PostgreSQL)
│   └── frontend/       Web interface: web/ (Flask), logic/, data/
├── tests/              Automated tests (pytest), same folders as src/
├── mowato.py           Start file of the agent
├── start_local.py      Starts everything locally for trying out
├── pyproject.toml      Settings for pytest and ruff
├── requirements.txt    Python dependencies (programs)
├── requirements-dev.txt  Plus tools for tests and lint
└── Vagrantfile         VM in which K3s runs for the deployment
```

The structure of client, backend and frontend and the rule between them are
described in [docs/Architecture.md](docs/Architecture.md).

## Adding a new metric

The alarm system in `alarm.py` does not know *what* is measured. It only gets
a value, two limits and a text. That is why every new metric can use it
without a change.

Example: swap usage in percent is to raise an alarm.

1. **Measure:** Is the value already in
   `src/client/collect/measurement.py`? Swap is (`measure_ram()`). Otherwise write a function `measure_...()` there and
   call it in `measure_all()`.
2. **To the backend:** All measurements go along under `details` anyway. If
   the value is to become a field of its own, add it in
   `src/client/transport/message.py` and agree it with the backend
   ([API.md](docs/API.md)).
3. **Check:** Add the threshold to `DEFAULT_THRESHOLDS` in
   `src/common/thresholds.py` (then the frontend uses it too) and a text to
   `DESCRIPTIONS` in `src/client/alerting/checks.py`. Nothing more is
   needed: `check_thresholds()` goes through all thresholds automatically.
4. **Test:** Write tests in `tests/client/collect/test_measurement.py` or
   `tests/client/alerting/test_checks.py`. There `monkeypatch` replaces the
   `psutil` function with a fixed value, so that the test runs the same on
   every computer.
5. **Document:** Update [docs/Goals.md](docs/Goals.md#measurements) and
   [docs/Inventory.md](docs/Inventory.md).

**Solved well:** measuring, checking and sending are separate modules. A new
measurement needs no logging, email or delivery logic of its own.

## Licence

MIT licence, see [LICENSE](LICENSE).
