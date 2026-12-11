"""Erfasst Temperaturwerte ueber psutil oder LibreHardwareMonitor."""

import argparse
import json
import os

import psutil

if __package__:
    from . import windows_aufgabe
else:
    import windows_aufgabe


def temperatur_sensor_ist_relevant(sensor_name):
    """Prueft, ob ein Sensor ein Core- oder Hotspot-Wert ist."""
    name = sensor_name.casefold().replace(" ", "")
    return "core" in name or "hotspot" in name


def temperatur_sensoren_ermitteln(hardware_daten):
    """Liefert Temperaturwerte eines Geraets mit Hardware- und Sensornamen."""
    ergebnisse = []
    for hardware_name, sensordaten in hardware_daten.items():
        temperaturdaten = sensordaten.get("Temperature", {})
        for sensor_name, temperatur in temperaturdaten.items():
            if (
                isinstance(temperatur, (int, float))
                and temperatur_sensor_ist_relevant(sensor_name)
            ):
                ergebnisse.append((hardware_name, sensor_name, temperatur))
    return ergebnisse


def temperaturen_ermitteln(computer):
    """Liest Core- und Hotspot-Sensoren von CPU und GPU aus."""
    return {
        "CPU": temperatur_sensoren_ermitteln(computer.cpu),
        "GPU": temperatur_sensoren_ermitteln(computer.gpu),
    }


def _temperaturdaten_fuer_windows():
    """Ermittelt Temperaturwerte mit LibreHardwareMonitor unter Windows.

    Das Paket steht in requirements.txt. Fehlt es, meldet der Import einen
    ImportError, den temperaturwerte_ermitteln() als "nicht_verfuegbar" meldet.
    """
    from PyLibreHardwareMonitor import Computer

    rechner = Computer(IsCpuEnabled=True, IsGpuEnabled=True)
    ergebnisse = []
    for geraet, sensoren in temperaturen_ermitteln(rechner).items():
        for hardware, sensorname, temperatur in sensoren:
            ergebnisse.append({
                "geraet": geraet,
                "hardware": hardware,
                "sensor": sensorname,
                "temperatur_celsius": temperatur,
            })
    return ergebnisse


def _temperaturdaten_fuer_psutil():
    """Ermittelt verfuegbare Temperaturwerte ueber psutil."""
    try:
        sensorgruppen = psutil.sensors_temperatures()
    except (AttributeError, NotImplementedError):
        sensorgruppen = {}

    ergebnisse = []
    for geraet, sensoren in sensorgruppen.items():
        for messwert in sensoren:
            sensorname = messwert.label or geraet
            if (
                messwert.current is not None
                and temperatur_sensor_ist_relevant(sensorname)
            ):
                ergebnisse.append({
                    "geraet": geraet,
                    "sensor": sensorname,
                    "temperatur_celsius": messwert.current,
                })
    return ergebnisse


HINWEIS_OHNE_ADMIN = (
    "Ohne Administratorrechte liefert Windows meist keine CPU-Temperatur. "
    "Mit --temperatur-als-admin erneut starten."
)


def temperaturwerte_ermitteln(als_admin=False):
    """Erfasst Temperaturwerte.

    Unter Windows fehlen ohne Administratorrechte meist die CPU-Werte. Nur wenn
    als_admin=True ist, wird per UAC nachgefragt und erhoeht gemessen. So
    erscheint nicht bei jedem normalen Messlauf eine UAC-Abfrage.
    """
    erhoehung_noetig = (
        os.name == "nt" and windows_aufgabe.powershell_erhoehung_noetig()
    )
    if erhoehung_noetig and als_admin:
        try:
            ausgabe, exit_code = windows_aufgabe.powershell_mit_admin_starten(
                __file__,
                ["--json"],
            )
            if exit_code != 0:
                raise OSError(
                    "Erhoehte Temperaturmessung endete mit Code "
                    f"{exit_code}: {ausgabe}"
                )
            return json.loads(ausgabe)
        except (OSError, TimeoutError, json.JSONDecodeError) as fehler:
            return {
                "status": "nicht_verfuegbar",
                "werte": [],
                "hinweis": f"Erhoehte Temperaturmessung fehlgeschlagen: {fehler}",
            }

    try:
        if os.name == "nt":
            werte = _temperaturdaten_fuer_windows()
        else:
            werte = _temperaturdaten_fuer_psutil()
    except (ImportError, OSError) as fehler:
        return {
            "status": "nicht_verfuegbar",
            "werte": [],
            "hinweis": f"Temperaturmessung fehlgeschlagen: {fehler}",
        }

    if werte:
        ergebnis = {"status": "verfuegbar", "werte": werte}
    else:
        ergebnis = {
            "status": "nicht_verfuegbar",
            "werte": [],
            "hinweis": "Keine Core- oder Hotspot-Temperatursensoren gemeldet.",
        }
    if erhoehung_noetig:
        ergebnis["hinweis"] = HINWEIS_OHNE_ADMIN
    return ergebnis


def temperaturausgabe_erstellen(temperaturen, als_administrator=False):
    """Formatiert Temperaturwerte fuer die Anzeige im Terminal."""
    zeilen = []
    for geraet, sensoren in temperaturen.items():
        zeilen.append(f"{geraet}:")
        if sensoren:
            for hardware_name, sensor_name, temperatur in sensoren:
                zeilen.append(
                    f"  {hardware_name} - {sensor_name}: {temperatur:.1f} C"
                )
        elif geraet == "CPU":
            hinweis = (
                "obwohl das Skript als Administrator läuft. Prüfe, ob "
                "LibreHardwareMonitor selbst einen CPU-Wert anzeigt."
                if als_administrator
                else "Mit --als-admin erneut starten."
            )
            zeilen.append(f"  Keine CPU-Temperaturwerte erhalten. {hinweis}")
        else:
            zeilen.append(f"  Keine {geraet}-Temperaturwerte gemeldet.")
    return "\n".join(zeilen)


def _temperaturdaten_fuer_ausgabe(messwerte):
    """Gruppiert normalisierte Temperaturwerte fuer die Terminalausgabe."""
    ergebnis = {"CPU": [], "GPU": []}
    for wert in messwerte["werte"]:
        geraet = wert["geraet"]
        if geraet in ergebnis:
            ergebnis[geraet].append((
                wert.get("hardware", geraet),
                wert["sensor"],
                wert["temperatur_celsius"],
            ))
    return ergebnis


def main(argumente=None):
    """Gibt Temperaturdaten als JSON oder lesbaren Text aus."""
    parser = argparse.ArgumentParser(
        description="Liest Core- und Hotspot-Temperaturen von CPU und GPU.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Temperaturdaten als JSON ausgeben",
    )
    parser.add_argument(
        "--als-admin",
        action="store_true",
        help="Unter Windows per UAC Administratorrechte anfordern (fuer CPU-Werte)",
    )
    parameter = parser.parse_args(argumente)
    messwerte = temperaturwerte_ermitteln(als_admin=parameter.als_admin)

    if parameter.json:
        print(json.dumps(messwerte, ensure_ascii=False))
    elif messwerte["werte"]:
        print(temperaturausgabe_erstellen(
            _temperaturdaten_fuer_ausgabe(messwerte),
            windows_aufgabe.administrator_rechte_ermitteln(),
        ))
    else:
        print(messwerte.get(
            "hinweis",
            "Keine CPU- oder GPU-Temperatursensoren gefunden.",
        ))
    return 0 if messwerte["werte"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
