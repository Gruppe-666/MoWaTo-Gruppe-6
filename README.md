# MoWaTo – Monitoring-Projekt der Gruppe 6

[![CI](https://github.com/Gruppe-666/MoWaTo-Gruppe-6/actions/workflows/ci.yml/badge.svg)](https://github.com/Gruppe-666/MoWaTo-Gruppe-6/actions/workflows/ci.yml)

MoWaTo ist ein Ausbildungsprojekt der Gruppe 6. Langfristig soll daraus eine
Client-Server-Lösung werden: Ein Hintergrundprogramm auf mehreren Rechnern
(Windows und Linux) erfasst Messwerte wie Festplatte, CPU, RAM, Prozesse,
angemeldete Benutzer, Uptime und Temperatur. Es schickt sie an einen zentralen
Dienst, der sie speichert und in einer Web-Oberfläche anzeigt.

> **Stand:** Früher Prototyp. Es gibt Python-Skripte, die lokal Messwerte
> erfassen und bei Grenzwertüberschreitungen warnen. Backend, Datenbank,
> Frontend und Deployment sind noch geplant.

## Schnellstart

```bash
git clone https://github.com/Gruppe-666/MoWaTo-Gruppe-6.git
cd MoWaTo-Gruppe-6
python -m venv .venv
# Windows:      .venv\Scripts\activate
# Linux/macOS:  source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
```

Alle geplanten lokalen Messwerte können gemeinsam als JSON ausgegeben werden:

```bash
python src/client/mowato.py --format json
```

Für eine lesbare Terminalansicht kann `--format lesbar` verwendet werden.

Ausführliche Anleitung: [docs/Einstieg.md](docs/Einstieg.md)

## Dokumentation

| Dokument | Wofür? |
|---|---|
| [Einstieg](docs/Einstieg.md) | Rechner einrichten, Projekt starten, erste Schritte im Team |
| [Projektziel](docs/Ziel.md) | Was soll am Ende entstehen? |
| [Architektur](docs/Architektur.md) | Geplante Bausteine und Ordnerstruktur |
| [Roadmap](docs/Roadmap.md) | Meilensteine vom Prototyp bis zum Cluster |
| [Bestandsaufnahme](docs/Bestandsaufnahme.md) | Was macht welches Skript heute? Was ist noch offen? |
| [Code-Richtlinien](docs/Code-Richtlinien.md) | Wie wir Code schreiben und benennen |
| [Tests](docs/Tests.md) | Wie wir Tests schreiben und ausführen |
| [Entscheidungen](docs/entscheidungen/README.md) | Festgehaltene Architektur- und Technikentscheidungen |
| [Glossar](docs/Glossar.md) | Begriffe, die im Projekt vorkommen |
| [KI-Nutzung](docs/KI-Nutzung.md) | Wie wir KI-Assistenten sinnvoll einsetzen |
| [Mitarbeiten](CONTRIBUTING.md) | Branches, Commits, Pull Requests, Definition of Done |
| [Lizenzen und Kosten](docs/Lizenzen.md) | Projektlizenz, Abhängigkeiten und Betriebskosten |

Alle Dokumente im Überblick: [docs/README.md](docs/README.md)

## Projektstruktur (Kurzfassung)

```text
.
├── .github/            CI-Pipeline und Vorlagen für Issues und Pull Requests
├── deploy/k3s/         (geplant) Deployment im K3s-Cluster
├── docs/               Projektdokumentation
├── experimente/        Ausprobierskripte, nicht Teil des Produkts
├── src/
│   ├── client/         Lokaler Monitoring-Agent
│   ├── backend/        (geplant)
│   └── frontend/       (geplant)
├── tests/              Automatische Tests (pytest)
├── *.py                Prototyp-Skripte im Hauptverzeichnis
├── requirements.txt    Python-Abhängigkeiten
└── Vagrantfile         (geplant) VM, in der K3s für das Deployment läuft
```

Die aktuelle Aufteilung des Clients steht in
[docs/Architektur.md](docs/Architektur.md#client-paket). Einige historische
Prototypen und Startdateien liegen weiterhin im Hauptverzeichnis.

## Neue Messgröße hinzufügen

Das Alarmsystem in `alarm.py` weiß nicht, *was* gemessen wird. Es bekommt nur
einen Wert, zwei Limits und einen Text. Deshalb kann jede neue Messgröße es
ohne Änderung nutzen. Alle Änderungen passieren in `monitoring.py`.

Beispiel: RAM-Auslastung in Prozent.

1. **Messen:** Eine Funktion `ram_ermitteln()` schreiben, die den Wert mit
   `psutil` ausliest, ausgibt und zurückgibt. Vorbild:
   `prozessanzahl_ermitteln()`.
2. **Prüfen:** Eine Funktion `ram_pruefen(softlimit, hardlimit, **alarm_optionen)`
   schreiben, die den Messwert an `alarm_pruefen()` übergibt. Vorbild:
   `prozesse_pruefen()`.
3. **Parameter:** In `lese_parameter()` die Parameter `--ram-soft` und
   `--ram-hard` ergänzen und bei `--check` den Wert `"ram"` erlauben.
4. **Aufrufen:** In `main()` einen `if`-Zweig für `"ram"` ergänzen.
5. **Testen:** Tests in `tests/test_monitoring.py` schreiben. Vorbild:
   `test_prozessanzahl_ermitteln_zaehlt_pids`. Dort ersetzt `monkeypatch` die
   `psutil`-Funktion durch einen festen Wert, damit der Test auf jedem Rechner
   gleich läuft.
6. **Dokumentieren:** Die Parametertabelle in
   [docs/Bestandsaufnahme.md](docs/Bestandsaufnahme.md) ergänzen.

**Gut gelöst:** Messen und Bewerten sind getrennt. Eine neue Messung braucht
keine eigene Log- oder Mail-Logik.

**Noch umständlich:** Für jede neue Messgröße muss man `monitoring.py` an vier
Stellen ändern, und die erlaubten Werte für `--check` stehen fest im Code. Ob
sich ein Umbau lohnt, entscheidet das Team.

## Lizenz

MIT-Lizenz, siehe [LICENSE](LICENSE).
