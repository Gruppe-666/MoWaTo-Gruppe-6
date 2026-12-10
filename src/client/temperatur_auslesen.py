"""Liest CPU- und GPU-Temperaturen mit LibreHardwareMonitor aus."""

import base64
import ctypes
import os
import shutil
import sys
import tempfile
import time

def administrator_rechte_ermitteln():
    """Prüft unter Windows, ob das Skript mit Administratorrechten läuft."""
    if os.name != "nt":
        return False
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def powershell_erhoehung_noetig():
    """Prüft, ob das Skript eine erhöhte PowerShell starten muss."""
    return os.name == "nt" and not administrator_rechte_ermitteln()


def powershell_mit_admin_starten(
    skript_datei=None,
    skript_argumente=None,
):
    """Liest die Ausgabe aus einer erhöhten PowerShell zurück."""
    powershell = shutil.which("powershell.exe")
    if powershell is None:
        raise FileNotFoundError("Windows PowerShell wurde nicht gefunden.")

    skript_datei = (
        os.path.abspath(__file__) if skript_datei is None else skript_datei
    )
    skript_argumente = (
        list(sys.argv[1:])
        if skript_argumente is None
        else list(skript_argumente)
    )
    aufruf = [sys.executable, skript_datei, *skript_argumente]
    powershell_aufruf = "& " + " ".join(
        "'" + argument.replace("'", "''") + "'"
        for argument in aufruf
    )
    datei_nr, temporaere_datei = tempfile.mkstemp(
        prefix="mowato-temperatur-",
        suffix=".tmp",
    )
    os.close(datei_nr)
    ergebnis_datei = temporaere_datei + ".bereit"
    temporaere_datei_ps = temporaere_datei.replace("'", "''")
    ergebnis_datei_ps = ergebnis_datei.replace("'", "''")
    powershell_skript = (
        f"$ausgabe = ({powershell_aufruf} 2>&1 | Out-String)\n"
        "$exitCode = $LASTEXITCODE\n"
        '$inhalt = $ausgabe + "`n__MOWATO_EXIT_CODE__=" + $exitCode\n'
        f"Set-Content -LiteralPath '{temporaere_datei_ps}' "
        "-Value $inhalt -Encoding UTF8\n"
        f"Move-Item -LiteralPath '{temporaere_datei_ps}' "
        f"-Destination '{ergebnis_datei_ps}'\n"
    )
    kodiertes_skript = base64.b64encode(
        powershell_skript.encode("utf-16le")
    ).decode("ascii")
    parameter = f"-EncodedCommand {kodiertes_skript}"
    arbeitsordner = os.path.dirname(os.path.abspath(__file__))

    try:
        ergebnis = ctypes.windll.shell32.ShellExecuteW(
            None,
            "runas",
            powershell,
            parameter,
            arbeitsordner,
            0,
        )
        if ergebnis <= 32:
            raise OSError(
                f"Die erhöhte PowerShell konnte nicht gestartet werden "
                f"(ShellExecuteW-Fehler {ergebnis})."
            )

        zeitlimit = time.monotonic() + 120
        while time.monotonic() < zeitlimit:
            if os.path.exists(ergebnis_datei):
                with open(ergebnis_datei, "r", encoding="utf-8-sig") as datei:
                    inhalt = datei.read()

                markierung = "__MOWATO_EXIT_CODE__="
                if markierung not in inhalt:
                    raise OSError("Die Ausgabe aus PowerShell ist unvollständig.")

                ausgabe, exit_code = inhalt.rsplit(markierung, 1)
                return ausgabe.rstrip(), int(exit_code.strip())

            time.sleep(0.1)

        raise TimeoutError(
            "Die erhöhte PowerShell hat innerhalb von 120 Sekunden "
            "keine Ausgabe geliefert."
        )
    finally:
        for dateipfad in (temporaere_datei, ergebnis_datei):
            if os.path.exists(dateipfad):
                try:
                    os.remove(dateipfad)
                except OSError as fehler:
                    print(
                        f"Temporäre Ausgabedatei konnte nicht entfernt "
                        f"werden: {fehler}"
                    )


def temperatur_sensoren_ermitteln(hardware_daten):
    """Liefert alle Temperaturwerte eines Geräts mit Hardware- und Sensornamen."""
    ergebnisse = []

    for hardware_name, sensordaten in hardware_daten.items():
        temperaturdaten = sensordaten.get("Temperature", {})
        for sensor_name, temperatur in temperaturdaten.items():
            if isinstance(temperatur, (int, float)):
                ergebnisse.append((hardware_name, sensor_name, temperatur))

    return ergebnisse


def temperaturen_ermitteln(computer):
    """Liest die Temperatur-Sensoren für CPU und GPU aus."""
    return {
        "CPU": temperatur_sensoren_ermitteln(computer.cpu),
        "GPU": temperatur_sensoren_ermitteln(computer.gpu),
    }


def temperaturausgabe_erstellen(temperaturen, als_administrator=False):
    """Formatiert Temperaturwerte für die Anzeige im Terminal."""
    zeilen = []
    for geraet, sensoren in temperaturen.items():
        zeilen.append(f"{geraet}:")
        if sensoren:
            for hardware_name, sensor_name, temperatur in sensoren:
                zeilen.append(
                    f"  {hardware_name} - {sensor_name}: {temperatur:.1f} C"
                )
        elif geraet == "CPU":
            if als_administrator:
                zeilen.append(
                    "  Keine CPU-Temperaturwerte erhalten, obwohl das Skript "
                    "als Administrator läuft. Prüfe, ob LibreHardwareMonitor "
                    "selbst einen CPU-Wert anzeigt."
                )
            else:
                zeilen.append(
                    "  Keine CPU-Temperaturwerte erhalten. Starte PowerShell "
                    "als Administrator."
                )
        else:
            zeilen.append(f"  Keine {geraet}-Temperaturwerte gemeldet.")

    return "\n".join(zeilen)


def main():
    """Liest CPU- und GPU-Temperaturen aus und gibt sie im Terminal aus."""
    if powershell_erhoehung_noetig():
        try:
            ausgabe, exit_code = powershell_mit_admin_starten()
        except OSError as fehler:
            print(f"PowerShell konnte nicht erhöht gestartet werden: {fehler}")
            return 1
        if ausgabe:
            print(ausgabe)
        return exit_code

    from PyLibreHardwareMonitor import Computer

    computer = Computer(IsCpuEnabled=True, IsGpuEnabled=True)
    temperaturen = temperaturen_ermitteln(computer)

    if not any(temperaturen.values()):
        print(
            "Keine CPU- oder GPU-Temperatursensoren gefunden. "
            "Prüfe, ob LibreHardwareMonitor und die nötigen Berechtigungen "
            "verfügbar sind."
        )
        return 1

    print(
        temperaturausgabe_erstellen(
            temperaturen,
            administrator_rechte_ermitteln(),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())