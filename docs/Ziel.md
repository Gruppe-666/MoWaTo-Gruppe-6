# Projektziel

## Kurzfassung

MoWaTo ist ein Ausbildungsprojekt. Am Ende soll eine Monitoring-Lösung stehen,
die auf mehreren Rechnern (Clients) installiert wird. Ein Client-Programm
(Agent) erfasst im Hintergrund Messwerte und überträgt sie an einen zentralen
Dienst. Der Dienst speichert die Daten und zeigt sie in einem Web-Frontend an.
Backend, Datenbank und Frontend laufen in einem K3s-Cluster. Der Cluster läuft
in einer virtuellen Maschine (VM), die mit Vagrant aus einer Datei im Repo
erzeugt wird. So kann jedes Teammitglied die Deployment-Umgebung auf dem
eigenen Rechner nachbauen.

Neben dem Produkt ist das zweite Ziel, dass das Team lernt, wie
Softwareentwicklung im Team funktioniert (siehe [Lernziele](#lernziele)).

## Geplanter Datenfluss

```mermaid
flowchart LR
    subgraph Clients["Clients (Windows und Linux)"]
        A1[Agent]
        A2[Agent]
    end
    subgraph VM["Vagrant-VM (Linux)"]
        subgraph K3s["K3s-Cluster"]
            B[Backend]
            D[(Datenbank)]
            F[Web-Frontend]
        end
    end
    A1 -->|Messwerte| B
    A2 -->|Messwerte| B
    B --> D
    F -->|fragt ab| B
    N[Mensch im Browser] --> F
```

1. Der Agent wird auf einem oder mehreren Rechnern installiert.
2. Er erfasst die vereinbarten Messwerte in einem festzulegenden Intervall.
3. Er prüft die Werte gegen Soft- und Hardlimits (siehe `alarm.py`).
4. Er überträgt die Messwerte an das Backend.
5. Das Backend speichert die Daten in der Datenbank.
6. Das Frontend zeigt die Daten als Monitoring-Übersicht an.

Backend, Datenbank und Frontend laufen als Container in K3s. K3s selbst läuft
in einer Linux-VM, die Vagrant mit `vagrant up` erzeugt und einrichtet. Den
geplanten Ablauf zeigt [Diagramm 3 im Sequenzdiagramm](Sequenzdiagramm.md#diagramm-3-deployment-in-k3s-auf-vagrant-geplant-m6).

## Unterstützte Betriebssysteme

Der Agent soll unter **Windows und Linux** laufen. Begründung und Folgen:
[Entscheidung 0001](entscheidungen/0001-betriebssysteme.md).

## Messwerte

| Messwert | Beschreibung | Heute vorhanden in |
|---|---|---|
| Festplattenbelegung | Belegter Speicher in % je Laufwerk; ans Backend geht das vollste | `src/client/messung.py` |
| Prozessanzahl | Anzahl laufender Prozesse | `src/client/messung.py` |
| CPU-Auslastung | Auslastung in %, gesamt und je Kern, Frequenz, Lastdurchschnitt | `src/client/messung.py` |
| RAM-Auslastung | Belegter Arbeitsspeicher und Swap in % | `src/client/messung.py` |
| CPU-Kerne | Physische und logische Kerne (Geräteinfo) | `src/client/messung.py` |
| Angemeldete Benutzer | Wer ist angemeldet, seit wann | `src/client/messung.py` |
| Ressourcenintensive Prozesse | Die Prozesse mit der höchsten CPU- oder RAM-Last | `src/client/messung.py` |
| Uptime | Wie lange der Rechner schon läuft | `src/client/messung.py` |
| Netzwerk | Gesendete und empfangene Daten, Netzwerkkarten mit IPv4-Adresse | `src/client/messung.py` |
| Akku | Ladestand und Netzteil, falls vorhanden | `src/client/messung.py` |
| Temperatur | CPU-/Systemtemperatur, sofern der Rechner sie liefert | `src/client/temperatur.py` |

Grenzwerte prüft der Agent für Festplatte, Prozessanzahl, CPU, RAM und
Temperatur (`src/client/pruefung.py`). Ans Backend gehen alle Werte: die
fünf Hauptwerte als eigene Felder, alles andere unter `details`.

Hinweis zur Temperatur: `psutil` liefert Temperaturen nur unter Linux
zuverlässig. Unter Windows ist dafür vermutlich ein anderer Weg nötig. Das
sollte vor der Umsetzung geklärt und als Entscheidung festgehalten werden.

Welche Messwerte Soft- und Hardlimits bekommen und wie hoch diese sind, ist noch
festzulegen.

## Projektstand

Die vorhandenen Python-Dateien bilden einen frühen Prototyp für Messung und
Alarmierung auf einem einzelnen Rechner. Datenübertragung, Backend, Datenbank,
Frontend, Vagrant-VM und K3s-Deployment fehlen noch. Wie es weitergeht, steht in der
[Roadmap](Roadmap.md).

Noch offen: Messintervall, Schnittstelle zwischen Client und Backend,
Datenbank und Web-Framework, siehe
[Entscheidungen](entscheidungen/README.md). Für das Frontend gibt es einen
Vorschlag: [Entscheidung 0002](entscheidungen/0002-frontend-technologie.md).

## Lernziele

Das Team soll im Laufe des Projekts lernen:

- **Python:** Funktionen, Module, Kommandozeilenparameter, Fehlerbehandlung.
- **Testen:** Tests mit pytest schreiben, Mocks verwenden, testbaren Code
  schreiben.
- **Git und GitHub:** Branches, Commits, Pull Requests, Reviews, Konflikte
  lösen.
- **Zusammenarbeit:** Aufgaben über Issues planen, Entscheidungen dokumentieren.
- **Client-Server:** Wie Programme über eine API Daten austauschen.
- **Datenbanken:** Messwerte dauerhaft speichern und abfragen.
- **Betrieb:** CI/CD, virtuelle Maschinen mit Vagrant, Container und
  Deployment in K3s.

## Leitlinien

- Die Bestandteile haben klar getrennte Aufgaben: Client, Backend, Datenbank,
  Frontend und Deployment.
- Der Client überträgt Messwerte zuverlässig und nachvollziehbar.
- Die Monitoring-Übersicht stellt die Messwerte verständlich dar.
- Entscheidungen werden dokumentiert, sobald sie gemeinsam getroffen wurden.
- Die Umsetzung erfolgt schrittweise. Dieses Dokument beschreibt den geplanten
  Endzustand, nicht bereits fertige Funktionen.
