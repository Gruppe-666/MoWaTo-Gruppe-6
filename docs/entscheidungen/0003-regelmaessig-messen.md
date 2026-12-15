# 0003: Regelmäßige Messung über den Aufgabenplaner des Betriebssystems

- **Status:** angenommen (2026-12-15)
- **Datum:** 2026-12-11
- **Beteiligt:** Gruppe 6, Konrad

## Ausgangslage

Der Agent soll seine Messwerte regelmäßig erfassen (siehe
[Ziel](../Ziel.md)). Im Projekt gab es dafür drei Wege nebeneinander:
`mowato.py --install-autostart` (Windows-Aufgabe, ein Lauf pro Minute),
`automatisches_monitoring.py` (Endlosschleife, die `monitoring.py` startet) und
seit PR #22 `monitoring.py --intervall`. Drei Wege für dieselbe Aufgabe
verwirren und führten schon zu doppelten Einträgen in `benutzer.log`.
`automatisches_monitoring.py` wurde deshalb mit PR #22 entfernt. Offen ist,
welcher der beiden übrigen Wege für den Dauerbetrieb gilt.

## Betrachtete Möglichkeiten

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| A: Aufgabenplaner des Betriebssystems startet jede Minute einen einzelnen Lauf (Windows: Aufgabenplanung über `--install-autostart`; Linux: cron oder systemd-Timer) | Läuft nach Neustart und Abmeldung weiter; stürzt ein Lauf ab, startet der nächste trotzdem; kein dauerhaft laufender Python-Prozess; für Windows schon fertig und getestet | Unter Linux noch nicht umgesetzt; Einrichtung je Betriebssystem verschieden; das kürzeste Intervall ist eine Minute |
| B: Python-Schleife `monitoring.py --intervall` im Dauerbetrieb | Ein Weg für Windows und Linux; leicht zu verstehen; beliebiges Intervall in Sekunden | Endet bei Abmeldung, Neustart oder Absturz und muss dann von Hand neu gestartet werden; den Prozess muss man selbst im Hintergrund halten |
| C: `automatisches_monitoring.py` (Schleife startet `monitoring.py` als Unterprozess) | – | Doppelt zu B; schrieb Benutzer doppelt ins Log; bereits entfernt |

## Entscheidung

Wir nehmen **A, den Aufgabenplaner des Betriebssystems**, für den
Dauerbetrieb, weil er Neustarts und Abstürze übersteht und es für Windows
schon eine getestete Umsetzung gibt. `monitoring.py --intervall` bleibt für
Tests von Hand und Vorführungen.

**Nachtrag 2026-12-15:** Mit dem neuen Agenten heißen die Befehle
`python mowato.py autostart einrichten` (Aufgabenplaner) und
`python mowato.py lauf --intervall 60` (von Hand). Unter Linux ist der
Aufgabenplaner ein systemd-Timer des Benutzers. Die Aufgabe läuft ohne
Administratorrechte ([Entscheidung 0009](0009-agent-client-id-rechte-festplatte.md)).

## Folgen

- Für Linux braucht es noch eine Einrichtung per cron oder systemd-Timer
  (erledigt: systemd-Timer, `src/client/autostart.py`).
- Ein einzelner Lauf muss bei einem Fehler mit einem Exit-Code ungleich 0
  enden, damit der Aufgabenplaner den Fehler anzeigt. `monitoring.py` tut das
  ohne `--intervall` bereits.
- Das Intervall von einer Minute ist vorläufig; der genaue Wert ist eine
  eigene offene Frage (siehe [Entscheidungen](README.md#offene-fragen-die-eine-entscheidung-brauchen)).
