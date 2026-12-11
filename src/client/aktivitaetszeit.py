"""Zeigt an, wie lange der Rechner (Windows oder Linux) schon eingeschaltet ist."""

import time
from datetime import datetime

import psutil


def laufzeit_ermitteln(
    startzeit_sekunden=None,
    aktuellezeit_sekunden=None,
):
    """Ermittelt die Laufzeit seit dem letzten Systemstart in Sekunden."""
    if startzeit_sekunden is None:
        startzeit_sekunden = psutil.boot_time()
    if aktuellezeit_sekunden is None:
        aktuellezeit_sekunden = time.time()

    if startzeit_sekunden < 0:
        raise ValueError("Die Startzeit darf nicht negativ sein.")
    if aktuellezeit_sekunden < startzeit_sekunden:
        raise ValueError(
            "Die aktuelle Zeit darf nicht vor der Startzeit liegen."
        )

    return aktuellezeit_sekunden - startzeit_sekunden


def dauer_formatieren(laufzeit_sekunden):
    """Formatiert Sekunden als Tage, Stunden, Minuten und Sekunden."""
    if laufzeit_sekunden < 0:
        raise ValueError("Die Laufzeit darf nicht negativ sein.")

    gesamtsekunden = int(laufzeit_sekunden)
    tage, rest = divmod(gesamtsekunden, 24 * 60 * 60)
    stunden, rest = divmod(rest, 60 * 60)
    minuten, sekunden = divmod(rest, 60)

    teile = []
    if tage:
        teile.append(f"{tage} Tag{'e' if tage != 1 else ''}")
    if stunden:
        teile.append(f"{stunden} Stunde{'n' if stunden != 1 else ''}")
    if minuten:
        teile.append(f"{minuten} Minute{'n' if minuten != 1 else ''}")
    teile.append(f"{sekunden} Sekunde{'n' if sekunden != 1 else ''}")
    return ", ".join(teile)


def startzeit_ermitteln(startzeit_sekunden=None):
    """Wandelt die Startzeit in ein lesbares Datum und Uhrzeit um."""
    if startzeit_sekunden is None:
        startzeit_sekunden = psutil.boot_time()
    return datetime.fromtimestamp(startzeit_sekunden)


def main():
    """Gibt Startzeit und bisherige Laufzeit des Geräts aus."""
    startzeit_sekunden = psutil.boot_time()
    laufzeit_sekunden = laufzeit_ermitteln(startzeit_sekunden)

    print(
        f"Gestartet am: "
        f"{startzeit_ermitteln(startzeit_sekunden).strftime('%d.%m.%Y %H:%M:%S')}"
    )
    print(f"Bereits eingeschaltet: {dauer_formatieren(laufzeit_sekunden)}")


if __name__ == "__main__":
    main()
