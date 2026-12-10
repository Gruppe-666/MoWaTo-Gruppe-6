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
| Client-Agent | Messwerte auf einem Client (Windows oder Linux) erfassen, gegen Grenzwerte prüfen und an das Backend übertragen | Geplant; vorhandene Python-Skripte sind ein früher Prototyp |
| Backend-Service | Client-Daten entgegennehmen, prüfen und für das Frontend bereitstellen | Geplant |
| Datenbank | Messwerte und gegebenenfalls benötigte Geräteinformationen speichern | Geplant; Datenbank noch nicht festgelegt |
| Web-Frontend | Monitoring-Übersicht für gespeicherte Daten bereitstellen | Geplant |
| Vagrant-VM | Linux-VM aus dem `Vagrantfile` erzeugen und K3s darin installieren, gleich auf jedem Rechner | Geplant |
| K3s-Deployment | Backend, Datenbank und Frontend im Cluster betreiben | Geplant |

Die konkrete Schnittstelle zwischen Client und Backend, Authentifizierung,
Datenschema, Aufbewahrungsdauer und Netzwerkabsicherung müssen vor der
Implementierung festgelegt werden.

## Vorgeschlagene Verzeichnisstruktur

Die Verzeichnisse sind ein Skelett für die zukünftige Arbeit. Leere Bereiche
enthalten zunächst nur eine `.gitkeep`-Datei. Es wird hiermit noch keine
Anwendung implementiert.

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
│   ├── client/               (geplant) Agent
│   └── frontend/             (geplant)
├── tests/
│   ├── backend/              (geplant)
│   ├── client/               (geplant)
│   ├── frontend/             (geplant)
│   ├── test_alarm.py
│   └── test_monitoring.py
├── *.py                      Prototyp-Skripte (siehe Bestandsaufnahme)
├── AGENTS.md                 Anweisungen für KI-Assistenten
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── requirements.txt
└── Vagrantfile               (geplant) VM mit K3s für das Deployment
```

Das `Vagrantfile` liegt im Hauptverzeichnis, weil Vagrant den Ordner, in dem es
liegt, in der VM unter `/vagrant` einbindet. So sind dort auch die Manifeste
aus `deploy/k3s/` sichtbar.

Die bereits vorhandenen Python-Dateien im Repository-Hauptverzeichnis und die
bestehenden Tests bleiben vorerst dort. Sie werden nicht automatisch nach
`src/` oder in neue Test-Unterverzeichnisse verschoben, damit bestehende
Aufrufe und Importe nicht unbeabsichtigt verändert werden. Eine spätere
Migration sollte separat geplant und mit den Tests abgesichert werden
(Meilenstein M2/M4 in der [Roadmap](Roadmap.md)).

## Noch offene Architekturentscheidungen

Die vollständige, gepflegte Liste steht unter
[Entscheidungen](entscheidungen/README.md#offene-fragen-die-eine-entscheidung-brauchen).

- Wie wird der Client installiert und als Hintergrunddienst gestartet?
- In welchem Intervall werden Messwerte erfasst und gesendet?
- Über welche API und mit welchem Datenformat kommuniziert der Client?
- Wie werden Clients identifiziert und authentifiziert?
- Welche Datenbank und welche Aufbewahrungsdauer werden benötigt?
- Welche Technologie soll das Frontend verwenden?
- Wie werden Konfiguration, Geheimnisse, Updates und Ausfälle behandelt?
- Welcher Vagrant-Provider (z. B. VirtualBox) und welche Box (Linux-Distribution) für die K3s-VM?
