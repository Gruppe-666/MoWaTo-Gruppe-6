# Bestandsaufnahme: Was gibt es schon?

Stand: Dezember 2026. Bitte aktualisieren, wenn Skripte hinzukommen, sich
ändern oder verschoben werden.

## Überblick

```mermaid
flowchart LR
    FS[festplatten_schwellenwerte.py] --> MON[monitoring.py]
    FS --> AL[alarm.py]
    MON --> AL
    AL -->|schreibt| LOG[(alarm.log)]
    AL -.->|bei Hardlimit| SMTP[SMTP-Server]
    MT[experimente/mailtest.py] --> AL

    BA[BenutzerAuslesen.py] -->|schreibt| L1[(C:\Logs\benutzer.log)]
    KA[KerneAuslesen.py] -->|schreibt| L2[(C:\Logs\kerne.log)]
    SY[system.py] -->|gibt aus| T[Terminal]
```

Links: die zusammenhängenden Module mit Tests. Rechts: eigenständige Skripte,
die noch nicht an das Alarmsystem angebunden sind.

## Module und Skripte

| Datei | Zweck | Aufruf | Plattform | Tests |
|---|---|---|---|---|
| `alarm.py` | Zweistufiges Alarmsystem: Wert gegen Soft- und Hardlimit prüfen, Meldung loggen, bei Hardlimit E-Mail senden | Wird von anderen Modulen importiert | alle | ✅ `tests/test_alarm.py` |
| `monitoring.py` | Plattenplatz und Prozessanzahl messen und ans Alarmsystem geben; Kommandozeilenparameter | `python monitoring.py --help` | alle | ✅ `tests/test_monitoring.py`, `tests/test_integration.py` |
| `festplatten_schwellenwerte.py` | Kleines Beispiel: Festplatte mit festen Limits (80/90 %) prüfen | `python festplatten_schwellenwerte.py` | nur Windows (nutzt Standardpfad `C:/`) | ❌ |
| `BenutzerAuslesen.py` | Angemeldete Benutzer überwachen, An- und Abmeldungen loggen; läuft als Hintergrundprozess | `python BenutzerAuslesen.py` / `--stop` | nur Windows | ❌ |
| `KerneAuslesen.py` | Anzahl physischer und logischer CPU-Kerne ausgeben und loggen | `python KerneAuslesen.py` | nur Windows (Logpfad) | ❌ |
| `system.py` | Systeminfos ausgeben: OS, CPU, RAM, Festplatte, Akku | `python system.py` | alle | ❌ |
| `script-1.py` | Leere Datei | – | – | – |
| `experimente/mailtest.py` | Testet den Mailversand gegen einen lokalen SMTP-Testserver (Port 1025) | siehe unten | alle | – |
| `src/frontend/datenquelle.py` | `MockDatenquelle`: liefert dem Frontend Clients und Messungen aus `mockdaten.json` (`hole_clients()`, `hole_verlauf(client_id)`) | Wird vom Frontend importiert | alle | ✅ `tests/frontend/test_datenquelle.py` |
| `src/frontend/mockdaten.json` | Erfundene Clients und Messungen, enthält alle Testfälle aus dem [Frontend-Plan](Frontend-Plan.md#fälle-die-in-den-mock-daten-vorkommen-müssen) | – | – | ✅ geprüft in `tests/frontend/test_status.py` |
| `src/frontend/status.py` | Status je Messung und Client berechnen (über `pruefe_wert()` aus `alarm.py`), offline erkennen; vorläufige Grenzwerte | Wird vom Frontend importiert | alle | ✅ `tests/frontend/test_status.py` |

### Frontend (in Arbeit)

Das Frontend wird nach dem [Frontend-Plan](Frontend-Plan.md) gebaut. Es gibt
bisher nur die Teile, die nicht vom Web-Framework abhängen: Datenquelle und
Status-Logik. Eine Seite, die man im Browser öffnen kann, gibt es noch nicht.

```mermaid
flowchart LR
    ST[src/frontend/status.py] --> AL[alarm.py<br/>pruefe_wert]
    DQ[src/frontend/datenquelle.py] -->|liest| MD[(mockdaten.json)]
```

Mock-Daten ändern: `src/frontend/mockdaten.json` bearbeiten und danach
`python -m pytest tests/frontend` ausführen. Ein Test prüft, dass weiterhin
alle Fälle aus dem Plan vorkommen.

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
| `--check` | `all` | `disk`, `processes` oder `all` |
| `--pfad` | Wurzel des Laufwerks | Welches Dateisystem geprüft wird |
| `--disk-soft` / `--disk-hard` | 80 / 90 | Limits Plattenbelegung in % |
| `--processes-soft` / `--processes-hard` | 250 / 400 | Limits Prozessanzahl |
| `--logdatei` | `alarm.log` | Wohin geloggt wird |
| `--mail-empfaenger` | – | Ohne Angabe keine Mail |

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
- [ ] `BenutzerAuslesen.py` und `KerneAuslesen.py` schreiben fest nach
      `C:\Logs` und laufen deshalb nur unter Windows. `BenutzerAuslesen.py`
      nutzt außerdem `taskkill` und Windows-Prozessflags. Ziel ist Windows
      und Linux. Der Logpfad sollte
      einstellbar sein.
- [ ] `KerneAuslesen.py` und `BenutzerAuslesen.py` legen den Log-Ordner schon
      beim Import an, nicht erst beim Ausführen. Das erschwert Tests.
- [ ] `festplatten_schwellenwerte.py` führt beim Import sofort eine Messung aus
      (kein `if __name__ == "__main__":`).
- [ ] `plattenplatz_ermitteln()` in `monitoring.py` hat `C:/` als Standardpfad,
      das Kommandozeilenprogramm dagegen die Laufwerkswurzel des Systems. Die
      beiden sollten zusammenpassen.
- [ ] `system.py` und `KerneAuslesen.py` lesen teilweise dieselben Werte aus
      (CPU-Kerne). Klären, welches Skript wofür zuständig ist.
- [ ] Für `system.py`, `KerneAuslesen.py`, `BenutzerAuslesen.py` und
      `festplatten_schwellenwerte.py` gibt es keine Tests.
- [ ] Nicht alle Funktionen haben Docstrings.
- [ ] `verteilungsdiagramm.md` liegt im Hauptverzeichnis statt in `docs/`.
- [ ] Die CI testet nur unter Linux (Ubuntu). Laut
      [Entscheidung 0001](entscheidungen/0001-betriebssysteme.md) sollte auch
      Windows getestet werden.
- [ ] Die CI nutzt eine feste Python-Version. Im Team klären, welche Version
      alle lokal verwenden, und das als [Entscheidung](entscheidungen/README.md)
      festhalten.
