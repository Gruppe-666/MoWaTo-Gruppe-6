# Einstieg für Teammitglieder

Diese Anleitung bringt dich vom leeren Rechner bis zum ersten eigenen Pull
Request.

## 1. Was du installieren musst

| Programm | Wofür | Prüfen mit |
|---|---|---|
| [Git](https://git-scm.com/) | Versionsverwaltung | `git --version` |
| [Python](https://www.python.org/) 3.12 oder neuer | Programmiersprache des Projekts | `python --version` |
| Editor, z. B. [VS Code](https://code.visualstudio.com/) mit Python-Erweiterung | Code schreiben | – |
| GitHub-Konto mit Zugriff auf `Gruppe-666` | Issues, Pull Requests | – |

> Unter Windows bei der Python-Installation „Add python.exe to PATH“
> anhaken.

## 2. Projekt holen und einrichten

```bash
git clone https://github.com/Gruppe-666/MoWaTo-Gruppe-6.git
cd MoWaTo-Gruppe-6
```

Eine **virtuelle Umgebung** (venv) ist ein eigener Python-Ordner nur für dieses
Projekt. So bleiben die Pakete getrennt von anderen Projekten.

```bash
python -m venv .venv
```

Aktivieren (das musst du in jedem neuen Terminal wiederholen):

| System | Befehl |
|---|---|
| Windows (PowerShell) | `.venv\Scripts\Activate.ps1` |
| Windows (cmd) | `.venv\Scripts\activate.bat` |
| Linux / macOS | `source .venv/bin/activate` |

Danach steht `(.venv)` vorne im Terminal. Jetzt die Abhängigkeiten
installieren:

```bash
pip install -r requirements.txt
```

## 3. Prüfen, ob alles läuft

```bash
python -m pytest
```

Am Ende sollte so etwas stehen wie `64 passed` (die Zahl wächst mit jedem
neuen Test), aber kein `failed`. Wenn doch, siehe
[Häufige Probleme](#häufige-probleme).

Ein Skript ausprobieren:

```bash
python monitoring.py --help
python monitoring.py --check processes
```

Was die einzelnen Skripte tun, steht in der
[Bestandsaufnahme](Bestandsaufnahme.md).

Das Web-Frontend starten (zurzeit mit erfundenen Mock-Daten):

```bash
python -m src.frontend.app
```

Dann im Browser <http://127.0.0.1:5000> öffnen. Beenden mit `Strg+C`. Wichtig:
aus dem Hauptverzeichnis starten, sonst findet Python `src` und `alarm` nicht.

## 4. KI-Werkzeuge einrichten (optional)

Wer GitHub Copilot nutzt: Einrichtung der gemeinsamen MCP-Server und Regeln
steht in [KI-Nutzung](KI-Nutzung.md#ki-umgebung).

## 5. Deine erste Aufgabe

1. Lies [CONTRIBUTING.md](../CONTRIBUTING.md).
2. Such dir auf GitHub ein Issue aus (gut für den Anfang: Label
   `good first issue`, falls vorhanden) oder lege eines an.
3. Erstelle einen Branch, ändere etwas Kleines, schreibe einen Test.
4. Öffne einen Pull Request und bitte jemanden um ein Review.

Gute erste Aufgaben, die sich aus der
[Bestandsaufnahme](Bestandsaufnahme.md#bekannte-baustellen) ergeben:

- Einen fehlenden Test für eine bestehende Funktion schreiben.
- Einen Docstring zu einer Funktion ohne Docstring ergänzen.
- Einen Begriff im [Glossar](Glossar.md) ergänzen.

## Häufige Probleme

| Problem | Ursache und Lösung |
|---|---|
| `python` wird nicht gefunden | Unter Linux/macOS heißt es oft `python3`. Unter Windows Python neu installieren mit „Add to PATH“. |
| `ModuleNotFoundError: No module named 'psutil'` oder `'flask'` | venv ist nicht aktiviert oder `pip install -r requirements.txt` fehlt. |
| `ModuleNotFoundError: No module named 'src'` oder `'alarm'` beim Start des Frontends | Nicht aus dem Hauptverzeichnis gestartet, oder `python src/frontend/app.py` statt `python -m src.frontend.app` benutzt. |
| PowerShell: „Ausführung von Skripts ist deaktiviert“ | Einmalig `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` ausführen. |
| `BenutzerAuslesen.py` / `KerneAuslesen.py` stürzen unter Linux ab | Diese Skripte sind aktuell nur für Windows geschrieben (Pfad `C:\Logs`). Siehe [Bestandsaufnahme](Bestandsaufnahme.md). |
| `git push` wird abgelehnt | Erst `git pull` ausführen, Konflikte lösen, dann erneut pushen. Bei Unsicherheit fragen. |
