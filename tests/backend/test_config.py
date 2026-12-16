import pytest

from src.backend.config import (
    DEFAULT_HOST,
    DEFAULT_PORT,
    DEFAULT_RETENTION_DAYS,
    MIN_KEY_LENGTH,
    load_config,
    read_retention_days,
)


def environment(**changes):
    """Returns a complete environment; single values can be changed."""
    values = {
        "MOWATO_DATABASE_URL": "postgresql://test.local/mowato",
        "MOWATO_CLIENT_KEY": "client-key-0123456789",
        "MOWATO_READ_KEY": "read-key-0123456789",
    }
    values.update(changes)
    return values


def test_complete_environment_gives_config():
    config = load_config(environment())

    assert config.database_url == "postgresql://test.local/mowato"
    assert config.client_key == "client-key-0123456789"
    assert config.read_key == "read-key-0123456789"


def test_without_host_and_port_the_defaults_apply():
    config = load_config(environment())

    assert config.host == DEFAULT_HOST
    assert config.port == DEFAULT_PORT


def test_host_and_port_come_from_the_environment():
    config = load_config(environment(MOWATO_HOST="0.0.0.0", MOWATO_PORT="8080"))

    assert config.host == "0.0.0.0"
    assert config.port == 8080


def test_missing_database_url_is_error():
    values = environment()
    del values["MOWATO_DATABASE_URL"]

    with pytest.raises(ValueError, match="MOWATO_DATABASE_URL is missing"):
        load_config(values)


def test_empty_client_key_is_error():
    with pytest.raises(ValueError, match="MOWATO_CLIENT_KEY is missing"):
        load_config(environment(MOWATO_CLIENT_KEY="  "))


def test_too_short_read_key_is_error():
    too_short = "x" * (MIN_KEY_LENGTH - 1)

    with pytest.raises(ValueError, match="MOWATO_READ_KEY is too short"):
        load_config(environment(MOWATO_READ_KEY=too_short))


def test_key_with_exactly_min_length_is_allowed():
    exact = "x" * MIN_KEY_LENGTH

    config = load_config(environment(MOWATO_READ_KEY=exact))

    assert config.read_key == exact


def test_port_as_text_is_error():
    with pytest.raises(ValueError, match="must be an integer"):
        load_config(environment(MOWATO_PORT="abc"))


def test_retention_without_value_is_default():
    assert read_retention_days({}) == DEFAULT_RETENTION_DAYS


def test_retention_comes_from_the_environment():
    assert read_retention_days({"MOWATO_RETENTION_DAYS": "90"}) == 90


def test_retention_of_0_days_is_error():
    # 0 days would delete all measurements at every run.
    with pytest.raises(ValueError, match="at least 1"):
        read_retention_days({"MOWATO_RETENTION_DAYS": "0"})
