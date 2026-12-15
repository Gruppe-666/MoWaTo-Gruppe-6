# Tests

Tests are small programs that check whether our code does what it should.
They run automatically on GitHub at every push (CI). If a test is red, nothing
is merged.

## Running tests

```bash
python -m pytest            # all tests
python -m pytest -v         # with the name of every single test
python -m pytest tests/test_alarm.py                 # only one file
python -m pytest -k hard_limit                       # only tests with "hard_limit" in the name
```

## Where tests live

```text
tests/
├── conftest.py              Sample measurements for the client tests (fixture)
├── test_agent.py
├── test_alarm.py
├── test_autostart.py
├── test_checks.py
├── test_client_config.py    Name: see the exception below
├── test_delivery.py
├── test_integration.py      Integration tests: agent sends to the real backend
├── test_measurement.py
├── test_message.py
├── test_output.py
├── test_paths.py
├── test_qs_limits.py
├── test_storage.py
├── test_temperature.py
├── backend/                 Tests for src/backend/ (validation, endpoints, database)
└── frontend/                Tests for src/frontend/ (app, data source, status)
```

Rule: `module_name.py` belongs to `tests/test_module_name.py`. Test functions
start with `test_`, otherwise pytest does not find them.

Exception: every file name of a test file may appear only **once**. The test
folders have no `__init__.py`, so pytest knows a test file only by its name.
Two files `test_app.py` (frontend and backend) give the error
`import file mismatch`. That is why the test for `src/backend/app.py` is
called `tests/backend/test_backend_app.py`, the test for
`src/client/config.py` is called `test_client_config.py` and the test for
`src/frontend/config.py` is called `test_frontend_config.py`.

## Unit tests and integration tests

| | Unit test | Integration test |
|---|---|---|
| Checks | a single function | several modules working together |
| Example | `check_value(85, 80, 95) == SOFT` | `agent.main(["run", ...])` really measures → the real backend accepts the measurement |
| Replaced by fakes | everything that is not the function itself | only the edges: the backend's database and the temperature sensor |
| File | `test_alarm.py`, `test_measurement.py` | `test_integration.py` |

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
python -m pytest --ignore=tests/test_integration.py   # only unit tests
python -m pytest tests/test_integration.py            # only integration tests
```

## Database tests

`tests/backend/test_database.py` checks `src/backend/database.py` against a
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

python -m pytest tests/backend

# Stop the test database (--rm deletes it at the same time)
docker stop mowato-test-db
```

The password `only-for-tests` is on purpose: the database can only be reached
from this computer and is deleted when it stops. This does not hold for real
databases.

All other backend tests need no database. There the app gets a `FakeStorage`
through `create_app(storage, config)`, which keeps everything in a list. This
is the same pattern as `mail_sender` in `alarm.py`.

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

A good model is `tests/test_alarm.py`.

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
