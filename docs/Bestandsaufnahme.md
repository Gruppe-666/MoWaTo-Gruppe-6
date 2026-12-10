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

    BA[BenutzerAuslesen.py] -->|schreibt| L1[(benutzer.log)]
    KA[KerneAuslesen.py] -->|schreibt| L2[(C:\Logs\kerne.log)]
    SY[system.py] -->|gibt aus| T[Terminal]
    AZ[src/client/aktivitaetszeit.py] -->|gibt aus| T
    TA[src/client/temperatur_auslesen.py] -->|gibt aus| T
```

Links: die zusammenhängenden Module mit Tests. Rechts: eigenständige Skripte,
die noch nicht an das Alarmsystem angebunden sind.

## Module und Skripte

| Datei | Zweck | Aufruf | Plattform | Tests |
|---|---|---|---|---|
| `alarm.py` | Zweistufiges Alarmsystem: Wert gegen Soft- und Hardlimit prüfen, Meldung loggen, bei Hardlimit E-Mail senden | Wird von anderen Modulen importiert | alle | ✅ `tests/test_alarm.py` |
| `monitoring.py` | Plattenplatz und Prozessanzahl messen und ans Alarmsystem geben; Kommandozeilenparameter | `python monitoring.py --help` | alle | ✅ `tests/test_monitoring.py` |
| `festplatten_schwellenwerte.py` | Kleines Beispiel: Festplatte mit festen Limits (80/90 %) prüfen | `python festplatten_schwellenwerte.py` | nur Windows (nutzt Standardpfad `C:/`) | ❌ |
| `BenutzerAuslesen.py` | Angemeldete Benutzer überwachen, An- und Abmeldungen loggen; läuft als Hintergrundprozess | `python BenutzerAuslesen.py` / `--stop` / `--logdatei` | Windows und Linux | ✅ `tests/test_benutzerauslesen.py` |
| `KerneAuslesen.py` | Anzahl physischer und logischer CPU-Kerne ausgeben und loggen | `python KerneAuslesen.py` | nur Windows (Logpfad) | ❌ |
| `system.py` | Systeminfos ausgeben: OS, CPU, RAM, Festplatte, Akku | `python system.py` | alle | ❌ |
| `src/client/aktivitaetszeit.py` | Startzeit und bisherige Laufzeit des Geräts ausgeben | `python src/client/aktivitaetszeit.py` | alle (über `psutil`) | ✅ `tests/test_aktivitaetszeit.py` |
| `src/client/temperatur_auslesen.py` | CPU- und GPU-Temperatursensoren über PyLibreHardwareMonitor auslesen; erhöhte PowerShell bleibt unsichtbar, UAC-Abfrage sichtbar; Messwerte erscheinen im ursprünglichen Terminal | `python src/client/temperatur_auslesen.py` | Windows | ✅ `tests/test_temperatur_auslesen.py` |
| `src/client/mowato.py` | Sammelt alle geplanten lokalen Messwerte; kann unter Windows eine erhöhte, fensterlose geplante Aufgabe einrichten, die nach der Benutzeranmeldung jede Minute dieselbe JSON-Datei mit dem neuesten Stand überschreibt | `python src/client/mowato.py --install-autostart` | alle; Temperatur je nach Sensorunterstützung | ✅ `tests/test_mowato.py` |

Die aktuelle JSON-Datei liegt standardmäßig unter
`%LOCALAPPDATA%\MoWaTo\messwerte.json`. `--install-autostart` richtet die
Windows-Aufgabe ein und startet sie sofort. Die Aufgabe läuft mit höchsten
Rechten, benötigt beim Einrichten eine einmalige UAC-Bestätigung und wird bei
jedem Benutzer-Login aktiv; sie startet danach jede Minute einen kurzen
Messlauf. Die JSON-Datei wird überschrieben, es entsteht keine Messhistorie.
| `script-1.py` | Leere Datei | – | – | – |
| `experimente/mailtest.py` | Testet den Mailversand gegen einen lokalen SMTP-Testserver (Port 1025) | siehe unten | alle | – |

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

Echte Zugangsdaten für Mailserver gehören **nie** ins Repository.

## Bekannte Baustellen

Diese Punkte sind beim Durchsehen aufgefallen. Sie eignen sich gut als Issues.
Bitte abhaken bzw. entfernen, wenn erledigt.

- [ ] `script-1.py` ist leer: löschen oder mit Inhalt füllen.
- [ ] `KerneAuslesen.py` schreibt fest nach `C:\Logs` und legt den Log-Ordner
      schon beim Import an. Das hindert Linux und erschwert Tests.
- [ ] `KerneAuslesen.py` legt den Log-Ordner schon beim Import an, nicht erst
      beim Ausführen. Das erschwert Tests.
- [ ] `festplatten_schwellenwerte.py` führt beim Import sofort eine Messung aus
      (kein `if __name__ == "__main__":`).
- [ ] `plattenplatz_ermitteln()` in `monitoring.py` hat `C:/` als Standardpfad,
      das Kommandozeilenprogramm dagegen die Laufwerkswurzel des Systems. Die
      beiden sollten zusammenpassen.
- [ ] `system.py` und `KerneAuslesen.py` lesen teilweise dieselben Werte aus
      (CPU-Kerne). Klären, welches Skript wofür zuständig ist.
- [ ] Für `system.py`, `KerneAuslesen.py` und
      `festplatten_schwellenwerte.py` gibt es keine Tests.
- [ ] Nicht alle Funktionen haben Docstrings.
- [ ] `verteilungsdiagramm.md` liegt im Hauptverzeichnis statt in `docs/`.
- [ ] Die CI testet nur unter Linux (Ubuntu). Laut
      [Entscheidung 0001](entscheidungen/0001-betriebssysteme.md) sollte auch
      Windows getestet werden.
- [ ] Die CI nutzt eine feste Python-Version. Im Team klären, welche Version
      alle lokal verwenden, und das als [Entscheidung](entscheidungen/README.md)
      festhalten.
