
import psutil


def plattenplatz_ermitteln(pfad="C:/"):
    """Ermittelt und gibt den Speicherplatz des Dateisystems am Pfad aus."""
    speicher = psutil.disk_usage(pfad)
    gib = 1024**3
    print(f"Gesamtspeicher: {speicher.total / gib:.2f} GiB")
    print(f"Belegter Speicher: {speicher.used / gib:.2f} GiB")
    print(f"Freier Speicher: {speicher.free / gib:.2f} GiB")
    print(f"Auslastung: {speicher.percent}%")
    return speicher
