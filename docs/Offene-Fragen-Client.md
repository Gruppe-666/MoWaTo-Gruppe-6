# Offene Fragen zum Client (Agent)

Stand: 15.12.2026, nach dem Neuschreiben des Agenten (`python mowato.py`,
Code in `src/client/`).

Diese Liste sammelt, was beim Review des Clients offen geblieben ist. Fragen,
die eine Entscheidung brauchen, werden nach
[der Vorlage](entscheidungen/0000-vorlage.md) als Entscheidung festgehalten.
Fehler und Aufräumarbeiten eignen sich als Issues. Bitte erledigte Punkte
abhaken oder entfernen.

## Erledigt mit dem neuen Agenten

| Frage | Antwort |
|---|---|
| 1. Welches Programm ist „der Agent“? | Nur noch eines: `python mowato.py` (`src/client/agent.py`). Es misst alles, prüft alle Grenzwerte und sendet ans Backend. `monitoring.py`, `BenutzerAuslesen.py`, `KerneAuslesen.py` und das alte `mowato.py` sind darin aufgegangen und entfernt. |
| 2. Messintervall | Eine Minute über den Aufgabenplaner ([Entscheidung 0003](entscheidungen/0003-regelmaessig-messen.md)). |
| 3. Adminrechte der Windows-Aufgabe | Ohne Adminrechte; die CPU-Temperatur ist unter Windows dann meist `null` ([Entscheidung 0009](entscheidungen/0009-agent-client-id-rechte-festplatte.md)). |
| 4. Autostart unter Linux | systemd-Timer des Benutzers: `python mowato.py autostart einrichten`. |
| 6. Client-ID | Rechnername, in `config.json` überschreibbar ([Entscheidung 0009](entscheidungen/0009-agent-client-id-rechte-festplatte.md)). |
| Fehler: CPU-Last pro Prozess immer 0 | Behoben: zwei Abrufe, dazwischen die Pause der CPU-Messung (`messung.prozesse_vorbereiten`). |
| Fehler: Logs im Arbeitsordner (`System32`) | Behoben: alle Dateien liegen im Datenordner aus `pfade.py`. |
| Doppelter Code (Kerne, Benutzer) | Entfernt, alles steht in `messung.py`. |
| Base64-PowerShell in `windows_aufgabe.py` | Entfällt: Ohne Adminrechte reicht ein einfacher `schtasks`-Aufruf (`autostart.py`). |
| Altlasten `script-1.py`, `festplatten_schwellenwerte.py`, `system.py`, `C:/` als Standardpfad | Entfernt. |

## Fragen, die eine Entscheidung brauchen

### 5. Grenzwerte

Der Agent prüft Festplatte, Prozessanzahl, CPU, RAM und Temperatur. Die
Grenzwerte stehen in `config.json` (Standard in `src/client/konfiguration.py`,
gleich wie im Frontend). Offen ist nur noch:

- Wie hoch sind die Grenzwerte endgültig? Besonders die Temperatur
  (vorläufig 80 / 90 °C).
- Sollen Agent und Frontend dieselbe Quelle für die Grenzwerte nutzen? Heute
  stehen sie an zwei Stellen.

### 6. Datenformat für das Backend (wichtig für M4)

Der Agent sendet im Format aus [API.md](API.md) und schickt alle weiteren
Messwerte unter `details` mit. Noch offen:

- Der Zeitstempel `zeitpunkt` hat keine Zeitzone. Das Backend lehnt Zeitzonen
  vorerst ab.
- Das JSON hat keine Schema-Version. Das ist eine Nummer für das Datenformat,
  damit das Backend alte und neue Clients unterscheiden kann.
- Das Backend speichert `details` noch nicht.

## Fehler

- [ ] Bei überschrittenem Hardlimit schickt jeder Lauf eine Mail, also bis
      zu einer pro Minute. Eine Sperrzeit fehlt.

## Aufräumen

- [ ] `verteilungsdiagramm.md` liegt im Hauptverzeichnis statt in `docs/`.
- [ ] In der Bestandsaufnahme ist „Die CI testet nur unter Linux“ veraltet.
      Seit PR #16 gibt es eine Windows-Pipeline, der Punkt kann abgehakt
      werden.
