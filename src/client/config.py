"""Module config: reads the settings of the agent from config.json.

The file lives in the data folder (see paths.py) and is optional. If it is
missing, the defaults below apply. If the file contains only some of the
settings, the defaults apply for the rest as well.

Example config.json:

    {
      "backend_url": "http://192.168.56.10:5001",
      "thresholds": {"cpu_percent": {"soft_limit": 70, "hard_limit": 90}}
    }

Keys and passwords (client_key, mail server) belong only in this local
file, never in the repository.
"""

import copy
import json
import socket
from pathlib import Path

# Preliminary thresholds, the same as in the frontend (src/frontend/status.py).
# The temperature limits are a first proposal and have not been decided yet.
DEFAULT_THRESHOLDS = {
    "disk_percent": {"soft_limit": 80, "hard_limit": 90},
    "process_count": {"soft_limit": 250, "hard_limit": 400},
    "cpu_percent": {"soft_limit": 80, "hard_limit": 95},
    "ram_percent": {"soft_limit": 80, "hard_limit": 95},
    "temperature_celsius": {"soft_limit": 80, "hard_limit": 90},
}

DEFAULT_CONFIG = {
    # Address of the backend (port 5001, see docs/API.md).
    "backend_url": "http://127.0.0.1:5001",
    # Key for authenticating with the backend. Must match
    # MOWATO_CLIENT_KEY in the backend. Secret: never commit it.
    "client_key": None,
    # None means: use the hostname as client ID (decision 0009).
    "client_id": None,
    # How many processes per list (by CPU, by RAM) are sent along.
    "process_limit": 5,
    "thresholds": DEFAULT_THRESHOLDS,
    # None means: no mail. Otherwise a dictionary as in alarm.send_email.
    "mail": None,
}


def load_config(file):
    """Reads config.json and fills in missing settings with the defaults."""
    # deepcopy, so that nobody changes the defaults themselves by accident.
    config = copy.deepcopy(DEFAULT_CONFIG)

    file = Path(file)
    if not file.exists():
        return config

    try:
        own = json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{file} is not valid JSON: {error}") from error
    if not isinstance(own, dict):
        raise TypeError(f"{file} must contain a JSON object {{...}}.")

    unknown = set(own) - set(DEFAULT_CONFIG)
    if unknown:
        raise ValueError(
            f"Unknown setting in {file}: {', '.join(sorted(unknown))}")

    # Take over the thresholds one by one: whoever changes only cpu_percent
    # keeps the defaults for all other measurements.
    own_thresholds = own.pop("thresholds", {})
    config.update(own)
    config["thresholds"].update(own_thresholds)
    validate_thresholds(config["thresholds"])
    return config


def validate_thresholds(thresholds):
    """Checks that every soft limit is lower than its hard limit.

    Otherwise only alarm.check_value() would stop in the middle of a run.
    Here the typo is noticed right at the start, with a clear message.
    """
    for metric, limits in thresholds.items():
        if limits["soft_limit"] >= limits["hard_limit"]:
            raise ValueError(
                f"Threshold {metric}: soft_limit ({limits['soft_limit']}) must "
                f"be lower than hard_limit ({limits['hard_limit']}).")


def determine_client_id(config):
    """Returns the client ID from the config, or the hostname."""
    return config["client_id"] or socket.gethostname()


def write_example_config(file):
    """Creates a config.json with all defaults if it is missing."""
    file = Path(file)
    if file.exists():
        return False
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(
        json.dumps(DEFAULT_CONFIG, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return True
