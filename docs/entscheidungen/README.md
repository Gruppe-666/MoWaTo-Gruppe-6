# Entscheidungen

Hier halten wir fest, **was** wir entschieden haben und **warum**. So muss
niemand in einem halben Jahr raten, warum etwa eine bestimmte Datenbank
gewählt wurde, und neue Teammitglieder können die Gründe nachlesen.

Solche Dokumente heißen in der Softwareentwicklung oft *Architecture Decision
Records* (ADR).

## Wann schreibe ich eine Entscheidung auf?

Immer wenn das Team sich auf etwas einigt, das schwer wieder zu ändern ist
oder das alle betrifft, zum Beispiel:

- Wahl einer Technologie (Datenbank, Frontend-Framework, Web-Framework)
- Format der Daten zwischen Client und Backend
- Unterstützte Betriebssysteme und Python-Version
- Wichtige Arbeitsregeln

## Wie?

1. [`0000-vorlage.md`](0000-vorlage.md) kopieren.
2. Nächste freie Nummer vergeben, z. B. `0001-datenbank.md`.
3. Ausfüllen und per Pull Request einreichen. Die Diskussion findet im PR
   statt.
4. Nach dem Merge den Eintrag in der Liste unten ergänzen.

Eine angenommene Entscheidung wird nicht mehr umgeschrieben. Wenn sie sich
ändert, entsteht eine neue Entscheidung, und die alte bekommt den Status
„ersetzt durch 00XX“.

## Liste

| Nr. | Titel | Status |
|---|---|---|
| [0001](0001-betriebssysteme.md) | Agent unterstützt Windows und Linux | angenommen |
| [0002](0002-frontend-technologie.md) | Frontend mit Python, Flask und serverseitig erzeugten Seiten | angenommen |
| [0003](0003-regelmaessig-messen.md) | Regelmäßige Messung über den Aufgabenplaner des Betriebssystems | angenommen |
| [0004](0004-backend-technologie.md) | Backend wird mit Flask gebaut | angenommen |
| [0005](0005-datenbank-postgresql.md) | Messwerte werden in PostgreSQL gespeichert | angenommen |
| [0006](0006-api-datenformat.md) | API und Datenformat folgen den Mock-Daten des Frontends | angenommen |
| [0009](0009-agent-client-id-rechte-festplatte.md) | Agent: Rechnername als Client-ID, Windows-Aufgabe ohne Adminrechte, vollstes Laufwerk zählt | angenommen |

## Offene Fragen, die eine Entscheidung brauchen

Aus [Architektur.md](../Architektur.md#noch-offene-architekturentscheidungen):

Konkrete Fragen und Vorschläge zum Client: [Offene Fragen zum Client](../Offene-Fragen-Client.md).

- Installationsweg des Clients (Betriebssysteme: siehe 0001)
- Grenzwerte je Messwert (Messwerte selbst: siehe [Ziel](../Ziel.md#messwerte); Messintervall: eine Minute, siehe 0003)
- Zeitzone und Schema-Version im Datenformat (Grundformat: siehe 0006, Client-ID: siehe 0009)
- Identifizierung und Authentifizierung der Clients
- Aufbewahrungsdauer der Messwerte (Datenbank: siehe 0005)
- Umgang mit Konfiguration, Geheimnissen, Updates und Ausfällen
- Vagrant als Deployment-Umgebung für K3s festhalten: Provider (z. B. VirtualBox) und Box
- Python-Version für Entwicklung und CI
