"""Module paths: finds the per-user default folders of the MoWaTo client.

All modules use these functions so that measurements and logs always end up
in the same folder on Windows and Linux.
"""

import os
from pathlib import Path


def default_data_dir(operating_system=None):
    """Returns the MoWaTo folder in the user's profile.

    Windows: %LOCALAPPDATA%\\MoWaTo
    Linux:   $XDG_STATE_HOME/MoWaTo (otherwise ~/.local/state/MoWaTo)
    """
    if operating_system is None:
        operating_system = os.name

    if operating_system == "nt":
        base = os.environ.get("LOCALAPPDATA")
        if not base:
            base = Path.home() / "AppData" / "Local"
    else:
        base = os.environ.get("XDG_STATE_HOME")
        if not base:
            base = Path.home() / ".local" / "state"

    return Path(base) / "MoWaTo"


def default_log_dir(operating_system=None):
    """Returns the folder for all log files of the client."""
    return default_data_dir(operating_system) / "logs"
