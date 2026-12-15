# Bestandsaufnahme: Was gibt es schon?

Stand: Dezember 2026. Bitte aktualisieren, wenn Skripte hinzukommen, sich
ändern oder verschoben werden.

## Überblick

```mermaid
flowchart LR
    START[mowato.py] --> AG[src/client/agent.py]
    AG --> ME[messung.py]
    ME --> TE[temperatur.py]
    AG --> NA[nachricht.py]
    AG --> PR[pruefung.py]
    PR --> AL[alarm.py]
    AL -->|schreibt| LOG[(logs/alarm.log)]
    AL -.->|bei Hardlimit| SMTP[SMTP-Server]
    AG --> VE[versand.py]
    VE -->|POST /messwerte| BE[Backend]
    VE --> SP[speicher.py]
    SP -->|nicht erreichbar| PU[(puffer/)]
    AG --> KO[konfiguration.py]
    KO -->|liest| CFG[(config.json)]
    AG --> AU[autostart.py]
    AU -.-> TASK[Aufgabenplanung / systemd-Timer]
    MT[experimente/mailtest.py] --> AL
```

Der Agent ist ein Programm mit einem Einstieg (`python mowato.py`). Er misst
alles, prüft die Grenzwerte und sendet an das Backend. Kommt eine Messung
nicht an, puffert er sie und schickt sie beim nächsten Lauf nach.

## Module und Skripte

| Datei | Zweck | Aufruf | Plattform | Tests |
|---|---|---|---|---|
| `src/client/alarm.py` | Zweistufiges Alarmsystem: Wert gegen Soft- und Hardlimit prüfen, Meldung loggen, bei Hardlimit E-Mail senden | Wird von anderen Modulen importiert | alle | ✅ `tests/test_alarm.py`, `tests/test_qs_grenzwerte.py` |
| `mowato.py` | Startdatei des Agenten im Hauptverzeichnis | `python mowato.py --help` | Windows und Linux | ✅ über `tests/test_integration.py` |
| `src/client/agent.py` | Kommandozeile und Ablauf: `messen` (anzeigen), `lauf` (messen, prüfen, senden; mit `--intervall` wiederholt), `konfiguration`, `autostart einrichten/entfernen`; Exit-Code 0 gesendet, 1 gepuffert/abgelehnt, 2 Fehler | `python mowato.py lauf` | Windows und Linux | ✅ `tests/test_agent.py`, `tests/test_integration.py` |
| `src/client/messung.py` | Erfasst alle Messwerte: System, CPU (gesamt, je Kern, Frequenz, Lastdurchschnitt), RAM und Swap, echte Festplatten (ohne Snap/CD), Netzwerk, Prozesse mit korrekter CPU-Last, Benutzer, Laufzeit, Akku | Wird importiert | Windows und Linux | ✅ `tests/test_messung.py` |
| `src/client/temperatur.py` | Temperaturen über psutil (Linux) bzw. LibreHardwareMonitor (Windows); höchster CPU-Wert als `cpu_grad` | Wird importiert | Windows (meist ohne CPU-Wert, siehe unten) und Linux | ✅ `tests/test_temperatur.py` |
| `src/client/nachricht.py` | Baut die Nachricht im API-Format; `festplatte_prozent` ist das vollste Laufwerk; alles Weitere unter `details` | Wird importiert | alle | ✅ `tests/test_nachricht.py` (prüft auch gegen `pruefe_messung` des Backends) |
| `src/client/pruefung.py` | Übergibt jeden Messwert mit Grenzwert an `alarm.py` | Wird importiert | alle | ✅ `tests/test_client_pruefung.py` |
| `src/client/versand.py` | Sendet per HTTP (`urllib`) mit Bearer-Schlüssel; sendet erst den Puffer, dann die neue Messung; puffert bei Netzwerkfehler, 401/403 und 5xx, verwirft bei 400 | Wird importiert | alle | ✅ `tests/test_versand.py`, `tests/test_integration.py` |
| `src/client/speicher.py` | Schreibt JSON atomar; Puffer mit einer Datei je Messung, höchstens eine Woche (10 080 Dateien) | Wird importiert | alle | ✅ `tests/test_speicher.py` |
| `src/client/konfiguration.py` | Liest `config.json`, ergänzt Standardwerte, meldet Tippfehler in Einstellungsnamen | Wird importiert | alle | ✅ `tests/test_client_konfiguration.py` |
| `src/client/autostart.py` | Windows-Aufgabe `MoWaTo-Agent` (jede Minute, ohne Adminrechte) bzw. systemd-Timer `mowato-agent.timer` | `python mowato.py autostart einrichten` | Windows und Linux | ✅ `tests/test_autostart.py` (nur Befehle und Dateien, nicht echt eingerichtet) |
| `src/client/ausgabe.py` | Lesbare Terminalausgabe der Messwerte | Wird importiert | alle | ✅ `tests/test_ausgabe.py` |
| `src/client/pfade.py` | Benutzerbezogener Datenordner unter Windows und Linux | Wird importiert | Windows und Linux | ✅ `tests/test_pfade.py` |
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

Der Datenordner kommt aus `src/client/pfade.py`: unter Windows
`%LOCALAPPDATA%\MoWaTo\`, unter Linux `$XDG_STATE_HOME/MoWaTo/` (sonst
`~/.local/state/MoWaTo/`). Mit `--datenordner` lässt er sich ändern. Darin:

| Datei / Ordner | Inhalt |
|---|---|
| `config.json` | Einstellungen (optional, anlegen mit `python mowato.py konfiguration`) |
| `messwerte.json` | Letzte Messung, wie sie ans Backend ging (wird jedes Mal überschrieben) |
| `puffer/` | Messungen, die noch nicht beim Backend angekommen sind |
| `logs/agent.log` | Was jeder Lauf getan hat, Fehler mit Traceback |
| `logs/alarm.log` | Überschrittene Grenzwerte |

`python mowato.py autostart einrichten` startet den Lauf jede Minute
([Entscheidung 0003](entscheidungen/0003-regelmaessig-messen.md)): unter
Windows als Aufgabe `MoWaTo-Agent` mit `pythonw.exe` (kein Fenster), unter
Linux als systemd-Timer des Benutzers. Beide laufen ohne Administratorrechte
([Entscheidung 0009](entscheidungen/0009-agent-client-id-rechte-festplatte.md))
und nur, solange der Benutzer angemeldet ist. Unter Linux hilft
`loginctl enable-linger`, damit der Timer auch ohne Anmeldung läuft. Die alte
Aufgabe `MoWaTo-Monitoring` wird beim Einrichten entfernt.

Temperatur unter Windows: Ohne Administratorrechte liefert Windows meist keine
CPU-Temperatur. Dann ist `temperatur_grad` `null`, und der Grund steht unter
`details.temperatur.hinweis`.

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

Der Agent sendet seine Messungen an `POST /messwerte` (`src/client/versand.py`). Noch nicht verbunden: Das Frontend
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

### Befehle und Einstellungen des Agenten

Vollständige Hilfe mit `python mowato.py --help` und z. B.
`python mowato.py lauf --help`.

| Befehl | Bedeutung |
|---|---|
| `python mowato.py messen` | Einmal messen und lesbar anzeigen, nichts senden |
| `python mowato.py messen --json` | Die Nachricht anzeigen, wie sie ans Backend ginge |
| `python mowato.py lauf` | Einmal messen, prüfen, speichern und senden |
| `python mowato.py lauf --intervall 60` | Jede Minute, bis Strg+C (zum Vorführen) |
| `python mowato.py lauf --intervall 5 --durchlaeufe 3` | Dreimal im Abstand von 5 Sekunden |
| `python mowato.py lauf --backend-url http://…:5001` | Anderes Backend als in `config.json` |
| `python mowato.py konfiguration` | `config.json` mit Standardwerten anlegen und anzeigen |
| `python mowato.py autostart einrichten` / `entfernen` | Hintergrundlauf jede Minute an- oder abschalten |

Einstellungen in `config.json` (fehlende Einträge haben den Standardwert):

| Einstellung | Standard | Bedeutung |
|---|---|---|
| `backend_url` | `http://127.0.0.1:5001` | Adresse des Backends |
| `client_schluessel` | `null` | Schlüssel für die Anmeldung, muss zu `MOWATO_CLIENT_SCHLUESSEL` im Backend passen. **Geheim** |
| `client_id` | `null` = Rechnername | Name, unter dem der Client im Frontend erscheint |
| `prozesslimit` | 5 | Wie viele Prozesse je Liste (CPU, RAM) mitgeschickt werden |
| `grenzwerte` | wie im Frontend (`status.py`), Temperatur 80 / 90 °C | Soft- und Hardlimit je Messwert, z. B. `{"cpu_prozent": {"softlimit": 70, "hardlimit": 90}}` |
| `mail` | `null` = keine Mail | Einstellungen wie bei `alarm.sende_email`: `server`, `port`, `tls`, `absender`, `empfaenger`, optional `benutzer`, `passwort` |

Die Temperaturgrenzen 80 / 90 °C sind ein erster Vorschlag und noch nicht
beschlossen.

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

Oder mit dem echten Agenten. Dazu in einem eigenen Datenordner eine
`config.json` anlegen, deren sehr niedrige Limits das Hardlimit sicher
überschreiten:

```json
{
  "grenzwerte": {"prozessanzahl": {"softlimit": 1, "hardlimit": 2}},
  "mail": {"server": "localhost", "port": 1025, "tls": false,
           "absender": "agent@test.local", "empfaenger": "admin@test.local"}
}
```

```bash
python mowato.py --datenordner mailtest lauf
```

`"tls": false` ist nötig, weil der Testserver keine Verschlüsselung
(STARTTLS) anbietet. Sonst wird keine Mail gesendet, und im Log steht
`STARTTLS extension not supported by server`.

#### Ergebnis des Tests (7. Dezember 2026)

Getestet unter Windows 11 (Python 3.12) und Linux (Python 3.13):

| Fall | Ergebnis |
|---|---|
| `python -m experimente.mailtest` | ✅ Mail kommt beim Testserver an |
| damaliges `monitoring.py` mit niedrigem Hardlimit und `--kein-tls` | ✅ Meldung im Terminal, Eintrag im Log, Mail mit dem Meldungstext kommt an |
| Wie oben, aber ohne `--kein-tls` | ✅ Kein Absturz, Fehler wird ausgegeben und geloggt |
| Wie oben, aber Testserver läuft nicht | ✅ Kein Absturz, Fehler „Verbindung verweigert“ wird ausgegeben und geloggt |

Nicht getestet: Versand über einen echten Mailserver mit TLS und Anmeldung.

Echte Zugangsdaten für Mailserver gehören **nie** ins Repository.

## Bekannte Baustellen

Diese Punkte sind beim Durchsehen aufgefallen. Sie eignen sich gut als Issues.
Bitte abhaken bzw. entfernen, wenn erledigt.

- [ ] Nicht alle Funktionen haben Docstrings.
- [ ] `verteilungsdiagramm.md` liegt im Hauptverzeichnis statt in `docs/`.
- [ ] Die CI testet nur unter Linux (Ubuntu). Laut
      [Entscheidung 0001](entscheidungen/0001-betriebssysteme.md) sollte auch
      Windows getestet werden.
- [ ] Die CI nutzt eine feste Python-Version. Im Team klären, welche Version
      alle lokal verwenden, und das als [Entscheidung](entscheidungen/README.md)
      festhalten.
- [ ] Der neue Agent ist nur unter Linux von Hand ausprobiert. Unter Windows
      `python mowato.py messen` und `autostart einrichten` testen (die CI
      prüft unter Windows nur die automatischen Tests).
- [ ] `autostart einrichten` ist nur mit Attrappen getestet, nicht echt auf
      einem Rechner eingerichtet.
- [ ] Bei überschrittenem Hardlimit schickt jeder Lauf eine Mail, also bis zu
      einer pro Minute. Eine Sperrzeit („höchstens eine Mail pro Stunde“) fehlt.
