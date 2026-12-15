"""Modul temperatur: liest Temperatursensoren unter Linux und Windows.

Linux:   psutil.sensors_temperatures() liefert die Werte direkt.
Windows: psutil kann das nicht. Wir nutzen das Paket PyLibreHardwareMonitor
         (steht in requirements.txt). Ohne Administratorrechte liefert
         Windows meist keine CPU-Temperatur. Dann ist cpu_grad None.
"""

import os

import psutil

# Sensorgruppen unter Linux, die zur CPU gehören:
# coretemp (Intel), k10temp und zenpower (AMD), cpu_thermal (Raspberry Pi).
CPU_SENSORGRUPPEN = {"coretemp", "k10temp", "zenpower", "cpu_thermal"}

HINWEIS_WINDOWS = (
    "Ohne Administratorrechte liefert Windows meist keine CPU-Temperatur."
)


def temperaturen_linux():
    """Liest alle Temperatursensoren über psutil (nur Linux)."""
    # Unter Windows gibt es sensors_temperatures gar nicht.
    sensor_funktion = getattr(psutil, "sensors_temperatures", None)
    if sensor_funktion is None:
        return []

    werte = []
    for gruppe, sensoren in sensor_funktion().items():
        for sensor in sensoren:
            # Manche Sensoren melden 0 oder nichts, wenn sie nicht belegt sind.
            if sensor.current is None or sensor.current <= 0:
                continue
            werte.append({
                "geraet": "CPU" if gruppe in CPU_SENSORGRUPPEN else gruppe,
                "sensor": sensor.label or gruppe,
                "grad": round(sensor.current, 1),
            })
    return werte


def temperaturen_windows():
    """Liest CPU- und GPU-Temperaturen über LibreHardwareMonitor (nur Windows)."""
    # Import erst hier, weil das Paket nur unter Windows installiert ist.
    from PyLibreHardwareMonitor import Computer

    rechner = Computer(IsCpuEnabled=True, IsGpuEnabled=True)
    werte = []
    for geraet, hardware_liste in (("CPU", rechner.cpu), ("GPU", rechner.gpu)):
        for hardware_name, sensordaten in hardware_liste.items():
            for sensor, grad in sensordaten.get("Temperature", {}).items():
                # "Distance to TjMax" ist ein Abstand zur Höchsttemperatur,
                # keine Temperatur, obwohl LibreHardwareMonitor ihn so einordnet.
                if "distance" in sensor.lower():
                    continue
                if isinstance(grad, (int, float)) and grad > 0:
                    werte.append({
                        "geraet": geraet,
                        "sensor": f"{hardware_name} - {sensor}",
                        "grad": round(grad, 1),
                    })
    return werte


def hoechste_cpu_temperatur(werte):
    """Gibt den höchsten CPU-Wert zurück oder None, wenn es keinen gibt."""
    cpu_werte = [wert["grad"] for wert in werte if wert["geraet"] == "CPU"]
    if not cpu_werte:
        return None
    return max(cpu_werte)


def temperatur_ermitteln(betriebssystem=None):
    """Erfasst alle Temperaturen und den höchsten CPU-Wert.

    Fehlt ein Sensor oder ein Paket, gibt es keinen Absturz: cpu_grad ist
    dann None, und unter hinweis steht der Grund.
    """
    if betriebssystem is None:
        betriebssystem = os.name

    hinweis = None
    try:
        if betriebssystem == "nt":
            werte = temperaturen_windows()
        else:
            werte = temperaturen_linux()
    except Exception as fehler:  # noqa: BLE001 (Begründung im Kommentar)
        # Ausnahmsweise fangen wir jeden Fehler ab: LibreHardwareMonitor läuft
        # über .NET, und dessen Fehler sind keine OSError. Die Temperatur ist
        # optional; ein kaputter Sensor darf nicht den ganzen Lauf stoppen.
        werte = []
        hinweis = f"Temperaturmessung fehlgeschlagen: {fehler}"

    cpu_grad = hoechste_cpu_temperatur(werte)
    if cpu_grad is None and hinweis is None:
        if betriebssystem == "nt":
            hinweis = HINWEIS_WINDOWS
        else:
            hinweis = "Der Rechner meldet keine CPU-Temperatur."

    return {"cpu_grad": cpu_grad, "werte": werte, "hinweis": hinweis}
