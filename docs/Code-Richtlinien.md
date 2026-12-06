# Code-Richtlinien

Ziel: Jede Person im Team soll fremden Code genauso schnell verstehen wie den
eigenen. Die Regeln orientieren sich an [PEP 8](https://peps.python.org/pep-0008/),
dem offiziellen Python-Stil, und an dem, was im Projekt schon gut funktioniert.

## Sprache

- **Bezeichner, Kommentare, Docstrings und Ausgaben auf Deutsch**, so wie im
  bestehenden Code (`pruefe_wert`, `plattenplatz_ermitteln`).
- Keine Umlaute in Bezeichnern: `pruefe` statt `prüfe`, `groesse` statt
  `größe`. In Texten und Kommentaren sind Umlaute erlaubt.
- Englisch nur, wenn ein Fachbegriff üblich ist (`log`, `client`, `server`).

## Benennung

| Was | Stil | Beispiel |
|---|---|---|
| Funktionen, Variablen | `klein_mit_unterstrich` | `prozessanzahl_ermitteln`, `logdatei` |
| Konstanten | `GROSS_MIT_UNTERSTRICH` | `SOFTLIMIT`, `HARD` |
| Klassen | `GrossGeschrieben` | `MessErgebnis` |
| Dateien / Module | `klein_mit_unterstrich.py` | `festplatten_schwellenwerte.py` |

Funktionsnamen beschreiben eine Tätigkeit (`ermitteln`, `pruefen`,
`schreibe_log`). Namen wie `test1`, `x` oder `script-1` vermeiden.

## Aufbau einer Funktion

- Eine Funktion macht **eine** Sache. Messen, Prüfen und Ausgeben sind
  getrennte Aufgaben. Gutes Vorbild: `alarm.py`.
- Jede Funktion bekommt einen Docstring, der in einem Satz sagt, was sie tut:
  ```python
  def pruefe_wert(wert, softlimit, hardlimit):
      """Vergleicht einen Wert mit den Grenzwerten und gibt die Stufe zurück."""
  ```
- Werte, die sich ändern können (Pfade, Limits, Server), werden als Parameter
  übergeben und nicht fest im Code eingetragen.
- Funktionen geben ihr Ergebnis mit `return` zurück. Das macht sie testbar.

## Aufbau eines Skripts

- Imports stehen oben: erst Standardbibliothek, dann externe Pakete
  (`psutil`), dann eigene Module, jeweils durch eine Leerzeile getrennt.
- Code, der beim Starten laufen soll, steht unter
  `if __name__ == "__main__":`. Sonst läuft er schon, wenn ein anderes Modul
  oder ein Test die Datei nur importiert.
- Beim Import keine Ordner anlegen und keine Dateien öffnen.

## Betriebssysteme

Das Projekt soll später auf mehreren Clients laufen. Deshalb:

- Pfade mit `os.path.join` oder `pathlib` bauen, nicht mit `\` oder `/` von Hand.
- Feste Windows-Pfade wie `C:\Logs` vermeiden oder als Standardwert eines
  Parameters anbieten.
- Wenn etwas nur auf einem System funktioniert, steht das im Docstring und in
  der [Bestandsaufnahme](Bestandsaufnahme.md).

## Ausgaben und Logging

- `print` für Ausgaben, die der Mensch am Terminal sehen soll.
- Logdateien für alles, was später nachvollziehbar sein muss.
- Logdateien werden nicht committet (`*.log` steht in `.gitignore`).

## Fehlerbehandlung

- Nur Fehler abfangen, die man sinnvoll behandeln kann, und dann konkret
  (`except OSError`), nicht `except:` oder `except Exception:` ohne Grund.
- Ein Fehler darf nicht stillschweigend verschwinden: mindestens loggen.
  Vorbild: `alarm_pruefen` loggt, wenn der Mailversand scheitert.

## Geheimnisse

- Passwörter, Tokens und echte Mailadressen gehören nie in den Code, nicht in
  Commits und nicht in Issues.
- Später: Konfiguration über Umgebungsvariablen oder eine `.env`-Datei, die
  nicht committet wird. Eine Beispieldatei `.env.example` ohne echte Werte darf
  ins Repository.
- Versehentlich committet? Sofort im Team melden. Das Passwort muss dann
  geändert werden, Löschen im nächsten Commit reicht nicht.

## Neue Abhängigkeiten

Eine neue Bibliothek kommt nur nach kurzer Absprache im Team in die
`requirements.txt`. Im Pull Request steht, wofür sie gebraucht wird.
