# Architektur und Projektstruktur

## Zielarchitektur

Die folgende Architektur ist ein Vorschlag für die geplante Lösung. Sie ist
erst teilweise implementiert. Frontend und Backend werden mit Flask gebaut
([Entscheidung 0002](entscheidungen/0002-frontend-technologie.md),
[0004](entscheidungen/0004-backend-technologie.md)). Die Messwerte liegen in
PostgreSQL ([Entscheidung 0005](entscheidungen/0005-datenbank-postgresql.md)),
die Schnittstelle beschreibt [API.md](API.md).
Der Agent läuft unter Windows und Linux
([Entscheidung 0001](entscheidungen/0001-betriebssysteme.md)).

```mermaid
flowchart LR
    C1["Client 1 (Windows)<br/>Monitoring-Agent"]
    C2["Client 2 (Linux)<br/>Monitoring-Agent"]
    API["Backend-Service"]
    DB[("Datenbank")]
    UI["Web-Frontend<br/>Monitoring-Übersicht"]
    K3S["K3s-Cluster"]

    C1 -->|"Messdaten"| API
    C2 -->|"Messdaten"| API
    API -->|"speichert und liest"| DB
    UI -->|"fragt Daten ab"| API

    subgraph VM["Vagrant-VM (Linux)"]
        subgraph K3s
            API
            DB
            UI
        end
    end
```

### Geplante Verantwortlichkeiten

| Bestandteil | Aufgabe | Stand |
|---|---|---|
| Client-Agent | Messwerte auf einem Client (Windows oder Linux) erfassen, gegen Grenzwerte prüfen und an das Backend übertragen | Lokale Erfassung ist in `src/client/`; Grenzwertprüfung und Backend-Übertragung sind noch nicht vollständig integriert |
| Backend-Service | Client-Daten entgegennehmen, prüfen und für das Frontend bereitstellen | Erste Version in `src/backend/` (Flask), siehe [API.md](API.md); noch ohne Authentifizierung |
| Datenbank | Messwerte und gegebenenfalls benötigte Geräteinformationen speichern | PostgreSQL ([0005](entscheidungen/0005-datenbank-postgresql.md)); Tabellen `clients` und `messungen` |
| Web-Frontend | Monitoring-Übersicht für gespeicherte Daten bereitstellen | In Arbeit (Flask); Übersichtsseite läuft mit Mock-Daten, siehe [Frontend-Plan](Frontend-Plan.md) und [Entscheidung 0002](entscheidungen/0002-frontend-technologie.md) |
| K3s-Deployment | Backend, Datenbank und Frontend im Cluster betreiben | Geplant |

Authentifizierung, Aufbewahrungsdauer und Netzwerkabsicherung müssen noch
festgelegt werden, bevor das Backend im Betrieb läuft.

## Client-Paket

Der Agent ist **ein** Programm mit einem Einstieg: `python mowato.py`. Er ist
in kleine Module mit jeweils einer Aufgabe aufgeteilt:

| Modul | Verantwortung |
|---|---|
| `agent.py` | Kommandozeile (`messen`, `lauf`, `konfiguration`, `autostart`) und Ablauf eines Laufs |
| `messung.py` | Alle Messwerte mit psutil erfassen: System, CPU, RAM und Swap, Festplatten, Netzwerk, Prozesse, Benutzer, Laufzeit, Akku |
| `temperatur.py` | Temperatursensoren unter Linux (psutil) und Windows (LibreHardwareMonitor) |
| `nachricht.py` | Messwerte in das Format der API bringen ([API.md](API.md)) |
| `pruefung.py` | Jeden Messwert mit Grenzwert an `alarm.py` übergeben |
| `alarm.py` | Alarmstufen, Protokollierung und optionaler Mailversand (nutzt auch das Frontend) |
| `versand.py` | Messung per HTTP an das Backend senden, bei Fehlern puffern und nachsenden |
| `speicher.py` | JSON-Dateien atomar schreiben, Puffer verwalten |
| `konfiguration.py` | `config.json` lesen, Standardwerte |
| `autostart.py` | Jede Minute starten: Windows-Aufgabenplanung oder systemd-Timer |
| `ausgabe.py` | Lesbare Terminalausgabe |
| `pfade.py` | Standard-Datenordner unter Windows und Linux |

Ein Lauf (`python mowato.py lauf`) geht so:

```mermaid
flowchart LR
    M[messung.alles_messen] --> N[nachricht.nachricht_bauen]
    N --> S[speicher: messwerte.json]
    N --> P[pruefung + alarm: alarm.log, Mail]
    N --> V[versand.messung_zustellen]
    V -->|201| B[(Backend)]
    V -->|nicht erreichbar| PU[(puffer/)]
    PU -->|nächster Lauf| V
```

Die Module importieren sich mit vollem Namen (`from src.client import
messung`). Darum muss das Programm aus dem Hauptverzeichnis heraus starten.
Dafür gibt es die Startdatei `mowato.py`.

## Projektstruktur

```text
.
├── .github/
│   ├── ISSUE_TEMPLATE/       Vorlagen für Aufgaben und Fehler
│   ├── skills/               Skills für KI-Assistenten
│   ├── workflows/ci.yml      CI-Pipeline
│   └── pull_request_template.md
├── docs/
│   ├── entscheidungen/       Architekturentscheidungen (ADR)
│   ├── Architektur.md
│   ├── Bestandsaufnahme.md
│   ├── Code-Richtlinien.md
│   ├── Einstieg.md
│   ├── Glossar.md
│   ├── KI-Nutzung.md
│   ├── README.md             Übersicht über alle Dokumente
│   ├── Roadmap.md
│   ├── Tests.md
│   └── Ziel.md
├── .vscode/                  Editor-Einstellungen, empfohlene Erweiterungen, MCP für Copilot
├── deploy/
│   └── k3s/                  (geplant) Manifeste für den Cluster
├── experimente/              Ausprobierskripte, nicht Teil des Produkts
├── src/
│   ├── backend/              Flask-App (app.py) und PostgreSQL-Zugriff (datenbank.py)
│   ├── client/               Lokaler Agent und seine Module
│   └── frontend/             (in Arbeit) Flask-App, Vorlagen, CSS, Datenquelle, Status-Logik, Mock-Daten
├── tests/
│   ├── backend/              Tests für Prüfung, Endpunkte und Datenbank
│   ├── frontend/             Tests für App, Datenquelle und Status-Logik
│   ├── test_integration.py   Integrationstests: monitoring und alarm zusammen
│   └── test_*.py             Tests der Client-Module aus src/client/
├── mowato.py                 Startdatei des Agenten
├── AGENTS.md                 Anweisungen für KI-Assistenten
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── requirements.txt
└── Vagrantfile               (geplant) VM mit K3s für das Deployment
```

Der Agent liegt in `src/client/`. Im Hauptverzeichnis liegt nur seine
Startdatei `mowato.py`. Die Tests liegen vorerst
ebenfalls unter `tests/`; eine weitere Verschiebung in Unterverzeichnisse ist
nicht Teil dieser Paketstruktur.

## Noch offene Architekturentscheidungen

Die vollständige, gepflegte Liste steht unter
[Entscheidungen](entscheidungen/README.md#offene-fragen-die-eine-entscheidung-brauchen).

- Wie wird der Client installiert und als Hintergrunddienst gestartet?
- In welchem Intervall werden Messwerte erfasst und gesendet?
  (Wer die Messung auslöst: [Entscheidung 0003](entscheidungen/0003-regelmaessig-messen.md))
- Zeitzone, Schema-Version und eindeutige Client-ID im Datenformat
  (Grundformat: [Entscheidung 0006](entscheidungen/0006-api-datenformat.md))
- Wie werden Clients identifiziert und authentifiziert?
- Wie lange werden Messwerte aufbewahrt? (Datenbank: [Entscheidung 0005](entscheidungen/0005-datenbank-postgresql.md))
- Wie werden Konfiguration, Geheimnisse, Updates und Ausfälle behandelt?
- Welcher Vagrant-Provider (z. B. VirtualBox) und welche Box (Linux-Distribution) für die K3s-VM?
