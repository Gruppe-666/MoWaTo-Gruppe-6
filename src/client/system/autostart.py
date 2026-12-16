"""Module autostart: sets up the agent's run every minute (decision 0003).

Windows: task "MoWaTo-Agent" in Task Scheduler (schtasks), without
         administrator rights (decision 0009).
Linux:   systemd timer for the logged-in user (systemctl --user).

The functions that build commands and file contents change nothing on the
system. That way they can be tested on every operating system. Only the
functions *_setup and *_remove really call schtasks or systemctl.

The agent runs in two ways: from the repository with Python (python
mowato.py) or as a ready-made file built by PyInstaller (mowato-agent.exe
or mowato-agent, see docs/Deployment.md). In the second case there is
neither Python nor mowato.py; the file starts itself.
"""

import os
import subprocess
import sys
from pathlib import Path

TASK_NAME = "MoWaTo-Agent"
# Name of the old task from mowato.py --install-autostart. It starts a
# script that no longer exists and is removed during setup.
OLD_TASK_NAME = "MoWaTo-Monitoring"
SYSTEMD_NAME = "mowato-agent"

# Start file in the root folder of the repository (mowato.py). parents[3]:
# system/ -> client/ -> src/ -> root folder.
START_FILE = Path(__file__).resolve().parents[3] / "mowato.py"


def background_interpreter(python=None, operating_system=None):
    """On Windows, chooses the variant without a window if it exists.

    The rule is the same for Python and for the ready-made agent: a "w" is
    added after the name (python.exe -> pythonw.exe, mowato-agent.exe ->
    mowato-agentw.exe). That way no black window pops up every minute.
    """
    python = Path(python or sys.executable)
    operating_system = operating_system or os.name
    if operating_system == "nt":
        without_window = python.with_name(python.stem + "w" + python.suffix)
        if without_window.is_file():
            return str(without_window)
    return str(python)


def start_program(frozen=None, program=None, operating_system=None):
    """Returns (program, start file) for the autostart.

    PyInstaller sets sys.frozen in the ready-made file ("frozen").
    Then sys.executable is the agent itself, and there is no start file.
    """
    if frozen is None:
        frozen = getattr(sys, "frozen", False)
    program = background_interpreter(program, operating_system)
    if frozen:
        return program, None
    return program, START_FILE


def call_parts(program, start_file):
    """Builds the call as a list: program, start file if any, command run."""
    parts = [str(program)]
    if start_file is not None:
        parts.append(str(start_file))
    parts.append("run")
    return parts


def windows_commands(python, start_file):
    """Builds the schtasks commands that create the task and start it right away."""
    # list2cmdline puts quotes around paths with spaces.
    call = subprocess.list2cmdline(call_parts(python, start_file))
    return [
        ["schtasks", "/Create", "/F", "/TN", TASK_NAME,
         "/SC", "MINUTE", "/MO", "1", "/TR", call],
        ["schtasks", "/Run", "/TN", TASK_NAME],
    ]


def systemd_dir():
    """Returns the folder for the user's systemd files."""
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "systemd" / "user"


def systemd_files(python, start_file):
    """Builds the content of the .service and .timer file for systemd."""
    # systemd splits at spaces, so every path goes in quotes.
    exec_start = f'"{python}"'
    if start_file is not None:
        exec_start += f' "{start_file}"'
    service = (
        "[Unit]\n"
        "Description=MoWaTo agent: one measurement run\n"
        "\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"ExecStart={exec_start} run\n"
    )
    timer = (
        "[Unit]\n"
        "Description=Start the MoWaTo agent every minute\n"
        "\n"
        "[Timer]\n"
        "OnBootSec=1min\n"
        "OnUnitActiveSec=1min\n"
        # Without this, systemd may delay a run by up to one minute.
        "AccuracySec=1s\n"
        "\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )
    return {f"{SYSTEMD_NAME}.service": service, f"{SYSTEMD_NAME}.timer": timer}


def run_command(command, check=True):
    """Runs a command and returns the result."""
    return subprocess.run(command, check=check, capture_output=True, text=True)


def windows_setup(execute=run_command):
    """Creates the Windows task and starts it once right away."""
    execute(["schtasks", "/Delete", "/F", "/TN", OLD_TASK_NAME], check=False)
    for command in windows_commands(*start_program()):
        execute(command)
    return f"Windows task {TASK_NAME} set up (every minute)."


def windows_remove(execute=run_command):
    """Deletes the Windows task."""
    execute(["schtasks", "/Delete", "/F", "/TN", TASK_NAME])
    return f"Windows task {TASK_NAME} removed."


def linux_setup(execute=run_command, folder=None):
    """Writes the systemd files and starts the timer."""
    folder = Path(folder or systemd_dir())
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in systemd_files(*start_program()).items():
        (folder / name).write_text(content, encoding="utf-8")

    execute(["systemctl", "--user", "daemon-reload"])
    execute(["systemctl", "--user", "enable", "--now", f"{SYSTEMD_NAME}.timer"])
    return (
        f"systemd timer {SYSTEMD_NAME}.timer set up (every minute).\n"
        "It runs as long as you are logged in. To make it run without a "
        "login as well: loginctl enable-linger"
    )


def linux_remove(execute=run_command, folder=None):
    """Stops the timer and deletes the systemd files."""
    folder = Path(folder or systemd_dir())
    execute(["systemctl", "--user", "disable", "--now", f"{SYSTEMD_NAME}.timer"],
            check=False)
    for name in systemd_files("", ""):
        (folder / name).unlink(missing_ok=True)
    execute(["systemctl", "--user", "daemon-reload"])
    return f"systemd timer {SYSTEMD_NAME}.timer removed."


def setup_autostart():
    """Sets up the autostart for the current operating system."""
    if os.name == "nt":
        return windows_setup()
    if sys.platform.startswith("linux"):
        return linux_setup()
    raise OSError("Autostart is only available on Windows and Linux.")


def remove_autostart():
    """Removes the autostart for the current operating system."""
    if os.name == "nt":
        return windows_remove()
    if sys.platform.startswith("linux"):
        return linux_remove()
    raise OSError("Autostart is only available on Windows and Linux.")
