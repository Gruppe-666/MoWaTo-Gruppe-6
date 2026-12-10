import time
import subprocess
import sys
from pathlib import Path

from BenutzerAuslesen import (
    logpfad_konfigurieren,
    eingeloggte_nutzer_ermitteln
)


def automatisches_monitoring():
    """Erfasst und speichert regelmaessig alle Messdaten."""
    logpfad_konfigurieren(Path("logs"))

    while True:
        subprocess.run(
            [sys.executable, "monitoring.py", "--check", "all"],
            check=True
        )

        eingeloggte_nutzer_ermitteln()

        print("Alle Messdaten wurden gespeichert.")
        time.sleep(60)


if __name__ == "__main__":
    try:
        automatisches_monitoring()
    except KeyboardInterrupt:
        print("Monitoring beendet.")
