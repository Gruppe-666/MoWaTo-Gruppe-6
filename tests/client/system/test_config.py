"""Tests for src/client/config.py.

Not test_config.py: the backend tests would need the same name
(docs/Tests.md).
"""

import json
import socket

import pytest

from src.client.system import config


def test_without_file_the_defaults_apply(tmp_path):
    result = config.load_config(tmp_path / "config.json")
    assert result == config.DEFAULT_CONFIG


def test_own_values_only_override_what_is_in_the_file(tmp_path):
    file = tmp_path / "config.json"
    file.write_text(json.dumps({
        "backend_url": "http://backend.test.local:5001",
        "thresholds": {"cpu_percent": {"soft_limit": 50, "hard_limit": 60}},
    }), encoding="utf-8")

    result = config.load_config(file)

    assert result["backend_url"] == "http://backend.test.local:5001"
    assert result["thresholds"]["cpu_percent"] == {"soft_limit": 50, "hard_limit": 60}
    # Thresholds that are not mentioned stay as they are.
    assert result["thresholds"]["ram_percent"] == {"soft_limit": 80, "hard_limit": 95}
    # The defaults themselves must not change.
    assert config.DEFAULT_THRESHOLDS["cpu_percent"]["soft_limit"] == 80


def test_broken_json_gives_a_clear_error(tmp_path):
    file = tmp_path / "config.json"
    file.write_text("{ no json", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON"):
        config.load_config(file)


def test_typo_in_a_name_is_reported(tmp_path):
    file = tmp_path / "config.json"
    file.write_text(json.dumps({"backend_ulr": "x"}), encoding="utf-8")
    with pytest.raises(ValueError, match="backend_ulr"):
        config.load_config(file)


def test_client_id_without_setting_is_the_hostname():
    settings = {"client_id": None}
    assert config.determine_client_id(settings) == socket.gethostname()
    settings = {"client_id": "pc-lab-01"}
    assert config.determine_client_id(settings) == "pc-lab-01"


def test_example_is_only_created_if_missing(tmp_path):
    file = tmp_path / "MoWaTo" / "config.json"

    assert config.write_example_config(file) is True
    assert config.load_config(file) == config.DEFAULT_CONFIG
    assert config.write_example_config(file) is False


def test_soft_limit_above_hard_limit_is_caught_when_loading(tmp_path):
    file = tmp_path / "config.json"
    file.write_text(json.dumps({
        "thresholds": {"cpu_percent": {"soft_limit": 95, "hard_limit": 80}},
    }), encoding="utf-8")
    with pytest.raises(ValueError, match="cpu_percent"):
        config.load_config(file)
