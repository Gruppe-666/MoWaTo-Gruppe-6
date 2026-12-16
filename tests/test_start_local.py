import json

import pytest

import start_local


def test_key_is_long_enough_for_the_backend():
    # The backend requires at least 16 characters.
    assert len(start_local.create_key()) >= 16


def test_key_is_different_every_time():
    assert start_local.create_key() != start_local.create_key()


def test_backend_gets_database_keys_and_own_port():
    environment = start_local.backend_environment({}, "c" * 32, "r" * 32)

    assert environment["MOWATO_DATABASE_URL"].endswith(":55433/mowato")
    assert environment["MOWATO_CLIENT_KEY"] == "c" * 32
    assert environment["MOWATO_READ_KEY"] == "r" * 32
    assert environment["MOWATO_PORT"] == "5001"


def test_port_from_the_terminal_is_overwritten():
    # Otherwise backend and frontend would take the same port.
    base = {"MOWATO_PORT": "8080", "PATH": "/usr/bin"}

    backend = start_local.backend_environment(base, "c" * 32, "r" * 32)
    frontend = start_local.frontend_environment(base, "r" * 32, mock_only=False)

    assert backend["MOWATO_PORT"] == "5001"
    assert frontend["MOWATO_PORT"] == "5000"
    assert backend["PATH"] == "/usr/bin"


def test_base_environment_stays_unchanged():
    base = {"PATH": "/usr/bin"}

    start_local.backend_environment(base, "c" * 32, "r" * 32)

    assert base == {"PATH": "/usr/bin"}


def test_frontend_asks_the_backend_with_the_read_key():
    environment = start_local.frontend_environment({}, "r" * 32, mock_only=False)

    assert environment["MOWATO_DATA_SOURCE"] == "api"
    assert environment["MOWATO_BACKEND_URL"] == "http://127.0.0.1:5001"
    assert environment["MOWATO_READ_KEY"] == "r" * 32


def test_frontend_with_mock_needs_no_backend():
    environment = start_local.frontend_environment({}, "", mock_only=True)

    assert environment["MOWATO_DATA_SOURCE"] == "mock"
    assert "MOWATO_BACKEND_URL" not in environment


def test_agent_config_is_created(tmp_path):
    file = start_local.write_agent_config(tmp_path / "agent", "c" * 32)

    settings = json.loads(file.read_text(encoding="utf-8"))
    assert settings == {"backend_url": "http://127.0.0.1:5001",
                        "client_key": "c" * 32}


def test_agent_config_keeps_own_entries(tmp_path):
    file = tmp_path / "config.json"
    file.write_text(json.dumps({"process_limit": 3, "client_key": "old"}),
                    encoding="utf-8")

    start_local.write_agent_config(tmp_path, "new" * 8)

    settings = json.loads(file.read_text(encoding="utf-8"))
    assert settings["process_limit"] == 3
    assert settings["client_key"] == "new" * 8


def test_default_arguments():
    arguments = start_local.read_arguments([])

    assert arguments.mock_only is False
    assert arguments.interval == 10


def test_interval_zero_is_an_error():
    # parser.error() ends the program with SystemExit.
    with pytest.raises(SystemExit):
        start_local.read_arguments(["--interval", "0"])
