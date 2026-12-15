# Offene Fragen zum Client (Agent)

Stand: 11.12.2026, nach dem Merge von PR #18 („Qs leo“) in `main`. Der
Client-Code liegt dort in `src/client/`.

Diese Liste sammelt, was beim Review des Clients offen geblieben ist. Fragen,
die eine Entscheidung brauchen, werden nach
[der Vorlage](entscheidungen/0000-vorlage.md) als Entscheidung festgehalten.
Fehler und Aufräumarbeiten eignen sich als Issues. Bitte erledigte Punkte
abhaken oder entfernen.

## Fragen, die eine Entscheidung brauchen

### 1. Welches Programm ist „der Agent“?

Heute gibt es vier Wege, die jeweils etwas anderes tun:

| Einstieg | Misst | Prüft Grenzwerte | Läuft regelmäßig |
|---|---|---|---|
| `src/client/mowato.py` | alle Messwerte, schreibt JSON | nein | ja, über die Windows-Aufgabe |
| `src/client/monitoring.py` | nur Festplatte und Prozessanzahl | ja | nein |
| `automatisches_monitoring.py` | ruft `monitoring.py` und die Benutzererfassung auf | ja | ja, als Endlosschleife |
| `src/client/BenutzerAuslesen.py --start` | nur An- und Abmeldungen | nein | ja, als eigener Dauerprozess |

Folge: Im Hintergrund läuft nie eine Grenzwertprüfung.

- **Vorschlag:** `mowato.py` wird der einzige Agent. Er misst alles, prüft alle
  Werte mit `alarm.py` und speichert das Ergebnis. `monitoring.py` und
  `automatisches_monitoring.py` gehen darin auf.

### 2. Messintervall

- **Vorschlag:** jede Minute.
  - Die Windows-Aufgabenplanung kann nicht öfter als einmal pro Minute starten.
    Für kürzere Abstände bräuchte man einen Dauerprozess.
  - Festplatte, Prozessanzahl, Benutzer und Uptime ändern sich langsam.
  - Das Frontend zeigt einen Client nach 5 Minuten als offline. Bei einer
    Minute dürfen also vier Läufe ausfallen.

### 3. Adminrechte der Windows-Aufgabe (`/RL HIGHEST`)

- **Mit Adminrechten:** Die CPU-Temperatur ist unter Windows lesbar. Dafür
  läuft das Programm jede Minute mit vollen Rechten.
- **Ohne Adminrechte:** Das ist sicherer, aber die CPU-Temperatur fehlt unter
  Windows. Im JSON steht dann ein Hinweis unter `temperatur.hinweis`.

### 4. Autostart unter Linux

Bisher gibt es nur die Windows-Aufgabe
([Entscheidung 0001](entscheidungen/0001-betriebssysteme.md) verlangt beide
Betriebssysteme).

- **systemd-Timer:** Das ist der übliche Weg auf heutigen Distributionen, und
  die Logs landen in journald. **Vorschlag.**
- **cron:** Das ist einfacher, aber nicht überall vorinstalliert, und es gibt
  keine einheitlichen Logs.

### 5. Grenzwerte

Grenzwerte gibt es nur für Festplatte und Prozessanzahl. Sie werden nur über
die Kommandozeile eingestellt.

- Welche Messwerte bekommen Soft- und Hardlimits (CPU, RAM, Temperatur)?
- Wie hoch sind sie?
- Kommen sie aus einer Konfigurationsdatei statt von der Kommandozeile?

### 6. Datenformat für das Backend (wichtig für M4)

- Der Zeitstempel `zeitpunkt` hat keine Zeitzone.
- Der Client wird nur über den Rechnernamen erkannt, eine eindeutige
  Client-ID fehlt.
- Das JSON hat keine Schema-Version. Das ist eine Nummer für das Datenformat,
  damit das Backend alte und neue Clients unterscheiden kann.

Das Grundformat steht inzwischen fest
([Entscheidung 0006](entscheidungen/0006-api-datenformat.md), [API](API.md)).
Das Backend verlangt eine `client_id` und lehnt Zeitpunkte mit Zeitzone vorerst
ab. Die drei Punkte oben sind damit aber noch nicht endgültig entschieden.

### 7. Nummer der Backend-Entscheidung (erledigt)

Die Backend-Entscheidung heißt jetzt
[`0004-backend-technologie.md`](entscheidungen/0004-backend-technologie.md).

## Fehler

- [ ] **Die CPU-Last pro Prozess ist immer 0.** Betroffen ist
      `ressourcenintensive_prozesse_ermitteln` in `src/client/sammler.py`.
      psutil liefert beim ersten Abruf von `cpu_percent` je Prozess immer 0.
      Man braucht zwei Abrufe mit einer kurzen Pause dazwischen. Dadurch ist
      die Liste `nach_cpu` im Moment wertlos.
- [ ] **Logdateien landen im aktuellen Arbeitsordner.** Gemeint sind
      `alarm.log`, `messdaten.log` und `logs/benutzer.log`. Startet die
      Windows-Aufgabe das Programm, ist das meist `C:\Windows\System32`.
      Besser: die Standardordner aus `src/client/pfade.py` verwenden.

## Aufräumen

- [ ] Doppelter Code:
  - `src/client/KerneAuslesen.py` und `system.py` lesen die CPU-Kerne aus, das
    macht schon `sammler.cpu_kerne_ermitteln`.
  - `BenutzerAuslesen.py` doppelt sich mit
    `sammler.angemeldete_benutzer_ermitteln`.
- [ ] `src/client/windows_aufgabe.py` baut PowerShell-Befehle über Base64
      zusammen. Für Anfänger ist das schwer zu lesen, und es lässt sich kaum
      testen. Vereinfachen, falls die Entscheidung zu Frage 3 das erlaubt.
- [ ] Altlasten aus der [Bestandsaufnahme](Bestandsaufnahme.md#bekannte-baustellen):
  - `script-1.py` ist leer.
  - `festplatten_schwellenwerte.py` misst schon beim Import.
  - `plattenplatz_ermitteln` hat `C:/` als Standardpfad.
  - `verteilungsdiagramm.md` liegt im Hauptverzeichnis.
- [ ] In der Bestandsaufnahme ist „Die CI testet nur unter Linux“ veraltet.
      Seit PR #16 gibt es eine Windows-Pipeline, der Punkt kann abgehakt
      werden.
