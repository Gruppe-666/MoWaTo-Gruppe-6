# 0008: Messwerte werden 30 Tage aufbewahrt und nachts gelöscht

- **Status:** angenommen
- **Datum:** 2026-12-15
- **Beteiligt:** Konrad

## Ausgangslage

Jeder Client schickt etwa jede Minute eine Messung. Bei 20 Clients sind das
rund 28 000 Zeilen am Tag. Ohne Löschen wächst die Datenbank unbegrenzt. Es
muss feststehen, wie lange Messwerte bleiben und wer die alten löscht.

## Betrachtete Möglichkeiten

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| A: 30 Tage, eigener Befehl, nachts per K3s-CronJob | Löschen und Annehmen sind getrennt; Anfragen der Clients werden nicht langsamer; auch von Hand aufrufbar | Ein weiteres Manifest in K3s |
| B: 30 Tage, beim Speichern jeder Messung mitlöschen | Kein eigener Job | Jede Anfrage wird langsamer; zwei Aufgaben in einer Funktion |
| C: 90 Tage, wie A | Längerer Verlauf | Dreimal so viele Daten |

## Entscheidung

Wir nehmen **Möglichkeit A**, weil 30 Tage für die Fehlersuche reichen und
das Löschen so eine eigene, gut testbare Aufgabe bleibt.

## Folgen

- `python -m src.backend.aufraeumen` löscht Messungen, die älter als
  `MOWATO_AUFBEWAHRUNG_TAGE` Tage sind (Standard 30, mindestens 1).
- In K3s startet ihn der CronJob `deploy/k3s/40-aufraeumen.yaml` jeden Tag um
  03:00 Uhr.
- Clients ohne Messungen bleiben in der Tabelle `clients` stehen. Das
  Frontend zeigt sie dann ohne letzte Messung an.
- Die Zeit vergleicht der Befehl mit der Uhr des Containers (in K3s meist
  UTC), die Messungen haben die Ortszeit des Clients. Bei 30 Tagen spielen
  ein bis zwei Stunden Unterschied keine Rolle. Gelöst wird das mit der
  noch offenen Frage nach Zeitzonen im Datenformat.
