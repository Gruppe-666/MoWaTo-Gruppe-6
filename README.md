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
| [Lizenzen und Kosten](docs/Lizenzen.md) | Projektlizenz, Abhaengigkeiten und Betriebskosten |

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
└── requirements.txt    Python-Abhängigkeiten
```

Die aktuelle Aufteilung des Clients steht in
[docs/Architektur.md](docs/Architektur.md#client-paket). Einige historische
Prototypen und Kompatibilitätsaufrufe liegen weiterhin im Hauptverzeichnis.

## Lizenz

MIT-Lizenz, siehe [LICENSE](LICENSE).
