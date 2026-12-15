# Tests

Tests sind kleine Programme, die prüfen, ob unser Code das tut, was er soll.
Sie laufen bei jedem Push automatisch auf GitHub (CI). Ist ein Test rot, wird
nicht gemergt.

## Tests ausführen

```bash
python -m pytest            # alle Tests
python -m pytest -v         # mit Namen jedes einzelnen Tests
python -m pytest tests/test_alarm.py                 # nur eine Datei
python -m pytest -k hardlimit                        # nur Tests mit "hardlimit" im Namen
```

## Wo Tests liegen

```text
tests/
├── conftest.py              Beispiel-Messwerte für die Client-Tests (Fixture)
├── test_agent.py
├── test_alarm.py
├── test_ausgabe.py
├── test_autostart.py
├── test_client_konfiguration.py   Name: siehe Ausnahme unten
├── test_client_pruefung.py        Name: siehe Ausnahme unten
├── test_integration.py      Integrationstests: Agent sendet an echtes Backend
├── test_messung.py
├── test_nachricht.py
├── test_pfade.py
├── test_qs_grenzwerte.py
├── test_speicher.py
├── test_temperatur.py
├── test_versand.py
├── backend/                 Tests für src/backend/ (Prüfung, Endpunkte, Datenbank)
└── frontend/                Tests für src/frontend/ (Datenquelle, Status)
```

Regel: Zu `modulname.py` gehört `tests/test_modulname.py`. Testfunktionen
beginnen mit `test_`, sonst findet pytest sie nicht.

Ausnahme: Jeder Dateiname einer Testdatei darf nur **einmal** vorkommen. Die
Testordner haben keine `__init__.py`, darum kennt pytest eine Testdatei nur
unter ihrem Namen. Zwei Dateien `test_app.py` (Frontend und Backend) ergeben
den Fehler `import file mismatch`. Deshalb heißt der Test zu
`src/backend/app.py` `tests/backend/test_backend_app.py`, und die Tests zu
`src/client/konfiguration.py` und `src/client/pruefung.py` heißen
`test_client_konfiguration.py` und `test_client_pruefung.py`.

## Unit-Tests und Integrationstests

| | Unit-Test | Integrationstest |
|---|---|---|
| Prüft | eine einzelne Funktion | mehrere Module im Zusammenspiel |
| Beispiel | `pruefe_wert(85, 80, 95) == SOFT` | `agent.main(["lauf", ...])` misst wirklich → echtes Backend nimmt die Messung an |
| Ersetzt durch Attrappen | alles, was die Funktion nicht selbst ist | nur die Ränder: Datenbank des Backends und Temperatursensor |
| Datei | `test_alarm.py`, `test_messung.py` | `test_integration.py` |

Unit-Tests finden schnell, *welche* Funktion kaputt ist. Integrationstests
finden Fehler, die erst entstehen, wenn Teile zusammengesteckt werden, z. B.
ein Feld, das der Agent anders schreibt, als das Backend es erwartet.

Im Integrationstest läuft die echte Funktion `sende_email`. Nur der Mailserver
ist durch die Klasse `FalscherSmtpServer` ersetzt: Sie verschickt nichts,
merkt sich aber jede Mail, damit der Test Empfänger und Betreff prüfen kann.
Einen echten lokalen SMTP-Server nutzen wir hier nicht, weil das eine neue
Abhängigkeit und einen offenen Netzwerk-Port bräuchte. Von Hand geht das mit
`experimente/mailtest.py` (siehe [Bestandsaufnahme](Bestandsaufnahme.md)).

In der CI laufen beide Arten als eigene Schritte. So sieht man auf GitHub
sofort, ob Unit- oder Integrationstests rot sind:

```bash
python -m pytest --ignore=tests/test_integration.py   # nur Unit-Tests
python -m pytest tests/test_integration.py            # nur Integrationstests
```

## Datenbanktests

`tests/backend/test_datenbank.py` prüft `src/backend/datenbank.py` gegen eine
echte PostgreSQL-Datenbank. Die Tests laufen nur, wenn die Umgebungsvariable
`MOWATO_TEST_DATENBANK_URL` gesetzt ist, sonst überspringt pytest sie (`s` in
der Ausgabe). In der Linux-CI startet GitHub dafür eine leere Datenbank, unter
Windows werden sie übersprungen.

**Achtung:** Die Tests löschen vor jedem Test die Tabellen. Nur eine leere
Test-Datenbank angeben, nie eine mit echten Daten.

Lokal geht das mit [Docker](https://docs.docker.com/get-started/):

```bash
# Test-Datenbank starten (läuft im Hintergrund)
docker run -d --rm --name mowato-test-db -e POSTGRES_USER=mowato -e POSTGRES_PASSWORD=nur-zum-testen -e POSTGRES_DB=mowato_test -p 127.0.0.1:55432:5432 postgres:17

# Linux
export MOWATO_TEST_DATENBANK_URL=postgresql://mowato:nur-zum-testen@127.0.0.1:55432/mowato_test
# Windows (PowerShell)
$env:MOWATO_TEST_DATENBANK_URL = "postgresql://mowato:nur-zum-testen@127.0.0.1:55432/mowato_test"

python -m pytest tests/backend

# Test-Datenbank stoppen (--rm löscht sie dabei)
docker stop mowato-test-db
```

Das Passwort `nur-zum-testen` ist Absicht: Die Datenbank ist nur von diesem
Rechner aus erreichbar und wird beim Stoppen gelöscht. Für echte Datenbanken
gilt das nicht.

Alle anderen Backend-Tests brauchen keine Datenbank. Dort bekommt die App mit
`erstelle_app(speicher)` einen `FalscherSpeicher`, der alles in einer Liste
hält. Das ist dasselbe Muster wie `mail_sender` in `alarm.py`.

## Aufbau eines Tests

Jeder Test folgt dem Muster **Vorbereiten – Ausführen – Prüfen**:

```python
def test_wert_zwischen_soft_und_hardlimit_ist_soft():
    # Vorbereiten: hier nicht nötig, die Werte stehen direkt im Aufruf
    # Ausführen
    ergebnis = pruefe_wert(85, 80, 95)
    # Prüfen
    assert ergebnis == SOFT
```

Der Testname beschreibt das erwartete Verhalten als Satz. Wenn der Test
fehlschlägt, weiß man so sofort, was kaputt ist.

## Was testen?

Für jede Funktion mindestens:

- den **Normalfall** (typischer Wert),
- die **Grenzfälle** (Wert genau auf dem Limit, 0, leere Liste),
- den **Fehlerfall** (ungültige Eingabe, z. B. Softlimit > Hardlimit).

Gutes Vorbild ist `tests/test_alarm.py`.

## Werkzeuge aus pytest, die wir schon nutzen

| Werkzeug | Wofür | Beispiel im Projekt |
|---|---|---|
| `pytest.raises` | Prüfen, dass ein Fehler geworfen wird | `test_softlimit_groesser_hardlimit_ist_fehler` |
| `tmp_path` | Temporärer Ordner, z. B. für Logdateien. Wird danach gelöscht. | `test_softlimit_schreibt_log_aber_keine_mail` |
| `monkeypatch` | Eine Funktion im Test durch eine Attrappe ersetzen, z. B. `psutil.disk_usage` | `test_plattenplatz_ueber_hardlimit_loest_log_und_mail_aus` |
| `capsys` | Prüfen, was mit `print` ausgegeben wurde | `test_plattenplatz_ermitteln_defaults_to_c_drive` |

## Warum Attrappen (Mocks)?

Echte Messwerte ändern sich ständig: Die Festplatte ist mal zu 40 %, mal zu
95 % voll. Ein Test muss aber immer gleich ausgehen. Deshalb ersetzen wir
`psutil` im Test durch eine Attrappe, die einen festen Wert liefert.

Genauso beim Mailversand: Tests sollen keine echten Mails verschicken. Darum
hat `alarm_pruefen` den Parameter `mail_sender`, dem der Test eine eigene
Funktion übergibt.

**Merksatz:** Wenn sich eine Funktion schwer testen lässt, ist das oft ein
Hinweis, dass sie zu viel auf einmal macht oder Werte fest eingebaut hat.

## Checkliste für neue Tests

- [ ] Testdatei heißt `test_<modul>.py` und liegt in `tests/`.
- [ ] Testname beschreibt das Verhalten.
- [ ] Normalfall, Grenzfall und Fehlerfall abgedeckt.
- [ ] Keine echten Dateien außerhalb von `tmp_path`, keine echten Mails, kein
      Netzwerk.
- [ ] Der Test schlägt fehl, wenn man den Code absichtlich kaputt macht.
      (Einmal ausprobieren!)
