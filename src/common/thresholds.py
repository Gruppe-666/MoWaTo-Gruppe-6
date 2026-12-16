"""Module thresholds: the default soft and hard limits per measured value.

Agent and frontend both start from these values. The agent can change them
per computer in config.json; the frontend uses them as they are.
"""

# Preliminary thresholds, see docs/Frontend-Plan.md.
DEFAULT_THRESHOLDS = {
    "disk_percent": {"soft_limit": 80, "hard_limit": 90},
    "process_count": {"soft_limit": 250, "hard_limit": 400},
    "cpu_percent": {"soft_limit": 80, "hard_limit": 95},
    "ram_percent": {"soft_limit": 80, "hard_limit": 95},
}

# A first proposal, not decided yet. That is why only the agent checks the
# temperature so far; the frontend shows it without a level.
TEMPERATURE_THRESHOLDS = {
    "temperature_celsius": {"soft_limit": 80, "hard_limit": 90},
}
