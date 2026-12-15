"""Startet MoWaTo komplett auf dem eigenen Rechner: python lokal_starten.py

Gestartet werden vier Teile, jeder als eigenes Programm (Prozess):

    PostgreSQL   im Docker-Container mowato-lokal-db, Port 55433
    Backend      python -m src.backend.app, Port 5001
    Frontend     python -m src.frontend.app, Port 5000 (fragt das Backend)
    Agent        python mowato.py lauf --intervall 10 (misst diesen Rechner)

Alle Ausgaben erscheinen in diesem einen Terminal, mit dem Namen des Teils
davor, z. B. "[backend] ...". Strg+C beendet alles und stoppt den Container.
Die Messungen bleiben im Docker-Volume mowato-lokal-daten erhalten.

Ohne Docker, nur das Frontend mit Mock-Daten:

    python lokal_starten.py --nur-mock

Diese Datei liegt im Hauptverzeichnis, weil sie wie mowato.py eine Startdatei
ist. Nur zum Ausprobieren gedacht, nicht für den Betrieb (dafür: K3s, siehe
docs/Deployment.md).
"""

import argparse
import json
import os
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

HAUPTORDNER = Path(__file__).resolve().parent
# Datenordner des Agenten für den lokalen Lauf. Getrennt vom normalen
# Datenordner, damit config.json, Logs und Puffer des echten Agenten
# unberührt bleiben. Steht in .gitignore.
AGENT_ORDNER = HAUPTORDNER / ".lokal" / "agent"

CONTAINER = "mowato-lokal-db"
VOLUME = "mowato-lokal-daten"
DATENBANK_PORT = 55433  # 55432 nutzt die Test-Datenbank (docs/Tests.md)
DATENBANK_BENUTZER = "mowato"
DATENBANK_NAME = "mowato"
# Absichtlich ein fester, offensichtlicher Wert: Die Datenbank hört nur auf
# 127.0.0.1 und enthält nur Messwerte dieses Rechners. Ein echtes Passwort
# gehört nie in den Code.
DATENBANK_PASSWORT = "nur-lokal-zum-testen"

BACKEND_PORT = 5001
FRONTEND_PORT = 5000
STANDARD_INTERVALL = 10


def erzeuge_schluessel():
    """Gibt einen zufälligen Schlüssel mit 32 Zeichen zurück.

    Das Backend verlangt mindestens 16 Zeichen. Weil der Schlüssel bei jedem
    Start neu entsteht, steht er nirgends im Code oder im Repository.
    """
    return secrets.token_hex(16)


def datenbank_url():
    """Gibt die Adresse der lokalen Datenbank im Format für psycopg zurück."""
    return (f"postgresql://{DATENBANK_BENUTZER}:{DATENBANK_PASSWORT}"
            f"@127.0.0.1:{DATENBANK_PORT}/{DATENBANK_NAME}")


def backend_umgebung(basis, client_schluessel, lese_schluessel):
    """Gibt die Umgebungsvariablen für das Backend zurück.

    basis ist im Betrieb os.environ, im Test ein normales dict. Wir ändern
    basis nicht, sondern arbeiten auf einer Kopie.
    """
    umgebung = dict(basis)
    umgebung.update({
        "MOWATO_DATENBANK_URL": datenbank_url(),
        "MOWATO_CLIENT_SCHLUESSEL": client_schluessel,
        "MOWATO_LESE_SCHLUESSEL": lese_schluessel,
        # Backend und Frontend lesen beide MOWATO_HOST und MOWATO_PORT.
        # Deshalb setzen wir sie für jeden Prozess ausdrücklich, sonst
        # würden beide denselben Port aus dem Terminal übernehmen.
        "MOWATO_HOST": "127.0.0.1",
        "MOWATO_PORT": str(BACKEND_PORT),
        # Ausgaben sofort weitergeben statt zu sammeln (siehe leite_weiter).
        "PYTHONUNBUFFERED": "1",
    })
    return umgebung


def frontend_umgebung(basis, lese_schluessel, nur_mock):
    """Gibt die Umgebungsvariablen für das Frontend zurück."""
    umgebung = dict(basis)
    umgebung.update({
        "MOWATO_HOST": "127.0.0.1",
        "MOWATO_PORT": str(FRONTEND_PORT),
        "PYTHONUNBUFFERED": "1",
    })
    if nur_mock:
        umgebung["MOWATO_DATENQUELLE"] = "mock"
    else:
        umgebung.update({
            "MOWATO_DATENQUELLE": "api",
            "MOWATO_BACKEND_URL": f"http://127.0.0.1:{BACKEND_PORT}",
            "MOWATO_LESE_SCHLUESSEL": lese_schluessel,
        })
    return umgebung


def agent_konfiguration_schreiben(ordner, client_schluessel):
    """Schreibt config.json für den lokalen Agenten und gibt den Pfad zurück.

    Eine vorhandene Datei wird nicht ersetzt, sondern ergänzt: Eigene
    Einträge wie "grenzwerte" bleiben erhalten. Nur backend_url und
    client_schluessel werden jedes Mal neu gesetzt.
    """
    ordner = Path(ordner)
    ordner.mkdir(parents=True, exist_ok=True)
    datei = ordner / "config.json"

    einstellungen = {}
    if datei.exists():
        einstellungen = json.loads(datei.read_text(encoding="utf-8"))
    einstellungen["backend_url"] = f"http://127.0.0.1:{BACKEND_PORT}"
    einstellungen["client_schluessel"] = client_schluessel

    datei.write_text(json.dumps(einstellungen, ensure_ascii=False, indent=2),
                     encoding="utf-8")
    return datei


def befehl_ausfuehren(befehl):
    """Führt einen kurzen Befehl aus und gibt True zurück, wenn er klappt."""
    # check=False: Ein Fehlschlag ist hier keine Ausnahme, wir prüfen
    # stattdessen den Exit-Code selbst.
    ergebnis = subprocess.run(befehl, check=False, capture_output=True,
                              text=True)
    return ergebnis.returncode == 0


def docker_laeuft():
    """Gibt True zurück, wenn Docker installiert ist und antwortet."""
    try:
        return befehl_ausfuehren(["docker", "info"])
    except FileNotFoundError:
        # Der Befehl docker existiert gar nicht.
        return False


def datenbank_starten():
    """Startet den PostgreSQL-Container im Hintergrund."""
    # Ein Rest vom letzten Mal (z. B. nach einem Absturz) würde den Namen
    # blockieren. Fehlt er, schlägt der Befehl fehl, und das ist in Ordnung.
    befehl_ausfuehren(["docker", "rm", "-f", CONTAINER])
    subprocess.run([
        "docker", "run", "-d", "--rm",
        "--name", CONTAINER,
        "-e", f"POSTGRES_USER={DATENBANK_BENUTZER}",
        "-e", f"POSTGRES_PASSWORD={DATENBANK_PASSWORT}",
        "-e", f"POSTGRES_DB={DATENBANK_NAME}",
        # Das Volume überlebt --rm: Die Messungen sind beim nächsten Start
        # noch da. Löschen mit: docker volume rm mowato-lokal-daten
        "-v", f"{VOLUME}:/var/lib/postgresql/data",
        # Nur auf 127.0.0.1, damit niemand im Netz die Datenbank erreicht.
        "-p", f"127.0.0.1:{DATENBANK_PORT}:5432",
        "postgres:17",
    ], check=True, capture_output=True)


def warte_auf_datenbank(sekunden=60):
    """Wartet, bis PostgreSQL Verbindungen annimmt. Gibt True oder False zurück."""
    # -h 127.0.0.1 ist wichtig: Beim ersten Start richtet PostgreSQL sich
    # mit einem Zwischen-Server ein, der nur intern erreichbar ist. Erst der
    # richtige Server hört auf TCP.
    befehl = ["docker", "exec", CONTAINER, "pg_isready", "-h", "127.0.0.1",
              "-U", DATENBANK_BENUTZER, "-d", DATENBANK_NAME]
    ende = time.monotonic() + sekunden
    while time.monotonic() < ende:
        if befehl_ausfuehren(befehl):
            return True
        time.sleep(1)
    return False


def datenbank_stoppen():
    """Stoppt den Container. Wegen --rm wird er dabei gelöscht, das Volume nicht."""
    befehl_ausfuehren(["docker", "stop", CONTAINER])


def warte_auf_adresse(url, sekunden=30):
    """Wartet, bis die Adresse mit 200 antwortet. Gibt True oder False zurück."""
    ende = time.monotonic() + sekunden
    while time.monotonic() < ende:
        try:
            with urllib.request.urlopen(url, timeout=2) as antwort:
                if antwort.status == 200:
                    return True
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            pass  # Server noch nicht bereit, gleich noch einmal versuchen.
        time.sleep(0.5)
    return False


def leite_weiter(name, prozess):
    """Gibt jede Zeile des Prozesses mit seinem Namen davor aus."""
    for zeile in prozess.stdout:
        print(f"[{name}] {zeile.rstrip()}", flush=True)


def starte_prozess(name, befehl, umgebung):
    """Startet einen Teil als eigenen Prozess und gibt ihn zurück."""
    prozess = subprocess.Popen(
        befehl,
        cwd=HAUPTORDNER,
        env=umgebung,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,  # Fehler in dieselbe Ausgabe
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    # Ein eigener Thread je Prozess liest dessen Ausgabe. So blockiert ein
    # stiller Prozess nicht die Ausgabe der anderen. daemon=True: Der Thread
    # hält das Programm am Ende nicht auf.
    threading.Thread(target=leite_weiter, args=(name, prozess),
                     daemon=True).start()
    return prozess


def alle_beenden(prozesse):
    """Beendet alle noch laufenden Prozesse, notfalls mit Gewalt."""
    for prozess in prozesse.values():
        if prozess.poll() is None:
            prozess.terminate()
    for name, prozess in prozesse.items():
        try:
            prozess.wait(timeout=10)
        except subprocess.TimeoutExpired:
            print(f"{name} reagiert nicht, wird hart beendet.", flush=True)
            prozess.kill()


def warte_bis_einer_endet(prozesse):
    """Wartet, bis Strg+C kommt oder ein Prozess von selbst aufhört."""
    while True:
        for name, prozess in prozesse.items():
            if prozess.poll() is not None:
                print(f"\n{name} wurde beendet (Exit-Code {prozess.returncode}). "
                      "Alles wird gestoppt.", flush=True)
                return
        time.sleep(0.5)


def parameter_lesen(argumente=None):
    """Definiert die Kommandozeilenparameter (Hilfe mit -h)."""
    parser = argparse.ArgumentParser(
        prog="lokal_starten.py",
        description="Startet Datenbank, Backend, Frontend und Agent lokal.")
    parser.add_argument(
        "--nur-mock", action="store_true",
        help="nur das Frontend mit Mock-Daten starten (ohne Docker)")
    parser.add_argument(
        "--intervall", type=int, default=STANDARD_INTERVALL,
        help="Sekunden zwischen zwei Messungen des Agenten "
             "(Standard: %(default)s)")
    parameter = parser.parse_args(argumente)
    if parameter.intervall < 1:
        parser.error("--intervall muss mindestens 1 sein.")
    return parameter


def starte_alles(parameter, prozesse):
    """Startet die Teile nacheinander und trägt sie in prozesse ein.

    prozesse ist ein dict Name -> Prozess, das main() übergibt. So kennt
    main() auch dann alle gestarteten Prozesse, wenn ein späterer Teil nicht
    hochkommt, und kann sie beenden. Gibt True zurück, wenn alles läuft.
    """
    # sys.executable ist das Python, mit dem dieses Skript läuft, also auch
    # das aus der aktivierten venv.
    python = sys.executable

    if parameter.nur_mock:
        prozesse["frontend"] = starte_prozess(
            "frontend", [python, "-m", "src.frontend.app"],
            frontend_umgebung(os.environ, "", nur_mock=True))
        return True

    print("Starte PostgreSQL im Docker-Container ...", flush=True)
    datenbank_starten()
    if not warte_auf_datenbank():
        print("PostgreSQL antwortet nicht. Prüfen mit: docker logs "
              f"{CONTAINER}", flush=True)
        return False

    client_schluessel = erzeuge_schluessel()
    lese_schluessel = erzeuge_schluessel()

    prozesse["backend"] = starte_prozess(
        "backend", [python, "-m", "src.backend.app"],
        backend_umgebung(os.environ, client_schluessel, lese_schluessel))
    # Erst wenn das Backend antwortet, starten Frontend und Agent. Sonst
    # würde der Agent die erste Messung nur puffern.
    if not warte_auf_adresse(f"http://127.0.0.1:{BACKEND_PORT}/status"):
        print("Das Backend antwortet nicht, siehe Meldungen oben.", flush=True)
        return False

    prozesse["frontend"] = starte_prozess(
        "frontend", [python, "-m", "src.frontend.app"],
        frontend_umgebung(os.environ, lese_schluessel, nur_mock=False))

    agent_konfiguration_schreiben(AGENT_ORDNER, client_schluessel)
    prozesse["agent"] = starte_prozess(
        "agent", [python, "mowato.py", "--datenordner", str(AGENT_ORDNER),
                  "lauf", "--intervall", str(parameter.intervall)],
        dict(os.environ, PYTHONUNBUFFERED="1"))
    return True


def main(argumente=None):
    """Startet alles, wartet auf Strg+C und räumt danach auf."""
    parameter = parameter_lesen(argumente)

    if not parameter.nur_mock and not docker_laeuft():
        print("Docker ist nicht installiert oder läuft nicht. Docker starten "
              "oder nur das Frontend mit Mock-Daten starten:\n"
              "    python lokal_starten.py --nur-mock")
        return 1

    prozesse = {}
    try:
        if not starte_alles(parameter, prozesse):
            return 1
        if warte_auf_adresse(f"http://127.0.0.1:{FRONTEND_PORT}/"):
            print(f"\nMoWaTo läuft: http://127.0.0.1:{FRONTEND_PORT}  "
                  "(Beenden mit Strg+C)\n", flush=True)
        warte_bis_einer_endet(prozesse)
        return 0
    except KeyboardInterrupt:
        print("\nStrg+C: Alles wird gestoppt ...", flush=True)
        return 0
    finally:
        # finally läuft immer, auch nach Strg+C oder einem Fehler. So bleibt
        # kein Prozess und kein Container übrig.
        alle_beenden(prozesse)
        if not parameter.nur_mock:
            datenbank_stoppen()
        print("Gestoppt.", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
