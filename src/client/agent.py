"""Modul agent: Kommandozeile des MoWaTo-Agenten. Steuert alle anderen Module.

Aufruf aus dem Hauptverzeichnis des Repositorys:

    python mowato.py messen                # einmal messen und anzeigen
    python mowato.py messen --json         # so, wie es ans Backend geht
    python mowato.py lauf                  # messen, prüfen, senden
    python mowato.py lauf --intervall 60   # jede Minute, bis Strg+C
    python mowato.py konfiguration         # config.json anlegen und anzeigen
    python mowato.py autostart einrichten  # jede Minute im Hintergrund
    python mowato.py autostart entfernen

Ein Lauf hat fünf Schritte:

    messung.alles_messen()          alle Messwerte erfassen
    nachricht.nachricht_bauen()     ins Format der API bringen
    speicher.json_atomar_schreiben  letzte Messung als messwerte.json ablegen
    pruefung.grenzwerte_pruefen()   Soft-/Hardlimit prüfen (Log, Mail)
    versand.messung_zustellen()     ans Backend senden oder puffern
"""

import argparse
import json
import logging
import sys
import time
from pathlib import Path

from src.client import (
    ausgabe,
    autostart,
    konfiguration,
    messung,
    nachricht,
    pfade,
    pruefung,
    speicher,
    versand,
)

logger = logging.getLogger(__name__)


def pfade_bauen(datenordner):
    """Gibt alle Dateien und Ordner zurück, die der Agent im Datenordner nutzt."""
    datenordner = Path(datenordner)
    return {
        "konfiguration": datenordner / "config.json",
        "messwerte": datenordner / "messwerte.json",
        "puffer": datenordner / "puffer",
        "logordner": datenordner / "logs",
        "agent_log": datenordner / "logs" / "agent.log",
        "alarm_log": datenordner / "logs" / "alarm.log",
    }


def logging_einrichten(logdatei):
    """Leitet Logmeldungen in die Logdatei und ins Terminal um."""
    logdatei = Path(logdatei)
    logdatei.parent.mkdir(parents=True, exist_ok=True)
    format_ = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")

    handler = [logging.FileHandler(logdatei, encoding="utf-8")]
    # Unter pythonw.exe (Windows-Aufgabe) gibt es kein Terminal: stderr ist None.
    if sys.stderr is not None:
        handler.append(logging.StreamHandler())

    wurzel = logging.getLogger()
    wurzel.setLevel(logging.INFO)
    for eintrag in handler:
        eintrag.setFormatter(format_)
        wurzel.addHandler(eintrag)
    return handler


def logging_beenden(handler):
    """Entfernt die Handler wieder und schließt die Logdatei."""
    wurzel = logging.getLogger()
    for eintrag in handler:
        wurzel.removeHandler(eintrag)
        eintrag.close()


def ein_lauf(einstellungen, pfade_agent,
             messen=messung.alles_messen, sender=versand.messung_senden):
    """Misst einmal, prüft die Grenzwerte und sendet. Gibt das Versandergebnis zurück."""
    # alarm.py schreibt in alarm.log, legt den Ordner aber nicht selbst an.
    pfade_agent["logordner"].mkdir(parents=True, exist_ok=True)
    messwerte = messen(prozesslimit=einstellungen["prozesslimit"])
    client_id = konfiguration.client_id_ermitteln(einstellungen)
    neue_nachricht = nachricht.nachricht_bauen(messwerte, client_id)

    speicher.json_atomar_schreiben(neue_nachricht, pfade_agent["messwerte"])
    pruefung.grenzwerte_pruefen(
        neue_nachricht,
        einstellungen["grenzwerte"],
        pfade_agent["alarm_log"],
        mail_einstellungen=einstellungen["mail"],
    )
    return versand.messung_zustellen(
        neue_nachricht,
        einstellungen["backend_url"],
        einstellungen["client_schluessel"],
        pfade_agent["puffer"],
        sender,
    )


def laeufe_ausfuehren(einstellungen, pfade_agent, intervall=None, durchlaeufe=None,
                      messen=messung.alles_messen, sender=versand.messung_senden):
    """Führt einen Lauf oder (mit intervall) mehrere Läufe aus. Gibt den Exit-Code zurück.

    Exit-Code 0: Messung gesendet. 1: gepuffert oder abgelehnt. 2: Fehler.
    Ohne intervall ist das genau ein Lauf, so wie ihn der Aufgabenplaner
    jede Minute startet. Der Exit-Code zeigt dort, ob der Lauf geklappt hat.
    """
    exit_code = 0
    nummer = 0
    while True:
        nummer += 1
        try:
            ergebnis = ein_lauf(einstellungen, pfade_agent, messen, sender)
            exit_code = 0 if ergebnis == versand.GESENDET else 1
        except Exception:
            # Ausnahmsweise fangen wir hier jeden Fehler ab: Im Hintergrund
            # sieht niemand das Terminal. Nur so landet der Fehler mit
            # vollständigem Traceback in agent.log.
            logger.exception("Lauf %s fehlgeschlagen.", nummer)
            exit_code = 2

        if intervall is None:
            return exit_code
        if durchlaeufe is not None and nummer >= durchlaeufe:
            return exit_code
        time.sleep(intervall)


def parameter_lesen(argumente=None):
    """Definiert die Kommandozeilenparameter (Hilfe mit -h)."""
    parser = argparse.ArgumentParser(
        prog="mowato.py",
        description="MoWaTo-Agent: misst den Rechner und meldet ans Backend.")
    parser.add_argument(
        "--datenordner", type=Path, default=pfade.datenordner_standard(),
        help="Ordner für config.json, Logs und Puffer "
             "(Standard: %(default)s)")
    befehle = parser.add_subparsers(dest="befehl", required=True)

    messen = befehle.add_parser("messen", help="einmal messen und anzeigen")
    messen.add_argument("--json", action="store_true",
                        help="als JSON ausgeben, so wie es ans Backend geht")

    lauf = befehle.add_parser("lauf", help="messen, prüfen und ans Backend senden")
    lauf.add_argument("--backend-url", help="überschreibt backend_url aus config.json")
    lauf.add_argument("--intervall", type=int,
                      help="alle N Sekunden wiederholen, bis Strg+C")
    lauf.add_argument("--durchlaeufe", type=int,
                      help="nach N Läufen aufhören (nur mit --intervall)")

    befehle.add_parser("konfiguration", help="config.json anlegen und anzeigen")

    start = befehle.add_parser("autostart", help="Lauf jede Minute im Hintergrund")
    start.add_argument("aktion", choices=["einrichten", "entfernen"])

    parameter = parser.parse_args(argumente)
    if parameter.befehl == "lauf":
        if parameter.intervall is not None and parameter.intervall < 1:
            parser.error("--intervall muss mindestens 1 sein.")
        if parameter.durchlaeufe is not None:
            if parameter.durchlaeufe < 1:
                parser.error("--durchlaeufe muss mindestens 1 sein.")
            if parameter.intervall is None:
                parser.error("--durchlaeufe geht nur zusammen mit --intervall.")
    return parameter


def main(argumente=None):
    """Startet den gewählten Befehl und gibt den Exit-Code zurück."""
    parameter = parameter_lesen(argumente)
    pfade_agent = pfade_bauen(parameter.datenordner)

    if parameter.befehl == "autostart":
        if parameter.aktion == "einrichten":
            print(autostart.autostart_einrichten())
        else:
            print(autostart.autostart_entfernen())
        return 0

    if parameter.befehl == "konfiguration":
        if konfiguration.beispiel_konfiguration_schreiben(pfade_agent["konfiguration"]):
            print(f"Neu angelegt: {pfade_agent['konfiguration']}")
        else:
            print(f"Vorhanden: {pfade_agent['konfiguration']}")
        print(pfade_agent["konfiguration"].read_text(encoding="utf-8"))
        return 0

    if parameter.befehl == "messen":
        einstellungen = konfiguration.konfiguration_laden(pfade_agent["konfiguration"])
        messwerte = messung.alles_messen(prozesslimit=einstellungen["prozesslimit"])
        if parameter.json:
            client_id = konfiguration.client_id_ermitteln(einstellungen)
            neue_nachricht = nachricht.nachricht_bauen(messwerte, client_id)
            print(json.dumps(neue_nachricht, ensure_ascii=False, indent=2))
        else:
            print(ausgabe.lesbar_formatieren(messwerte))
        return 0

    # parameter.befehl == "lauf"
    # Logging zuerst, damit auch ein Fehler in config.json in agent.log landet.
    handler = logging_einrichten(pfade_agent["agent_log"])
    try:
        try:
            einstellungen = konfiguration.konfiguration_laden(
                pfade_agent["konfiguration"])
        except (ValueError, TypeError) as fehler:
            logger.error("Fehler in der Konfiguration: %s", fehler)
            return 2
        if parameter.backend_url:
            einstellungen["backend_url"] = parameter.backend_url
        return laeufe_ausfuehren(
            einstellungen, pfade_agent, parameter.intervall, parameter.durchlaeufe)
    except KeyboardInterrupt:
        logger.info("Agent mit Strg+C beendet.")
        return 0
    finally:
        logging_beenden(handler)


if __name__ == "__main__":
    raise SystemExit(main())
