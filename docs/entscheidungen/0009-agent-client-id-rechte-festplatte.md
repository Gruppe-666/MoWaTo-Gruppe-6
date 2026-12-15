# 0009: Agent: Client-ID, Rechte unter Windows und Festplattenwert

- **Status:** angenommen
- **Datum:** 2026-12-15
- **Beteiligt:** Konrad

## Ausgangslage

Der Agent wurde neu geschrieben (`src/client/agent.py`) und sendet jetzt an
das Backend. Dafür mussten drei Fragen aus den
[offenen Fragen zum Client](../Offene-Fragen-Client.md) beantwortet werden:
Woran erkennt das Backend einen Client? Läuft die Windows-Aufgabe mit
Administratorrechten? Welcher Wert kommt in `festplatte_prozent`, wenn ein
Rechner mehrere Laufwerke hat?

## Betrachtete Möglichkeiten

**Client-ID**

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| A: Rechnername, in `config.json` überschreibbar | Im Frontend sofort lesbar (`pc-labor-01`); keine Datei nötig | Wird ein Rechner umbenannt, erscheint er als neuer Client |
| B: Zufällige UUID, beim ersten Lauf gespeichert | Bleibt bei Umbenennung gleich; sicher eindeutig | Im Frontend nicht lesbar; geht verloren, wenn der Datenordner gelöscht wird |

**Rechte der Windows-Aufgabe**

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| A: Ohne Administratorrechte | Sicherer: Ein Fehler im Agenten kann das System nicht beschädigen; keine UAC-Abfrage | CPU-Temperatur unter Windows meist `null` |
| B: Mit Administratorrechten (`/RL HIGHEST`) | CPU-Temperatur lesbar | Programm läuft jede Minute mit vollen Rechten; UAC beim Einrichten |

**Festplattenwert**

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| A: Vollstes Laufwerk | Ein volles Datenlaufwerk löst auch Alarm aus | Man sieht im Frontend nicht direkt, welches Laufwerk voll ist |
| B: Nur Systemlaufwerk (`C:\` bzw. `/`) | Eindeutig, immer dasselbe Laufwerk | Volle Datenlaufwerke fallen nicht auf |

## Entscheidung

- **Client-ID:** Wir nehmen **A, den Rechnernamen**, weil er im Frontend lesbar
  ist. Wer einen anderen Namen braucht, setzt `client_id` in `config.json`.
- **Rechte:** Wir nehmen **A, ohne Administratorrechte**, weil Sicherheit
  wichtiger ist als die Temperatur. Das Backend erlaubt `temperatur_grad: null`.
- **Festplatte:** Wir nehmen **A, das vollste Laufwerk**, damit kein volles
  Laufwerk übersehen wird. Alle Laufwerke stehen zusätzlich unter
  `details.festplatten` in der Nachricht.

## Folgen

- Unter Windows fehlt meist die CPU-Temperatur. Wer sie braucht, kann den
  Agenten von Hand als Administrator starten.
- Snap-Pakete (`squashfs`) und CDs (`iso9660`, `udf`) zählen nicht als
  Festplatte. Sie sind immer zu 100 % belegt und würden sonst ständig Alarm
  auslösen.
- Wird ein Rechner umbenannt, beginnt im Frontend ein neuer Verlauf.
- Weiter offen: Zeitzone und Schema-Version im Datenformat.
