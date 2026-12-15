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

Den Agenten ausprobieren (aus dem Hauptverzeichnis):

```bash
python mowato.py messen          # alle Messwerte lesbar anzeigen
python mowato.py messen --json   # so, wie sie ans Backend gehen
python mowato.py --help          # alle Befehle
```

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
├── mowato.py           Startdatei des Agenten
├── requirements.txt    Python-Abhängigkeiten
└── Vagrantfile         (geplant) VM, in der K3s für das Deployment läuft
```

Die aktuelle Aufteilung des Clients steht in
[docs/Architektur.md](docs/Architektur.md#client-paket). Einige historische
Prototypen und Startdateien liegen weiterhin im Hauptverzeichnis.

## Neue Messgröße hinzufügen

Das Alarmsystem in `alarm.py` weiß nicht, *was* gemessen wird. Es bekommt nur
einen Wert, zwei Limits und einen Text. Deshalb kann jede neue Messgröße es
ohne Änderung nutzen.

Beispiel: Swap-Auslastung in Prozent soll einen Alarm auslösen.

1. **Messen:** Steht der Wert schon in `src/client/messung.py`? Swap ja
   (`ram_ermitteln()`). Sonst dort eine Funktion `..._ermitteln()` schreiben
   und in `alles_messen()` aufrufen.
2. **Ans Backend:** Alle Messwerte gehen unter `details` ohnehin mit. Soll der
   Wert ein eigenes Feld werden, in `src/client/nachricht.py` ergänzen und
   mit dem Backend abstimmen ([API.md](docs/API.md)).
3. **Prüfen:** In `src/client/konfiguration.py` den Grenzwert in
   `STANDARD_GRENZWERTE` eintragen und in `src/client/pruefung.py` einen Text
   in `BESCHREIBUNGEN`. Mehr ist nicht nötig: `grenzwerte_pruefen()` geht
   automatisch über alle Grenzwerte.
4. **Testen:** Tests in `tests/test_messung.py` bzw.
   `tests/test_client_pruefung.py` schreiben. Dort ersetzt `monkeypatch` die
   `psutil`-Funktion durch einen festen Wert, damit der Test auf jedem Rechner
   gleich läuft.
5. **Dokumentieren:** [docs/Ziel.md](docs/Ziel.md#messwerte) und
   [docs/Bestandsaufnahme.md](docs/Bestandsaufnahme.md) ergänzen.

**Gut gelöst:** Messen, Prüfen und Senden sind getrennte Module. Eine neue
Messung braucht keine eigene Log-, Mail- oder Versandlogik.

## Lizenz

MIT-Lizenz, siehe [LICENSE](LICENSE).
