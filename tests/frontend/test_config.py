"""Tests for src/frontend/config.py.

Not test_config.py: tests/backend/ already has that name (docs/Tests.md).
"""

import pytest

from src.frontend.config import (
    DEFAULT_CACHE_SECONDS,
    DEFAULT_PORT,
    load_config,
)

# Placeholder, not a real key.
KEY = "read-key-0123456789"


def api_environment(**more):
    """Returns an environment for MOWATO_DATA_SOURCE=api."""
    environment = {
        "MOWATO_DATA_SOURCE": "api",
        "MOWATO_BACKEND_URL": "http://backend.test:5001",
        "MOWATO_READ_KEY": KEY,
    }
    environment.update(more)
    return environment


def test_without_settings_mock_on_localhost():
    config = load_config({})

    assert config.data_source == "mock"
    assert config.host == "127.0.0.1"
    assert config.port == DEFAULT_PORT
    assert config.cache_seconds == DEFAULT_CACHE_SECONDS
    assert config.behind_proxy is False


def test_api_with_all_settings():
    config = load_config(api_environment())

    assert config.data_source == "api"
    assert config.backend_url == "http://backend.test:5001"
    assert config.read_key == KEY


def test_unknown_data_source_is_an_error():
    with pytest.raises(ValueError, match="does-not-exist"):
        load_config({"MOWATO_DATA_SOURCE": "does-not-exist"})


def test_api_without_backend_url_is_an_error():
    environment = api_environment(MOWATO_BACKEND_URL="")

    with pytest.raises(ValueError, match="MOWATO_BACKEND_URL"):
        load_config(environment)


def test_api_without_key_is_an_error():
    environment = api_environment(MOWATO_READ_KEY="   ")

    with pytest.raises(ValueError, match="MOWATO_READ_KEY"):
        load_config(environment)


def test_host_and_port_from_the_environment():
    # This is how it runs in the container: on all network interfaces.
    config = load_config({"MOWATO_HOST": "0.0.0.0", "MOWATO_PORT": "8080"})

    assert config.host == "0.0.0.0"
    assert config.port == 8080


def test_port_must_be_a_number():
    with pytest.raises(ValueError, match="MOWATO_PORT"):
        load_config({"MOWATO_PORT": "eighty"})


def test_cache_zero_is_allowed():
    config = load_config({"MOWATO_CACHE_SECONDS": "0"})

    assert config.cache_seconds == 0


def test_negative_cache_is_an_error():
    with pytest.raises(ValueError, match="at least 0"):
        load_config({"MOWATO_CACHE_SECONDS": "-1"})


@pytest.mark.parametrize("text", ["1", "true", "YES", " yes ", "on"])
def test_behind_proxy_yes(text):
    assert load_config({"MOWATO_BEHIND_PROXY": text}).behind_proxy


@pytest.mark.parametrize("text", ["", "0", "no", "false"])
def test_behind_proxy_no(text):
    assert not load_config({"MOWATO_BEHIND_PROXY": text}).behind_proxy
