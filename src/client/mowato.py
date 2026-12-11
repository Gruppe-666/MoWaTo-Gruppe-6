"""Kommandozeileneinstieg fuer den lokalen MoWaTo-Agenten."""

import argparse
import json

if __package__:
    from . import json_speicher, sammler, windows_aufgabe
else:
    import json_speicher
    import sammler
    import windows_aufgabe


def lese_parameter(argumente=None):
    """Liest Kommandozeilenparameter fuer die Messwerterfassung."""
    parser = argparse.ArgumentParser(
        description="Erfasst alle geplanten lokalen MoWaTo-Messwerte.",
    )
    parser.add_argument(
        "--format",
        choices=["json", "lesbar"],
        default="json",
        help="Ausgabeformat (Standard: json)",
    )
    parser.add_argument(
        "--prozesslimit",
        type=int,
        default=5,
        help="Anzahl angezeigter CPU-/RAM-Prozesse (Standard: 5)",
    )
    parser.add_argument(
        "--json-datei",
        help="Messwerte in diese JSON-Datei schreiben",
    )
    parser.add_argument(
        "--temperatur-als-admin",
        action="store_true",
        help=(
            "Unter Windows per UAC Administratorrechte fuer die "
            "CPU-Temperatur anfordern"
        ),
    )
    parser.add_argument(
        "--install-autostart",
        action="store_true",
        help="Windows-Aufgabe fuer einen Messlauf pro Minute einrichten",
    )
    return parser.parse_args(argumente)


def lesbare_ausgabe(messwerte):
    """Formatiert Messwerte fuer eine Ausgabe im Terminal."""
    system = messwerte["system"]
    ram = system["ram"]
    prozesse = messwerte["prozesse"]
    benutzer = messwerte["angemeldete_benutzer"]
    uptime = messwerte["uptime"]
    temperatur = messwerte["temperatur"]
    zeilen = [
        f"Rechner: {system['rechnername']}",
        f"System: {system['betriebssystem']} {system['betriebssystemversion']}",
        (
            f"CPU: {system['cpu_auslastung_prozent']} %, "
            f"{system['cpu_kerne_physisch']}/{system['cpu_kerne_logisch']} Kerne"
        ),
        (
            f"RAM: {ram['auslastung_prozent']} % "
            f"({ram['verfuegbar_gib']} GiB verfuegbar)"
        ),
        f"Laufende Prozesse: {prozesse['anzahl']}",
        "Festplatten:",
    ]

    for festplatte in messwerte["festplatten"]:
        zeilen.append(
            f"  {festplatte['pfad']}: {festplatte['auslastung_prozent']} % belegt"
        )

    zeilen.append("Angemeldete Benutzer:")
    for angemeldeter_benutzer in benutzer:
        zeilen.append(
            f"  {angemeldeter_benutzer['name']} "
            f"({angemeldeter_benutzer['terminal']}, "
            f"{angemeldeter_benutzer['host']})"
        )
    if not benutzer:
        zeilen.append("  Keine Benutzer angemeldet.")

    zeilen.append(f"Uptime: {uptime['laufzeit_sekunden']} Sekunden")
    zeilen.append(f"Temperaturen: {temperatur['status']}")
    for temperaturwert in temperatur["werte"]:
        zeilen.append(
            f"  {temperaturwert['geraet']} - {temperaturwert['sensor']}: "
            f"{temperaturwert['temperatur_celsius']} C"
        )
    return "\n".join(zeilen)


def main(argumente=None):
    """Erfasst Messwerte und gibt sie im gewaehlten Format aus."""
    parameter = lese_parameter(argumente)
    if parameter.prozesslimit < 1:
        raise ValueError("Das Prozesslimit muss mindestens 1 sein.")

    if parameter.install_autostart:
        json_datei = parameter.json_datei or str(
            json_speicher.json_datei_standard()
        )
        return windows_aufgabe.autostart_einrichten(
            __file__,
            json_datei,
            parameter.prozesslimit,
        )

    messwerte = sammler.alle_messwerte_ermitteln(
        parameter.prozesslimit,
        temperatur_als_admin=parameter.temperatur_als_admin,
    )
    if parameter.json_datei is not None:
        json_speicher.messwerte_json_schreiben(
            messwerte,
            parameter.json_datei,
        )
        return 0

    if parameter.format == "json":
        print(json.dumps(messwerte, ensure_ascii=False, indent=2))
    else:
        print(lesbare_ausgabe(messwerte))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
