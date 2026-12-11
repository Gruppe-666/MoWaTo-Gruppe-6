import time
import subprocess
import sys
from pathlib import Path

from src.client.BenutzerAuslesen import (
    eingeloggte_nutzer_ermitteln,
    konfiguriere_logger,
)


def automatisches_monitoring():
    """Erfasst und speichert regelmaessig alle Messdaten."""
    logger = konfiguriere_logger(Path("logs") / "benutzer.log")

    while True:
        subprocess.run(
            [sys.executable, "monitoring.py", "--check", "all"],
            check=True
        )

        eingeloggte_nutzer_ermitteln(logger)

        print("Alle Messdaten wurden gespeichert.")
        time.sleep(60)


if __name__ == "__main__":
    try:
        automatisches_monitoring()
    except KeyboardInterrupt:
        print("Monitoring beendet.")
