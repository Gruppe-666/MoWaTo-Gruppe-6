# Architektur und Projektstruktur

## Zielarchitektur

Die folgende Architektur ist ein Vorschlag für die geplante Lösung. Sie ist
noch nicht implementiert. Technologien für Backend, Datenbank und Frontend sind
noch nicht festgelegt, siehe [Entscheidungen](entscheidungen/README.md).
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
| Backend-Service | Client-Daten entgegennehmen, prüfen und für das Frontend bereitstellen | Geplant |
| Datenbank | Messwerte und gegebenenfalls benötigte Geräteinformationen speichern | Geplant; Datenbank noch nicht festgelegt |
| Web-Frontend | Monitoring-Übersicht für gespeicherte Daten bereitstellen | Geplant; zuerst mit Mock-Daten, siehe [Frontend-Plan](Frontend-Plan.md) und [Entscheidung 0002](entscheidungen/0002-frontend-technologie.md) |
| K3s-Deployment | Backend, Datenbank und Frontend im Cluster betreiben | Geplant |

Die konkrete Schnittstelle zwischen Client und Backend, Authentifizierung,
Datenschema, Aufbewahrungsdauer und Netzwerkabsicherung müssen vor der
Implementierung festgelegt werden.

## Client-Paket

Der lokale Agent ist in kleine Module mit jeweils einer Aufgabe aufgeteilt:

| Modul | Verantwortung |
|---|---|
| `mowato.py` | Kommandozeile, Ablaufsteuerung und Terminalausgabe |
| `sammler.py` | CPU, RAM, Festplatten, Prozesse, Benutzer und Uptime erfassen |
| `temperatur_auslesen.py` | Temperaturmessung und plattformspezifische Sensoren |
| `json_speicher.py` | Atomare Speicherung des aktuellen Messstands |
| `pfade.py` | Standardordner für Messwerte und Logs unter Windows und Linux |
| `windows_aufgabe.py` | UAC, fensterloser Interpreter und Windows-Aufgabenplanung |
| `monitoring.py` | Grenzwertprüfungen für Festplatten und Prozessanzahl |
| `alarm.py` | Alarmstufen, Protokollierung und optionaler Mailversand |
| `BenutzerAuslesen.py` | An- und Abmeldungen als Hintergrundüberwachung protokollieren |
| `KerneAuslesen.py` | CPU-Kerne separat ausgeben und protokollieren |
| `aktivitaetszeit.py` | Uptime-Berechnung und lesbare Zeitdauer |

Die Module importieren sich innerhalb des Pakets relativ. Der Einstieg
`mowato.py` koordiniert Sammler, Ausgabe, Speicherung und Windows-Aufgabe,
enthält aber keine eigene Mess- oder Betriebssystemimplementierung.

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
│   ├── backend/              (geplant)
│   ├── client/               Lokaler Agent und seine Module
│   └── frontend/             (in Arbeit) Datenquelle, Status-Logik, Mock-Daten
├── tests/
│   ├── backend/              (geplant)
│   ├── frontend/             Tests für Datenquelle und Status-Logik
│   ├── test_integration.py   Integrationstests: monitoring und alarm zusammen
│   └── test_*.py             Tests der Client-Module aus src/client/
├── *.py                      Verbleibende Prototypen und Startdateien
├── AGENTS.md                 Anweisungen für KI-Assistenten
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── requirements.txt
└── Vagrantfile               (geplant) VM mit K3s für das Deployment
```

Der Agent-Kern liegt in `src/client/`. Einige historische Prototypen und
Startdateien (z. B. `monitoring.py`) liegen weiterhin im Hauptverzeichnis, damit bestehende
Aufrufe und Importe nicht unbeabsichtigt brechen. Die Tests liegen vorerst
ebenfalls unter `tests/`; eine weitere Verschiebung in Unterverzeichnisse ist
nicht Teil dieser Paketstruktur.

## Noch offene Architekturentscheidungen

Die vollständige, gepflegte Liste steht unter
[Entscheidungen](entscheidungen/README.md#offene-fragen-die-eine-entscheidung-brauchen).

- Wie wird der Client installiert und als Hintergrunddienst gestartet?
- In welchem Intervall werden Messwerte erfasst und gesendet?
  (Wer die Messung auslöst: [Entscheidung 0003](entscheidungen/0003-regelmaessig-messen.md))
- Über welche API und mit welchem Datenformat kommuniziert der Client?
- Wie werden Clients identifiziert und authentifiziert?
- Welche Datenbank und welche Aufbewahrungsdauer werden benötigt?
- Welches Web-Framework (Flask oder FastAPI) nutzen Frontend und Backend?
  (Frontend-Technologie: [Entscheidung 0002](entscheidungen/0002-frontend-technologie.md))
- Wie werden Konfiguration, Geheimnisse, Updates und Ausfälle behandelt?
- Welcher Vagrant-Provider (z. B. VirtualBox) und welche Box (Linux-Distribution) für die K3s-VM?
