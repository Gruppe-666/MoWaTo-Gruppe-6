# Architektur und Projektstruktur

## Zielarchitektur

Die folgende Architektur ist ein Vorschlag für die geplante Lösung. Sie ist
noch nicht vollständig implementiert und legt Technologien fest, die von der
Gruppe noch entschieden werden müssen.

```mermaid
flowchart LR
    C1["Client 1<br/>Monitoring-Agent"]
    C2["Weitere Clients<br/>Monitoring-Agent"]
    API["Backend-Service"]
    DB[("Datenbank")]
    UI["Web-Frontend<br/>Monitoring-Übersicht"]
    K3S["K3s-Cluster"]

    C1 -->|"Messdaten"| API
    C2 -->|"Messdaten"| API
    API -->|"speichert und liest"| DB
    UI -->|"fragt Daten ab"| API

    subgraph K3s
        API
        DB
        UI
    end
```

### Geplante Verantwortlichkeiten

| Bestandteil | Aufgabe | Stand |
|---|---|---|
| Client-Agent | Messwerte auf einem Client erfassen und an das Backend übertragen | Geplant; vorhandene Python-Skripte sind ein früher Prototyp |
| Backend-Service | Client-Daten entgegennehmen, prüfen und für das Frontend bereitstellen | Geplant |
| Datenbank | Messwerte und gegebenenfalls benötigte Geräteinformationen speichern | Geplant; Datenbank noch nicht festgelegt |
| Web-Frontend | Monitoring-Übersicht für gespeicherte Daten bereitstellen | Geplant |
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
├── docs/
│   ├── Architektur.md
│   ├── README.md
│   └── Ziel.md
├── deploy/
│   └── k3s/
├── src/
│   ├── backend/
│   ├── client/
│   └── frontend/
├── tests/
│   ├── backend/
│   ├── client/
│   └── frontend/
├── LICENSE
└── README.md                 # falls später wieder als Einstieg im Root angelegt
```

Die bereits vorhandenen Python-Dateien im Repository-Hauptverzeichnis und die
bestehenden Tests bleiben vorerst dort. Sie werden nicht automatisch nach
`src/` oder in neue Test-Unterverzeichnisse verschoben, damit bestehende
Aufrufe und Importe nicht unbeabsichtigt verändert werden. Eine spätere
Migration sollte separat geplant und mit den Tests abgesichert werden.

## Noch offene Architekturentscheidungen

- Welche Betriebssysteme und Installationswege soll der Client unterstützen?
- Welche Messwerte werden zuerst erfasst und in welchem Intervall?
- Über welche API und mit welchem Datenformat kommuniziert der Client?
- Wie werden Clients identifiziert und authentifiziert?
- Welche Datenbank und welche Aufbewahrungsdauer werden benötigt?
- Welche Technologie soll das Frontend verwenden?
- Wie werden Konfiguration, Geheimnisse, Updates und Ausfälle behandelt?
