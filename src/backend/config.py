"""Module config: reads the settings of the backend from the environment.

Everything that differs between laptop, CI and K3s (database, keys, port)
is not in the code, but in environment variables. That way no passwords end
up in the repository. Overview of all variables: docs/API.md#configuration.
"""

from dataclasses import dataclass

# Shorter keys are too easy to guess.
MIN_KEY_LENGTH = 16

DEFAULT_HOST = "127.0.0.1"
# The frontend already uses port 5000. This way both can run at the same time.
DEFAULT_PORT = 5001
DEFAULT_RETENTION_DAYS = 30


# @dataclass writes __init__ for us: Config(database_url=..., ...) creates an
# object with exactly these fields. You read them with config.port instead
# of config["port"].
@dataclass
class Config:
    """All settings the server needs to start."""

    database_url: str
    client_key: str
    read_key: str
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT


def read_required(environment, name):
    """Returns the value of the variable or raises ValueError if it is missing."""
    value = environment.get(name, "").strip()
    if value == "":
        raise ValueError(f"Environment variable {name} is missing.")
    return value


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


def read_key(environment, name):
    """Returns the key if it is set and long enough."""
    key = read_required(environment, name)
    if len(key) < MIN_KEY_LENGTH:
        raise ValueError(
            f"Environment variable {name} is too short, at least "
            f"{MIN_KEY_LENGTH} characters.")
    return key


def read_retention_days(environment):
    """Returns how many days measurements are kept (default 30)."""
    return read_integer(environment, "MOWATO_RETENTION_DAYS",
                        DEFAULT_RETENTION_DAYS, min_value=1)


def load_config(environment):
    """Builds the configuration of the server from the environment variables."""
    # environment is os.environ in real use, a normal dict in the tests.
    return Config(
        database_url=read_required(environment, "MOWATO_DATABASE_URL"),
        client_key=read_key(environment, "MOWATO_CLIENT_KEY"),
        read_key=read_key(environment, "MOWATO_READ_KEY"),
        host=environment.get("MOWATO_HOST", DEFAULT_HOST),
        port=read_integer(environment, "MOWATO_PORT", DEFAULT_PORT,
                          min_value=1),
    )
