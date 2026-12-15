"""Module config: reads the settings of the frontend from the environment.

As in the backend (src/backend/config.py), everything that differs between
laptop and K3s is in environment variables and not in the code. The values
are read and checked once at startup. If something is missing, the frontend
does not start at all, instead of crashing later at the first request.
Overview of all variables: docs/Frontend-Plan.md#configuration.
"""

from dataclasses import dataclass

MOCK = "mock"
API = "api"
ALLOWED_DATA_SOURCES = [MOCK, API]

DEFAULT_HOST = "127.0.0.1"
# The backend uses port 5001. This way both can run at the same time.
DEFAULT_PORT = 5000
# How long the frontend remembers an answer of the backend. Several open
# browsers then do not ask one by one, but share one answer.
DEFAULT_CACHE_SECONDS = 5

# Texts that count as "yes", e.g. MOWATO_BEHIND_PROXY=1.
YES_VALUES = ["1", "true", "yes", "on"]


# @dataclass writes __init__ for us, as in the backend.
@dataclass
class Config:
    """All settings the frontend needs to start."""

    data_source: str = MOCK
    backend_url: str = ""
    read_key: str = ""
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    cache_seconds: int = DEFAULT_CACHE_SECONDS
    behind_proxy: bool = False


def read_integer(environment, name, default, min_value):
    """Returns the variable as an integer, without a value the default."""
    text = environment.get(name, "").strip()
    if text == "":
        return default
    try:
        number = int(text)
    except ValueError:
        raise ValueError(
            f"Environment variable {name} must be an integer, "
            f"not '{text}'.") from None
    if number < min_value:
        raise ValueError(
            f"Environment variable {name} must be at least {min_value}.")
    return number


def read_yes_no(environment, name):
    """Returns True if the variable contains e.g. '1' or 'yes'."""
    return environment.get(name, "").strip().lower() in YES_VALUES


def load_config(environment):
    """Builds the configuration of the frontend from the environment variables."""
    # environment is os.environ in real use, a normal dict in the tests.
    data_source = environment.get("MOWATO_DATA_SOURCE", MOCK).strip() or MOCK
    if data_source not in ALLOWED_DATA_SOURCES:
        raise ValueError(
            f"Unknown data source '{data_source}'. "
            f"Allowed are {', '.join(ALLOWED_DATA_SOURCES)}.")

    backend_url = environment.get("MOWATO_BACKEND_URL", "").strip()
    read_key = environment.get("MOWATO_READ_KEY", "").strip()
    if data_source == API and (backend_url == "" or read_key == ""):
        raise ValueError(
            "For MOWATO_DATA_SOURCE=api, MOWATO_BACKEND_URL and "
            "MOWATO_READ_KEY must be set.")

    return Config(
        data_source=data_source,
        backend_url=backend_url,
        read_key=read_key,
        host=environment.get("MOWATO_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST,
        port=read_integer(environment, "MOWATO_PORT", DEFAULT_PORT,
                          min_value=1),
        # 0 is allowed and means: do not cache anything.
        cache_seconds=read_integer(
            environment, "MOWATO_CACHE_SECONDS",
            DEFAULT_CACHE_SECONDS, min_value=0),
        behind_proxy=read_yes_no(environment, "MOWATO_BEHIND_PROXY"),
    )
