# Bestandsaufnahme: Was gibt es schon?

Stand: Dezember 2026. Bitte aktualisieren, wenn Skripte hinzukommen, sich
ändern oder verschoben werden.

## Überblick

```mermaid
flowchart LR
    FS[festplatten_schwellenwerte.py] --> MON[src/client/monitoring.py]
    FS --> AL[src/client/alarm.py]
    MON --> AL
    MON --> SAM[src/client/sammler.py]
    MON --> BA
    CLI[src/client/mowato.py] --> SAM
    CLI --> JS[src/client/json_speicher.py]
    CLI --> WA[src/client/windows_aufgabe.py]
    SAM --> TA[src/client/temperatur_auslesen.py]
    KA[src/client/KerneAuslesen.py] --> SAM
    AL -->|schreibt| LOG[(alarm.log)]
    AL -.->|bei Hardlimit| SMTP[SMTP-Server]
    MT[experimente/mailtest.py] --> AL

    BA[src/client/BenutzerAuslesen.py] -->|schreibt| L1[(benutzer.log)]
    SY[system.py] -->|gibt aus| T[Terminal]
    SAM --> AZ[src/client/aktivitaetszeit.py]
```

Der Agent-Kern sammelt Messwerte, delegiert die Temperaturmessung und schreibt
die Ausgabe. Die getrennte Überwachung und Alarmierung bleiben eigene
Werkzeuge.

## Module und Skripte

| Datei | Zweck | Aufruf | Plattform | Tests |
|---|---|---|---|---|
| `src/client/alarm.py` | Zweistufiges Alarmsystem: Wert gegen Soft- und Hardlimit prüfen, Meldung loggen, bei Hardlimit E-Mail senden | Wird von anderen Modulen importiert | alle | ✅ `tests/test_alarm.py`, `tests/test_qs_grenzwerte.py` |
| `src/client/monitoring.py` | Plattenplatz und Prozessanzahl über den Sammler messen, in `messdaten.log` protokollieren und ans Alarmsystem geben; zusätzlich System- und Akkudaten loggen und angemeldete Benutzer nach `benutzer.log` schreiben; auf Wunsch wiederholt im Intervall | `python monitoring.py --help` (Startdatei im Hauptverzeichnis) | alle | ✅ `tests/test_monitoring.py`, `tests/test_integration.py` |
| `festplatten_schwellenwerte.py` | Kleines Beispiel: Festplatte mit festen Limits (80/90 %) prüfen | `python festplatten_schwellenwerte.py` | nur Windows (nutzt Standardpfad `C:/`) | ❌ |
| `src/client/BenutzerAuslesen.py` | Angemeldete Benutzer überwachen, An- und Abmeldungen loggen; läuft als Hintergrundprozess | `python src/client/BenutzerAuslesen.py` / `--stop` / `--logdatei` | Windows und Linux | ✅ `tests/test_benutzerauslesen.py` |
| `src/client/KerneAuslesen.py` | Anzahl physischer und logischer CPU-Kerne bei Aufruf ausgeben und in benutzerbezogener Logdatei protokollieren | `python src/client/KerneAuslesen.py` | Windows und Linux | ✅ `tests/test_kerne_auslesen.py` |
| `system.py` | Systeminfos ausgeben: OS, CPU, RAM, Festplatte, Akku | `python system.py` | alle | ❌ |
| `src/client/aktivitaetszeit.py` | Berechnet die Laufzeit und formatiert eine Zeitdauer; wird vom Sammler verwendet | Wird importiert | alle (über `psutil`) | ✅ `tests/test_aktivitaetszeit.py` |
| `src/client/sammler.py` | Erfasst System-, Festplatten-, Prozess-, Benutzer- und Uptime-Messwerte; koordiniert Temperaturmessung | Wird von `mowato.py` und `monitoring.py` importiert | alle | ✅ `tests/test_sammler.py` |
| `src/client/temperatur_auslesen.py` | Erfasst Core- und Hotspot-Temperaturen; kapselt PSUtil- bzw. LibreHardwareMonitor-Sensoren | `python src/client/temperatur_auslesen.py` | Windows und Linux, abhängig von Sensoren | ✅ `tests/test_temperatur_auslesen.py` |
| `src/client/json_speicher.py` | Überschreibt die aktuelle JSON-Datei atomar | Wird importiert | Windows und Linux | ✅ `tests/test_json_speicher.py` |
| `src/client/pfade.py` | Benutzerbezogene Standardordner für Messwerte und Logs | Wird importiert | Windows und Linux | ✅ `tests/test_pfade.py` |
| `src/client/windows_aufgabe.py` | Kapselt UAC, fensterlosen Interpreter und Windows-Aufgabenplanung | Wird importiert | Windows | ✅ `tests/test_windows_aufgabe.py` |
| `src/client/mowato.py` | CLI und Ablaufsteuerung für einmalige Messung, Anzeige, JSON-Ausgabe und Autostart | `python src/client/mowato.py --help` | Windows und Linux | ✅ `tests/test_mowato.py` |
| `script-1.py` | Leere Datei | – | – | – |
| `experimente/mailtest.py` | Testet den Mailversand gegen einen lokalen SMTP-Testserver (Port 1025) | siehe unten | alle | – |
| `src/frontend/datenquelle.py` | `MockDatenquelle`: liefert dem Frontend Clients und Messungen aus `mockdaten.json` (`hole_clients()`, `hole_verlauf(client_id)`) | Wird vom Frontend importiert | alle | ✅ `tests/frontend/test_datenquelle.py` |
| `src/frontend/mockdaten.json` | Erfundene Clients und Messungen, enthält alle Testfälle aus dem [Frontend-Plan](Frontend-Plan.md#fälle-die-in-den-mock-daten-vorkommen-müssen) | – | – | ✅ geprüft in `tests/frontend/test_status.py` |
| `src/frontend/status.py` | Status je Messung und Client berechnen (über `pruefe_wert()` aus `src/client/alarm.py`), offline erkennen, überschrittene Grenzwerte auflisten (`probleme_der_messung`), Anzeige-Stufe je Client (`anzeige_stufe`); vorläufige Grenzwerte | Wird vom Frontend importiert | alle | ✅ `tests/frontend/test_status.py` |
| `src/frontend/app.py` | Flask-Anwendung (`erstelle_app(datenquelle, uhr)`) und Aufbereitung für die Übersicht: Kacheln, aktuelle Probleme, Tabelle mit Messwerten, Formatierung von Werten und Zeiten; Adresse `/alarme.json` mit den Problemen, die einen Alarmton auslösen (`alarm_meldungen`, `TON_BEI`); nur mit Mock-Daten `POST /demo/testalarm` zum Vorführen (`baue_testalarm`) | `python -m src.frontend.app` | alle | ✅ `tests/frontend/test_app.py` |
| `src/frontend/templates/uebersicht.html` | Jinja2-Vorlage der Übersichtsseite: Kopfleiste mit Knöpfen „Ton an/aus“ und (nur mit Mock-Daten) „Testalarm“, Hinweis bei neuem Alarm, Kacheln, Problemliste, Tabelle, Legende | Wird von `app.py` genutzt | alle | ✅ geprüft in `tests/frontend/test_app.py` |
| `src/frontend/static/stil.css` | Aussehen der Seiten: Farben als Variablen, Kacheln, Plaketten je Stufe, Balken, graue Zeile für offline, schmales Fenster | Wird vom Browser geladen | alle | ✅ Auslieferung geprüft in `tests/frontend/test_app.py` |
| `src/backend/app.py` | Backend (Flask, `erstelle_app(speicher)`): `GET /status`, `POST /messwerte` mit Prüfung aller Felder (`pruefe_messung`), `GET /clients`, `GET /clients/<id>/messungen`; Port 5001 | `python -m src.backend.app` (braucht `MOWATO_DATENBANK_URL`) | alle | ✅ `tests/backend/test_backend_app.py` |
| `src/backend/datenbank.py` | `PostgresSpeicher`: legt die Tabellen `clients` und `messungen` an, speichert Messungen, liefert Clients und Verlauf im Format des Frontends | Wird vom Backend importiert | alle | ✅ `tests/backend/test_datenbank.py` (nur mit Test-Datenbank) |
| `src/frontend/static/alarm.js` | Fragt alle 10 Sekunden `/alarme.json` ab, zeigt bei einem neuen Hard- oder Offline-Alarm einen Hinweis und spielt einen Ton (erst nach Klick auf „Ton an“) | Wird vom Browser geladen | alle | ⚠️ nur Auslieferung geprüft, Verhalten im Browser von Hand testen |

Die Standardordner legt `src/client/pfade.py` fest: unter Windows
`%LOCALAPPDATA%\MoWaTo\`, unter Linux `$XDG_STATE_HOME/MoWaTo/` (sonst
`~/.local/state/MoWaTo/`). Dort liegen `messwerte.json` und der Ordner `logs/`
mit `benutzer.log` und `kerne.log`.

`--install-autostart` richtet die Windows-Aufgabe `MoWaTo-Monitoring` ein und
startet sie sofort. Die Aufgabe läuft mit höchsten Rechten, benötigt beim
Einrichten eine einmalige UAC-Bestätigung und startet jede Minute einen kurzen
Messlauf. Die JSON-Datei wird überschrieben, es entsteht keine Messhistorie.

Regelmäßig messen geht damit auf zwei Wegen: über den Aufgabenplaner
(`mowato.py --install-autostart`) oder über `monitoring.py --intervall`.
Welcher Weg für den Dauerbetrieb gilt, ist in
[Entscheidung 0003](entscheidungen/0003-regelmaessig-messen.md) vorgeschlagen.

Temperatur unter Windows: Ohne Administratorrechte liefert Windows meist keine
CPU-Temperatur. `mowato.py` misst trotzdem ohne Nachfrage und schreibt einen
Hinweis in `temperatur.hinweis`. Erst mit `--temperatur-als-admin` (bzw.
`temperatur_auslesen.py --als-admin`) fragt Windows per UAC nach
Administratorrechten. Die Aufgabe aus `--install-autostart` läuft bereits mit
Administratorrechten und braucht die Option nicht.

### Frontend (in Arbeit)

Das Frontend wird nach dem [Frontend-Plan](Frontend-Plan.md) mit Flask
gebaut. Es gibt eine Übersichtsseite, die mit Mock-Daten läuft: Kacheln
mit der Anzahl je Stufe, eine Liste der aktuellen Probleme mit Grund und eine
Tabelle mit allen Messwerten, farbig und mit Symbol hervorgehoben. Kommt ein
neuer Alarm (hard oder offline) herein, während die Seite offen ist, zeigt
sie einen Hinweis und spielt einen Ton. Die Detailansicht fehlt noch.

```mermaid
flowchart LR
    APP[src/frontend/app.py] --> ST[src/frontend/status.py]
    APP --> DQ[src/frontend/datenquelle.py]
    APP -->|füllt| TPL[templates/uebersicht.html]
    TPL -->|bindet ein| CSS[static/stil.css]
    TPL -->|bindet ein| JS[static/alarm.js]
    JS -->|fragt alle 10 s ab| API["/alarme.json (app.py)"]
    ST --> AL[src/client/alarm.py<br/>pruefe_wert]
    DQ -->|liest| MD[(mockdaten.json)]
```

Starten (aus dem Hauptverzeichnis, venv aktiviert):

```bash
python -m src.frontend.app
```

Dann im Browser <http://127.0.0.1:5000> öffnen, beenden mit `Strg+C`. Mit
Mock-Daten rechnet die Seite mit der festen Zeit 10.12.2026 09:05
(`MOCK_JETZT` in `app.py`), damit nicht alle Clients als offline erscheinen.

Mock-Daten ändern: `src/frontend/mockdaten.json` bearbeiten und danach
`python -m pytest tests/frontend` ausführen. Ein Test prüft, dass weiterhin
alle Fälle aus dem Plan vorkommen.

**Alarmton vorführen oder von Hand testen.** Das JavaScript prüft pytest
nicht, darum so:

1. Frontend starten, Seite öffnen, oben rechts auf „🔕 Ton aus“ klicken. Der
   Knopf zeigt „🔔 Ton an“, und es kommt ein Probeton.
2. Auf „🧪 Testalarm“ klicken. Sofort: ein absteigendes „Dong-dong“ und oben ein roter
   Hinweis „Neuer Alarm: demo-pc – Testalarm Nr. 1 (nur zur Vorführung)“.
   Jeder weitere Klick löst einen neuen Testalarm aus.

Der Testalarm nimmt denselben Weg wie ein echter: Der Browser schickt
`POST /demo/testalarm`, der Server merkt sich einen erfundenen Alarm, und
`/alarme.json` liefert ihn bei der nächsten Abfrage mit. Den Knopf und die
Adresse gibt es **nur mit Mock-Daten**. Nach einem Neustart des Servers sind
die Testalarme weg.

Ohne Knopf, mit geänderten Daten: In `src/frontend/mockdaten.json` bei
`pc-labor-01` in der letzten Messung (09:00 Uhr) `festplatte_prozent` von
`72.5` auf `95` setzen und speichern. Nach höchstens 10 Sekunden piept es mit
„pc-labor-01 – Festplatte 95 % (Hardlimit 90 %)“. Danach den Wert wieder auf
`72.5` setzen, der Test für die Mock-Daten erwartet genau ihn.

Nach Änderungen am Code den Server mit `Strg+C` beenden und neu starten.
Ein laufender Server kennt sonst nur den alten Stand.

Zu wissen:

- Browser spielen Töne erst nach einem Klick auf der Seite (Autoplay-Sperre).
  Nach „Seite aktualisieren“ ist der Ton darum wieder aus und muss neu
  eingeschaltet werden.
- Was schon beim Öffnen der Seite ein Problem war, piept nicht. Steigt nur
  der Wert (95 % → 96 %), piept es auch nicht, es ist dasselbe Problem. Wird
  aus soft hard, oder verschwindet ein Problem und kommt wieder, piept es.
- Liegt die Seite in einem Hintergrund-Tab, fragen manche Browser seltener
  nach. Der Ton kann dann bis zu etwa einer Minute später kommen.

### Backend (erste Version)

Das Backend nimmt Messungen per `POST /messwerte` an, prüft sie und speichert
sie in PostgreSQL. Das Frontend kann sie über `GET /clients` und
`GET /clients/<id>/messungen` im Format der Mock-Daten abfragen. Endpunkte,
Felder und Beispiele: [API.md](API.md).

```mermaid
flowchart LR
    CL[Client] -->|POST /messwerte| APP[src/backend/app.py<br/>pruefe_messung]
    FE[Frontend] -->|GET /clients| APP
    APP --> DB[src/backend/datenbank.py<br/>PostgresSpeicher]
    DB -->|SQL| PG[(PostgreSQL)]
```

Starten: siehe [API.md](API.md#starten). Eine Datenbank zum Ausprobieren
startet man mit Docker wie in [Tests](Tests.md#datenbanktests).

Noch nicht verbunden: Der Client sendet noch nichts (M4), und das Frontend
liest noch die Mock-Daten (`ApiDatenquelle` fehlt). Es gibt noch keine
Anmeldung: Jeder, der das Backend erreicht, kann Messwerte schicken.

Getestet am 15.12.2026 unter Linux (Python 3.14, PostgreSQL 17 in Docker):
alle Unit-Tests, alle Datenbanktests und ein Durchlauf von Hand mit `curl`.
Unter Windows noch nicht von Hand ausprobiert.

### Alarmstufen in `alarm.py`

| Stufe | Bedingung | Reaktion |
|---|---|---|
| `ok` | Wert ≤ Softlimit | nichts |
| `soft` | Softlimit < Wert ≤ Hardlimit | Ausgabe im Terminal + Eintrag in `alarm.log` |
| `hard` | Wert > Hardlimit | wie `soft` + E-Mail, falls Mail-Einstellungen übergeben wurden |

Format einer Meldung: `Datum Uhrzeit | Rechnername | Infotext | Wert`

### Parameter von `monitoring.py`

Vollständige Liste mit `python monitoring.py --help`. Die wichtigsten:

| Parameter | Standard | Bedeutung |
|---|---|---|
| `--check` | `all` | `disk`, `processes`, `users`, `system` oder `all` (alles zusammen) |
| `--pfad` | Wurzel des Laufwerks | Welches Dateisystem geprüft wird |
| `--disk-soft` / `--disk-hard` | 80 / 90 | Limits Plattenbelegung in % |
| `--processes-soft` / `--processes-hard` | 250 / 400 | Limits Prozessanzahl |
| `--logdatei` | `alarm.log` | Wohin Alarme geloggt werden |
| `--messdaten-logdatei` | `messdaten.log` | Wohin jeder Messwert geloggt wird (auch ohne Alarm) |
| `--mail-empfaenger` | – | Ohne Angabe keine Mail |
| `--intervall` | – | Sekunden zwischen zwei Messdurchläufen; ohne Angabe genau ein Durchlauf |
| `--durchlaeufe` | – | Anzahl der Durchläufe; ohne Angabe läuft es mit `--intervall` bis Strg+C |
| `--nutzer-logordner` | Logordner aus `pfade.py` | Wohin `benutzer.log` geschrieben wird |

Im Dauerbetrieb (`--intervall`) bricht ein Dateifehler (z. B. Log nicht
beschreibbar) nur den aktuellen Durchlauf ab; die Meldung steht im Terminal
(Fehlerausgabe). Ein einzelner Lauf ohne `--intervall` endet dagegen mit dem
Fehler, damit der Aufgabenplaner ihn als fehlgeschlagen erkennt.

### Mailversand lokal testen

Für Tests braucht man keinen echten Mailserver. Ein lokaler Testserver nimmt
Mails an und zeigt sie nur an, z. B. mit
[aiosmtpd](https://aiosmtpd.aio-libs.org/) (muss extra installiert werden):

```bash
python -m aiosmtpd -n -l localhost:1025
```

In einem zweiten Terminal (aus dem Hauptverzeichnis):

```bash
python -m experimente.mailtest
```

Oder mit dem echten Monitoring. Die sehr niedrigen Limits sorgen dafür, dass
das Hardlimit sicher überschritten wird:

```bash
python monitoring.py --check processes --processes-soft 1 --processes-hard 2 --mail-empfaenger admin@test.local --mail-port 1025 --kein-tls
```

`--kein-tls` ist nötig, weil der Testserver keine Verschlüsselung (STARTTLS)
anbietet. Ohne den Parameter wird keine Mail gesendet, und im Log steht
`STARTTLS extension not supported by server`.

#### Ergebnis des Tests (7. Dezember 2026)

Getestet unter Windows 11 (Python 3.12) und Linux (Python 3.13):

| Fall | Ergebnis |
|---|---|
| `python -m experimente.mailtest` | ✅ Mail kommt beim Testserver an |
| `monitoring.py` mit niedrigem Hardlimit und `--kein-tls` | ✅ Meldung im Terminal, Eintrag im Log, Mail mit dem Meldungstext kommt an |
| Wie oben, aber ohne `--kein-tls` | ✅ Kein Absturz, Fehler wird ausgegeben und geloggt |
| Wie oben, aber Testserver läuft nicht | ✅ Kein Absturz, Fehler „Verbindung verweigert“ wird ausgegeben und geloggt |

Nicht getestet: Versand über einen echten Mailserver mit TLS und Anmeldung.

Echte Zugangsdaten für Mailserver gehören **nie** ins Repository.

## Bekannte Baustellen

Diese Punkte sind beim Durchsehen aufgefallen. Sie eignen sich gut als Issues.
Bitte abhaken bzw. entfernen, wenn erledigt.

- [ ] `script-1.py` ist leer: löschen oder mit Inhalt füllen.
- [ ] `festplatten_schwellenwerte.py` führt beim Import sofort eine Messung aus
      (kein `if __name__ == "__main__":`).
- [ ] `plattenplatz_ermitteln()` in `monitoring.py` hat `C:/` als Standardpfad,
      das Kommandozeilenprogramm dagegen die Laufwerkswurzel des Systems. Die
      beiden sollten zusammenpassen.
- [ ] `system.py` und `KerneAuslesen.py` lesen teilweise dieselben Werte aus
      (CPU-Kerne). Klären, welches Skript wofür zuständig ist.
- [ ] Für `system.py` und `festplatten_schwellenwerte.py` gibt es keine Tests.
- [ ] Nicht alle Funktionen haben Docstrings.
- [ ] `verteilungsdiagramm.md` liegt im Hauptverzeichnis statt in `docs/`.
- [ ] Die CI testet nur unter Linux (Ubuntu). Laut
      [Entscheidung 0001](entscheidungen/0001-betriebssysteme.md) sollte auch
      Windows getestet werden.
- [ ] Die CI nutzt eine feste Python-Version. Im Team klären, welche Version
      alle lokal verwenden, und das als [Entscheidung](entscheidungen/README.md)
      festhalten.
- [ ] [Entscheidung 0003](entscheidungen/0003-regelmaessig-messen.md)
      (regelmäßig messen) ist nur vorgeschlagen: Aufgabenplaner des
      Betriebssystems für den Dauerbetrieb, `monitoring.py --intervall` nur für
      Tests. Annehmen oder ablehnen.
- [ ] Unter Linux gibt es noch keinen Autostart. Es fehlt eine Einrichtung per
      cron oder systemd-Timer, passend zu `mowato.py --install-autostart` unter
      Windows (Folge aus Entscheidung 0003).
- [ ] `sammler.systemdaten_ermitteln()` liefert unter Linux einen leeren
      Prozessornamen (`platform.processor()`). `monitoring.py --check system`
      zeigt deshalb „Prozessor: unbekannt“. Möglicher Ersatz:
      `platform.machine()`.
- [ ] `monitoring.py --intervall` meldet Dateifehler nur im Terminal
      (Fehlerausgabe). Läuft das Monitoring im Hintergrund, sieht sie niemand.
      Die Meldung sollte zusätzlich in ein Log geschrieben werden.
- [ ] Die Messschleife in `monitoring.py` (`--intervall`, `--durchlaeufe`,
      `--check users` und `--check system`) ist nur unter Linux von Hand
      getestet. Unter Windows ausprobieren.
- [ ] `ruff check` meldet in `tests/test_monitoring.py` eine unsortierte
      Import-Reihenfolge (Regel I001). Mit `ruff check --fix` beheben.
