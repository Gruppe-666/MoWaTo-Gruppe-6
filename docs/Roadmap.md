# Roadmap

Die Meilensteine bauen aufeinander auf. Termine sind noch nicht festgelegt.
Sobald ein Abgabe- oder Präsentationstermin feststeht, wird er hier
eingetragen.

Jeder Meilenstein sollte auf GitHub als **Milestone** angelegt werden, und die
zugehörigen Aufgaben als Issues darin. So sieht man jederzeit den Fortschritt.

Es gibt keine festen Rollen: Jede Person kann an jedem Meilenstein mitarbeiten.
Die Aufgaben werden über Issues verteilt.

```mermaid
flowchart LR
    M0[M0<br/>Grundlagen] --> M1[M1<br/>Lokaler Agent]
    M1 --> M2[M2<br/>Entscheidungen]
    M2 --> M3[M3<br/>Backend + DB]
    M3 --> M4[M4<br/>Agent sendet]
    M4 --> M5[M5<br/>Frontend]
    M5 --> M6[M6<br/>K3s-Deployment]
```

## M0: Grundlagen und Arbeitsweise

Ziel: Alle können am Projekt arbeiten.

- [x] Repository, Lizenz und CI-Pipeline
- [x] Dokumentationsgerüst (`docs/`, `CONTRIBUTING.md`, Vorlagen)
- [ ] Alle haben das Projekt lokal laufen ([Einstieg](Einstieg.md))
- [ ] Alle haben mindestens einen Pull Request gestellt und einen reviewt
- [ ] Branch-Schutz für `main` auf GitHub aktiviert (nur per PR, CI muss grün sein)

**Lernschwerpunkt:** Git, GitHub, pytest

## M1: Lokaler Agent für Windows und Linux

Ziel: Ein Programm misst alle [Messwerte](Ziel.md#messwerte) lokal auf beiden
Betriebssystemen und prüft sie gegen Grenzwerte.

- [ ] [Bekannte Baustellen](Bestandsaufnahme.md#bekannte-baustellen) abarbeiten
- [ ] Fehlende Messwerte ergänzen: CPU, RAM, ressourcenintensive Prozesse,
      Uptime, Temperatur, angemeldete Benutzer
- [ ] Logpfade und Grenzwerte einstellbar statt fest im Code
- [ ] Alle Messfunktionen haben Tests
- [ ] CI testet unter Windows und Linux

**Lernschwerpunkt:** Python-Module, testbarer Code, plattformunabhängige Pfade

## M2: Architekturentscheidungen

Ziel: Bevor Server-Code entsteht, sind die großen Fragen beantwortet und als
[Entscheidungen](entscheidungen/README.md) festgehalten.

- [ ] Messintervall
- [x] Datenformat und API zwischen Agent und Backend ([0006](entscheidungen/0006-api-datenformat.md))
- [ ] Authentifizierung der Clients
- [x] Datenbank ([0005](entscheidungen/0005-datenbank-postgresql.md))
- [ ] Aufbewahrungsdauer der Messwerte
- [x] Backend-Technologie ([0004](entscheidungen/0004-backend-technologie.md))
- [ ] Frontend-Technologie (Entwurf: [Entscheidung 0002](entscheidungen/0002-frontend-technologie.md))
- [ ] Python-Version
- [ ] Zielstruktur `src/` und Umzug der bestehenden Skripte planen

**Lernschwerpunkt:** Optionen vergleichen, begründet entscheiden

## M3: Backend und Datenbank

Ziel: Ein Backend nimmt Messwerte entgegen und speichert sie.

- [x] API-Endpunkt zum Empfangen von Messwerten
- [x] Datenbankschema für Clients und Messwerte
- [x] Eingaben prüfen (ungültige Daten ablehnen)
- [x] Tests für das Backend in `tests/backend/`
- [x] API-Beschreibung in `docs/` ([API.md](API.md))

**Lernschwerpunkt:** HTTP, APIs, Datenbanken

## M4: Agent sendet an das Backend

Ziel: Der Agent läuft im Hintergrund und überträgt regelmäßig Daten.

- [x] Agent nach `src/client/` umziehen (ein Einstieg: `python mowato.py`)
- [x] Messwerte im festgelegten Intervall senden (jede Minute, Entscheidung 0003)
- [x] Verhalten bei nicht erreichbarem Backend (zwischenspeichern, erneut
      senden): Ordner `puffer/`, siehe `src/client/versand.py`
- [ ] Agent als Hintergrunddienst unter Windows und Linux starten
      (umgesetzt mit `python mowato.py autostart einrichten`, aber noch auf
      keinem echten Rechner ausprobiert)
- [ ] Installationsanleitung

**Lernschwerpunkt:** Netzwerkkommunikation, Fehlerbehandlung, Dienste

## M5: Web-Frontend

Ziel: Messwerte im Browser ansehen.

Dieser Meilenstein kann vor M3 beginnen: Das Frontend arbeitet zuerst mit
Mock-Daten und wird später an das Backend angeschlossen. Schritte und
Issue-Texte: [Frontend-Plan](Frontend-Plan.md).

- [ ] Übersicht aller Clients mit aktuellem Status (ok, soft, hard)
- [ ] Detailansicht eines Clients mit Verlauf der Messwerte
- [ ] Hervorhebung bei überschrittenen Grenzwerten

**Lernschwerpunkt:** Web-Oberflächen, Daten darstellen

## M6: Deployment in K3s

Ziel: Backend, Datenbank und Frontend laufen im Cluster. Der Cluster läuft in
einer Vagrant-VM.

- [ ] `Vagrantfile`: Linux-VM erzeugen und K3s darin installieren
- [ ] Container-Images für Backend und Frontend
- [ ] K3s-Manifeste in `deploy/k3s/`
- [ ] Geheimnisse (Passwörter) sicher im Cluster ablegen
- [ ] Betriebsanleitung: Starten, Aktualisieren, Fehlersuche
- [ ] Abschlusspräsentation vorbereiten

**Lernschwerpunkt:** Virtuelle Maschinen, Container, Kubernetes, Betrieb
