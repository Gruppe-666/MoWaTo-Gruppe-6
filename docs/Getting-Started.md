# Getting started for team members

This guide takes you from an empty computer to your first pull request.

## 1. What you need to install

| Program | What for | Check with |
|---|---|---|
| [Git](https://git-scm.com/) | Version control | `git --version` |
| [Python](https://www.python.org/) 3.14 or newer (decision [0013](decisions/0013-python-version.md)) | Programming language of the project | `python --version` |
| Editor, e.g. [VS Code](https://code.visualstudio.com/) with the Python extension | Writing code | – |
| GitHub account with access to `Gruppe-666` | Issues, pull requests | – |

> On Windows, tick "Add python.exe to PATH" when installing Python.

## 2. Get and set up the project

```bash
git clone https://github.com/Gruppe-666/MoWaTo-Gruppe-6.git
cd MoWaTo-Gruppe-6
```

A **virtual environment** (venv) is a Python folder of its own just for this
project. That keeps the packages separate from other projects.

```bash
python -m venv .venv
```

Activate it (you have to repeat this in every new terminal):

| System | Command |
|---|---|
| Windows (PowerShell) | `.venv\Scripts\Activate.ps1` |
| Windows (cmd) | `.venv\Scripts\activate.bat` |
| Linux / macOS | `source .venv/bin/activate` |

Then `(.venv)` appears at the start of the terminal line. Now install the
dependencies. `requirements-dev.txt` contains the programs' packages and the
tools for tests and lint (pytest, ruff):

```bash
pip install -r requirements-dev.txt
```

## 3. Check that everything runs

```bash
pytest
ruff check .
```

`pytest` runs the tests, `ruff check .` checks the code style. At the end
of `pytest` there should be a summary with only passed tests, and `ruff check .`
should print `All checks passed!`. If not, see
[Common problems](#common-problems).

Try the agent:

```bash
python mowato.py --help
python mowato.py measure
```

What the single scripts do is described in the [Inventory](Inventory.md).

Start the web frontend (with made-up mock data unless configured otherwise):

```bash
python -m src.frontend.app
```

Then open <http://127.0.0.1:5000> in the browser. Stop it with `Ctrl+C`.
Important: start from the main folder, otherwise Python does not find `src`.

### Start everything locally

To see the whole system with real data from your own computer, one script
starts all four parts at once:

```bash
python start_local.py
```

| Part | Address | What it does |
|---|---|---|
| PostgreSQL | `127.0.0.1:55433` | Database in the Docker container `mowato-local-db` |
| Backend | <http://127.0.0.1:5001> | Receives and stores the measurements |
| Frontend | <http://127.0.0.1:5000> | Shows them, asks the backend |
| Agent | – | Measures this computer every 10 seconds and sends to the backend |

All output appears in one terminal, each line starts with `[backend]`,
`[frontend]` or `[agent]`. `Ctrl+C` stops everything, including the
container. The keys between agent, backend and frontend are created anew on
every start, you do not need to set any environment variables.

You need [Docker](https://docs.docker.com/get-started/) for the database.
Without Docker, `python start_local.py --mock-only` starts only the frontend
with mock data. `--interval 5` makes the agent measure every 5 seconds.

The measurements stay in the Docker volume `mowato-local-data` until you
delete it with `docker volume rm mowato-local-data`. The agent of this script
uses its own data folder `.local/agent/`, so your normal agent settings stay
untouched.

## 4. Set up AI tools (optional)

If you use GitHub Copilot: setting up the shared MCP servers and rules is
described in [AI usage](AI-Usage.md#ai-environment).

## 5. Your first task

1. Read [CONTRIBUTING.md](../CONTRIBUTING.md).
2. Pick an issue on GitHub (good to start with: label `good first issue`, if
   there is one) or create one.
3. Create a branch, change something small, write a test.
4. Open a pull request and ask someone for a review.

Good first tasks that come from the
[Inventory](Inventory.md#known-construction-sites):

- Write a missing test for an existing function.
- Add a docstring to a function without one.
- Add a term to the [Glossary](Glossary.md).

## Common problems

| Problem | Cause and solution |
|---|---|
| `python` is not found | On Linux/macOS it is often called `python3`. On Windows reinstall Python with "Add to PATH". |
| `ModuleNotFoundError: No module named 'psutil'` or `'flask'` | The venv is not activated or `pip install -r requirements-dev.txt` is missing. |
| `ModuleNotFoundError: No module named 'src'` when starting the frontend | Not started from the main folder, or `python src/frontend/app.py` used instead of `python -m src.frontend.app`. |
| `start_local.py`: "Docker is not installed or not running" | Start Docker Desktop (Windows) or the Docker service (Linux), or use `--mock-only`. |
| `start_local.py`: frontend or backend stops right away | Port 5000 or 5001 is already in use, e.g. by a frontend started by hand. Stop it first. |
| PowerShell: "running scripts is disabled" | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once. |
| `git push` is rejected | First run `git pull`, resolve conflicts, then push again. Ask if unsure. |
