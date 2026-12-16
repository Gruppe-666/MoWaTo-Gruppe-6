# Tests

Tests are small programs that check whether our code does what it should.
They run automatically on GitHub at every push (CI). If a test is red, nothing
is merged.

## Running tests

```bash
pytest                                        # all tests
pytest -v                                     # with the name of every single test
pytest tests/client/alerting/test_alarm.py    # only one file
pytest tests/frontend                         # only one folder
pytest -k hard_limit                          # only tests with "hard_limit" in the name
```

`pytest` works from any folder. The settings are in `pyproject.toml`: they
put the project folder on the import path (`pythonpath`), so `import src...`
always works, and they look for tests in `tests/` (`testpaths`).

## Where tests live

`tests/` has the same folders as `src/`. The test of a module lies in the
folder that mirrors it:

```text
src/client/alerting/alarm.py      →  tests/client/alerting/test_alarm.py
src/backend/api/auth.py           →  tests/backend/api/test_auth.py
src/frontend/logic/overview.py    →  tests/frontend/logic/test_overview.py
```

```text
tests/
├── conftest.py              Sample measurements for client and contract tests (fixture)
├── common/                  Tests for src/common/
├── client/                  Tests for src/client/: collect/, alerting/, transport/, system/
├── backend/
│   ├── conftest.py              Fixture "measurement": a valid sample measurement
│   ├── test_app.py              Whole app: endpoints and JSON error answers
│   ├── test_config.py           Environment variables, minimum key length
│   ├── api/
│   │   └── test_auth.py         Bearer header, key comparison
│   ├── domain/
│   │   └── test_validation.py   Rules for every field of a measurement
│   └── db/
│       ├── test_cleanup.py      Cleanup command with a fake storage
│       └── test_database.py     Against real PostgreSQL (needs MOWATO_TEST_DATABASE_URL)
├── frontend/                Tests for src/frontend/: data/, logic/, web/ (helpers.py: shared helpers)
├── integration/             Agent sends to the real backend over HTTP
├── test_architecture.py     Client, backend and frontend never import each other
├── test_contract.py         All three use the field names from src/common/contract.py
└── test_start_local.py      Tests of start_local.py
```

Rule: `module_name.py` belongs to `test_module_name.py` in the mirrored
folder. Test functions start with `test_`, otherwise pytest does not find
them.

Every test folder has an (empty) `__init__.py`, the `tests/` folder too. It
makes each folder a Python package, so pytest gives every test file a unique
name such as `tests.backend.test_app` and `tests.frontend.test_app`. Two
files with the same name are therefore fine. Without `__init__.py` they give
the error `import file mismatch`. **New test folder = new empty `__init__.py`.**

## Unit tests and integration tests

| | Unit test | Integration test |
|---|---|---|
| Checks | a single function | several modules working together |
| Example | `check_value(85, 80, 95) == SOFT` | `agent.main(["run", ...])` really measures → the real backend accepts the measurement |
| Replaced by fakes | everything that is not the function itself | only the edges: the backend's database and the temperature sensor |
| File | `test_alarm.py`, `test_measurement.py` | `tests/integration/test_agent_backend.py` |

Unit tests quickly find *which* function is broken. Integration tests find
errors that only appear when parts are put together, e.g. a field that the
agent writes differently from what the backend expects.

In the integration test the real function `send_email` runs. Only the mail
server is replaced by the class `FakeSmtpServer`: it sends nothing, but
remembers every mail, so that the test can check recipient and subject. We do
not use a real local SMTP server here, because that would need a new
dependency and an open network port. By hand, this works with
`experiments/mailtest.py` (see [Inventory](Inventory.md)).

In the CI both kinds run as separate steps. That way GitHub shows at once
whether unit or integration tests are red:

```bash
pytest --ignore=tests/integration   # only unit tests
pytest tests/integration            # only integration tests
```

## Database tests

`tests/backend/db/test_database.py` checks `src/backend/db/database.py` against a
real PostgreSQL database. The tests only run if the environment variable
`MOWATO_TEST_DATABASE_URL` is set, otherwise pytest skips them (`s` in the
output). In the Linux CI, GitHub starts an empty database for them; on
Windows they are skipped.

**Careful:** the tests delete the tables before every test. Only give an
empty test database, never one with real data.

Locally this works with [Docker](https://docs.docker.com/get-started/):

```bash
# Start the test database (runs in the background)
docker run -d --rm --name mowato-test-db -e POSTGRES_USER=mowato -e POSTGRES_PASSWORD=only-for-tests -e POSTGRES_DB=mowato_test -p 127.0.0.1:55432:5432 postgres:17

# Linux
export MOWATO_TEST_DATABASE_URL=postgresql://mowato:only-for-tests@127.0.0.1:55432/mowato_test
# Windows (PowerShell)
$env:MOWATO_TEST_DATABASE_URL = "postgresql://mowato:only-for-tests@127.0.0.1:55432/mowato_test"

pytest tests/backend

# Stop the test database (--rm deletes it at the same time)
docker stop mowato-test-db
```

The password `only-for-tests` is on purpose: the database can only be reached
from this computer and is deleted when it stops. This does not hold for real
databases.

`tests/backend/conftest.py` provides the fixture `measurement`. Tests change
it with `measurement | {"cpu_percent": 200}`, which returns a new dict, so no
test affects another one.

All other backend tests need no database. There the app gets a `FakeStorage`
through `create_app(storage, config)`, which keeps everything in a list. This
is the same pattern as `mail_sender` in `alarm.py`.

## Code checks (lint)

Ruff checks the code for mistakes and style. Its rules are in `pyproject.toml`,
the same for the editor and the CI:

```bash
ruff check .    # show problems
ruff check --fix .  # fix the simple ones automatically; check the diff afterwards
```

Run `ruff check .` before every push. The CI runs the same command.

## Structure of a test

Every test follows the pattern **Arrange – Act – Assert**:

```python
def test_value_between_soft_and_hard_limit_is_soft():
    # Arrange: not needed here, the values are in the call itself
    # Act
    result = check_value(85, 80, 95)
    # Assert
    assert result == SOFT
```

The test name describes the expected behaviour as a sentence. When the test
fails, you know at once what is broken.

## What to test?

For every function at least:

- the **normal case** (typical value),
- the **edge cases** (value exactly on the limit, 0, empty list),
- the **error case** (invalid input, e.g. soft limit > hard limit).

A good model is `tests/client/alerting/test_alarm.py`.

## pytest tools we already use

| Tool | What for | Example in the project |
|---|---|---|
| `pytest.raises` | Check that an error is raised | `test_soft_limit_above_hard_limit_is_an_error` |
| `tmp_path` | Temporary folder, e.g. for log files. Deleted afterwards. | `test_soft_limit_writes_log_but_no_mail` |
| `monkeypatch` | Replace a function by a fake in the test, e.g. `psutil.disk_usage` | `test_disks_without_snap_without_errors_and_without_duplicates` |
| `capsys` | Check what was printed with `print` | `test_command_config_creates_file` |

## Why fakes (mocks)?

Real measurements change all the time: the disk is 40 % full once, 95 % the
next time. But a test must always end the same way. That is why we replace
`psutil` in the test with a fake that returns a fixed value.

The same goes for sending mail: tests should not send real mails. That is why
`check_alarm` has the parameter `mail_sender`, to which the test passes its
own function.

**Rule of thumb:** if a function is hard to test, that is often a sign that it
does too much at once or has values built in.

## Checklist for new tests

- [ ] The test file is called `test_<module>.py` and is in `tests/`.
- [ ] The test name describes the behaviour.
- [ ] Normal case, edge case and error case covered.
- [ ] No real files outside of `tmp_path`, no real mails, no network.
- [ ] The test fails when you break the code on purpose. (Try it once!)
