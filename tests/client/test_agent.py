"""Tests for src/client/agent.py (command line and the flow of a run)."""

import json

import pytest

from src.client import agent
from src.client.transport import delivery


@pytest.fixture
def agent_paths(tmp_path):
    """All files of the agent in a test folder."""
    return agent.build_paths(tmp_path)


@pytest.fixture
def settings():
    """Settings as read from config.json."""
    return {
        "backend_url": "http://backend.test.local:5001",
        "client_key": "client-key-0123456789",
        "client_id": "pc-lab-01",
        "process_limit": 5,
        "thresholds": {"ram_percent": {"soft_limit": 50, "hard_limit": 95}},
        "mail": None,
    }


def test_single_run_stores_checks_and_sends(settings, agent_paths, sample_measurements):
    sent = []

    result = agent.single_run(
        settings, agent_paths,
        measure=lambda process_limit: sample_measurements,
        sender=lambda message, url, key: sent.append(message))

    assert result == delivery.SENT
    assert sent[0]["client_id"] == "pc-lab-01"
    stored = json.loads(agent_paths["last_measurement"].read_text(encoding="utf-8"))
    assert stored == sent[0]
    # RAM is at 62.5 % and therefore above the soft limit 50.
    assert "RAM usage" in agent_paths["alarm_log"].read_text(encoding="utf-8")


def test_exit_code_is_1_when_buffered(settings, agent_paths, sample_measurements):
    def offline(message, url, key):
        raise OSError("Connection refused")

    exit_code = agent.execute_runs(
        settings, agent_paths,
        measure=lambda process_limit: sample_measurements, sender=offline)

    assert exit_code == 1


def test_error_while_measuring_gives_exit_code_2_and_is_logged(
        settings, agent_paths, caplog):
    def broken(process_limit):
        raise RuntimeError("Sensor broken")

    exit_code = agent.execute_runs(settings, agent_paths, measure=broken)

    assert exit_code == 2
    assert "Sensor broken" in caplog.text


def test_several_runs_with_interval(
        monkeypatch, settings, agent_paths, sample_measurements):
    pauses = []
    monkeypatch.setattr(agent.time, "sleep", pauses.append)
    sent = []

    agent.execute_runs(
        settings, agent_paths, interval=60, runs=3,
        measure=lambda process_limit: sample_measurements,
        sender=lambda message, url, key: sent.append(message))

    assert len(sent) == 3
    assert pauses == [60, 60]


@pytest.mark.parametrize("arguments", [
    ["run", "--interval", "0"],
    ["run", "--runs", "2"],
    ["autostart", "switch-on"],
    [],
])
def test_invalid_arguments(arguments):
    with pytest.raises(SystemExit):
        agent.parse_arguments(arguments)


def test_command_config_creates_file(tmp_path, capsys):
    assert agent.main(["--data-dir", str(tmp_path), "config"]) == 0

    assert (tmp_path / "config.json").exists()
    assert "Created" in capsys.readouterr().out


def test_command_measure_json_shows_the_message(
        monkeypatch, tmp_path, capsys, sample_measurements):
    monkeypatch.setattr(agent.measurement, "measure_all",
                        lambda process_limit: sample_measurements)

    agent.main(["--data-dir", str(tmp_path), "measure", "--json"])

    output = json.loads(capsys.readouterr().out)
    assert output["disk_percent"] == 85.0


def test_error_in_config_json_is_logged(tmp_path):
    (tmp_path / "config.json").write_text("{ broken", encoding="utf-8")

    exit_code = agent.main(["--data-dir", str(tmp_path), "run"])

    assert exit_code == 2
    log = (tmp_path / "logs" / "agent.log").read_text(encoding="utf-8")
    assert "Error in the configuration" in log
