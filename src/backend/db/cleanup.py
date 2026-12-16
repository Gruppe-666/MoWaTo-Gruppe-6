"""Module cleanup: deletes measurements older than the retention period.

Does not run in the backend itself, but as its own short command. In K3s a
CronJob starts it every night (deploy/k3s/40-cleanup.yaml). By hand:

    python -m src.backend.db.cleanup

Needs MOWATO_DATABASE_URL, optionally MOWATO_RETENTION_DAYS (default 30).
See docs/decisions/0008-measurement-retention.md.
"""

import os
from datetime import datetime

from src.backend.config import read_required, read_retention_days
from src.backend.db.database import DatabaseUnavailable, PostgresStorage


def clean_up(storage, days, now):
    """Deletes old measurements and returns a message for the log."""
    count = storage.delete_old_measurements(days, now)
    return f"Deleted {count} measurements older than {days} days."


def main(environment=None, clock=datetime.now):
    """Reads the settings, cleans up and prints the result."""
    if environment is None:
        environment = os.environ
    try:
        url = read_required(environment, "MOWATO_DATABASE_URL")
        days = read_retention_days(environment)
        message = clean_up(PostgresStorage(url), days, clock())
    except (ValueError, DatabaseUnavailable) as error:
        # Exit code 1: K3s then shows the CronJob run as failed.
        raise SystemExit(f"Cleanup failed: {error}") from error
    print(message)
    return message


if __name__ == "__main__":
    main()
