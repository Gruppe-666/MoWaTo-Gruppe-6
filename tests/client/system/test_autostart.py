"""Tests for src/client/autostart.py.

Nothing is really set up here. Instead of calling schtasks or systemctl,
a fake function only remembers the commands.
"""

from pathlib import Path

from src.client.system import autostart


class FakeExecution:
    """Fake for run_command: only remembers the commands."""

    def __init__(self):
        self.commands = []

    def __call__(self, command, check=True):
        self.commands.append(command)


def test_windows_command_puts_paths_with_spaces_in_quotes():
    commands = autostart.windows_commands(
        r"C:\Program Files\Python\pythonw.exe", r"C:\My Folder\mowato.py")

    create = commands[0]
    call = create[create.index("/TR") + 1]
    assert call == (r'"C:\Program Files\Python\pythonw.exe" '
                    r'"C:\My Folder\mowato.py" run')
    assert "/RL" not in create          # without admin rights (decision 0009)
    assert ["/SC", "MINUTE", "/MO", "1"] == create[5:9]
    assert commands[1] == ["schtasks", "/Run", "/TN", autostart.TASK_NAME]


def test_background_interpreter_takes_pythonw_if_present(tmp_path):
    python = tmp_path / "python.exe"
    (tmp_path / "pythonw.exe").write_text("", encoding="utf-8")

    assert autostart.background_interpreter(python, "nt") == str(
        tmp_path / "pythonw.exe")
    assert autostart.background_interpreter(python, "posix") == str(python)


def test_systemd_files():
    files = autostart.systemd_files("/venv/bin/python", "/repo/mowato.py")

    service = files["mowato-agent.service"]
    timer = files["mowato-agent.timer"]
    assert 'ExecStart="/venv/bin/python" "/repo/mowato.py" run' in service
    assert "Type=oneshot" in service
    assert "OnUnitActiveSec=1min" in timer
    assert "AccuracySec=1s" in timer
    assert "WantedBy=timers.target" in timer


def test_linux_setup_and_remove(tmp_path):
    execution = FakeExecution()

    autostart.linux_setup(execution, folder=tmp_path)

    assert (tmp_path / "mowato-agent.service").exists()
    assert (tmp_path / "mowato-agent.timer").exists()
    assert ["systemctl", "--user", "enable", "--now",
            "mowato-agent.timer"] in execution.commands

    autostart.linux_remove(execution, folder=tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_windows_setup_removes_old_task():
    execution = FakeExecution()

    autostart.windows_setup(execution)

    assert execution.commands[0] == [
        "schtasks", "/Delete", "/F", "/TN", autostart.OLD_TASK_NAME]
    assert execution.commands[1][:2] == ["schtasks", "/Create"]


def test_start_file_exists():
    assert autostart.START_FILE.name == "mowato.py"
    assert autostart.START_FILE.is_file()


# --- Ready-made file (PyInstaller) instead of python mowato.py ---


def test_background_variant_also_applies_to_the_ready_made_agent(tmp_path):
    agent = tmp_path / "mowato-agent.exe"
    (tmp_path / "mowato-agentw.exe").write_text("", encoding="utf-8")

    assert autostart.background_interpreter(agent, "nt") == str(
        tmp_path / "mowato-agentw.exe")


def test_start_program_from_the_repository_needs_mowato_py():
    program, start_file = autostart.start_program(
        frozen=False, program="/venv/bin/python", operating_system="posix")

    # str(Path(...)): start_program converts the path with Path. On Windows
    # this turns "/" into "\". In real use that is correct, because the path
    # then comes from the same operating system anyway.
    assert program == str(Path("/venv/bin/python"))
    assert start_file == autostart.START_FILE


def test_start_program_as_ready_made_file_starts_itself():
    program, start_file = autostart.start_program(
        frozen=True, program="/opt/mowato/mowato-agent",
        operating_system="posix")

    assert program == str(Path("/opt/mowato/mowato-agent"))
    assert start_file is None


def test_windows_command_for_ready_made_file_without_start_file():
    commands = autostart.windows_commands(r"C:\MoWaTo\mowato-agentw.exe", None)

    create = commands[0]
    assert create[create.index("/TR") + 1] == r"C:\MoWaTo\mowato-agentw.exe run"


def test_systemd_files_for_ready_made_file():
    files = autostart.systemd_files("/opt/mowato/mowato-agent", None)

    assert 'ExecStart="/opt/mowato/mowato-agent" run' in files["mowato-agent.service"]
