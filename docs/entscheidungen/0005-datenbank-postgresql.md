# 0005: Messwerte werden in PostgreSQL gespeichert

- **Status:** angenommen
- **Datum:** 2026-12-15
- **Beteiligt:** Konrad

## Ausgangslage

In Meilenstein M3 soll das Backend die Messwerte der Clients speichern (siehe
[Roadmap](../Roadmap.md#m3-backend-und-datenbank)). Das Frontend soll sie
danach abfragen können, auch nach einem Neustart des Backends. Später laufen
Backend, Datenbank und Frontend in K3s
([Infrastruktur](../Infrastruktur-und-Lock-in.md)). Bevor das Backend Daten
annimmt, muss feststehen, wo sie landen.

## Betrachtete Möglichkeiten

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| Nur im Speicher (Python-Liste) | Am einfachsten, keine Abhängigkeit | Nach jedem Neustart ist alles weg; für den Betrieb unbrauchbar |
| SQLite | Liegt Python bei (`sqlite3`), eine Datei, kein Server; echtes SQL | Schlecht für mehrere Backend-Instanzen und für K3s (Datei im Pod); später Umzug nötig |
| PostgreSQL | Verbreitete, freie Datenbank; läuft gut in K3s; mehrere Backend-Instanzen möglich; viele Anleitungen | Braucht einen laufenden Server; neue Abhängigkeit `psycopg`; Tests gegen die echte Datenbank brauchen Docker oder einen Dienst in der CI |

## Entscheidung

Wir nehmen **PostgreSQL**, weil wir das Backend später in K3s betreiben und
dort von Anfang an mit derselben Datenbank arbeiten wollen wie im Betrieb.
So entfällt ein späterer Umzug von SQLite.

## Folgen

- Neue Abhängigkeit `psycopg[binary]` (Treiber für PostgreSQL, Version 3) in
  der [`requirements.txt`](../../requirements.txt). Das Extra `[binary]`
  bringt die nötige C-Bibliothek mit, damit es unter Windows und Linux ohne
  zusätzliche Installation läuft ([0001](0001-betriebssysteme.md)).
- Der Zugriff liegt in `src/backend/datenbank.py`. Die Verbindungsdaten kommen
  aus der Umgebungsvariable `MOWATO_DATENBANK_URL` und stehen nie im Code.
- Die Tabellen legt das Backend beim Start selbst an (`CREATE TABLE IF NOT
  EXISTS`). Ein Werkzeug für spätere Änderungen am Schema (Migrationen) gibt
  es noch nicht.
- Datenbanktests laufen nur mit gesetzter `MOWATO_TEST_DATENBANK_URL`. Die
  Linux-CI startet dafür einen PostgreSQL-Dienst, lokal geht es mit Docker
  (siehe [Tests](../Tests.md#datenbanktests)). Unter Windows werden sie
  übersprungen.
- Weiter offen: Aufbewahrungsdauer der Messwerte und der Betrieb in K3s
  (Speicherplatz, Sicherung).
