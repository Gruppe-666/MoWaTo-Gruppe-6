# MoWaTo-Gruppe-6
Dies ist ein Monitoring Warn Tool von der Gruppe 6

[![CI](https://github.com/Gruppe-666/MoWaTo-Gruppe-6/actions/workflows/ci.yml/badge.svg)](https://github.com/Gruppe-666/MoWaTo-Gruppe-6/actions/workflows/ci.yml)

## Aufbau

| Datei | Aufgabe |
|---|---|
| `alarm.py` | Zweistufiges Alarmsystem: prüft einen Wert gegen Soft- und Hardlimit, schreibt Warnungen ins Log und sendet bei Hardlimit eine E-Mail |
| `monitoring.py` | Erfasst Messwerte (Plattenplatz, Prozessanzahl), übergibt sie mit Limits und Meldungstext an `alarm` und wertet die Kommandozeilenparameter aus |
| `tests/` | Automatisierte Tests (pytest), laufen bei jedem Push in der CI-Pipeline |

## Aufruf

```
python monitoring.py -h
python monitoring.py --check disk --disk-soft 80 --disk-hard 90
python monitoring.py --check processes --processes-soft 250 --processes-hard 400
```

- `--check` wählt die Messgröße: `disk`, `processes` oder `all` (Standard).
- Softlimit überschritten: Warnung in der Konsole und Eintrag in `alarm.log`.
- Hardlimit überschritten: zusätzlich eine E-Mail, wenn `--mail-empfaenger` gesetzt ist.
- Alle Parameter zeigt `python monitoring.py -h`.

## Tests

```
python -m pytest
```

## Erweiterbarkeit: neue Messgröße ergänzen

Der Code ist in kleine Funktionen mit je einer Aufgabe aufgeteilt (messen, prüfen, loggen, mailen). `alarm.py` kennt keine Messgrößen und muss für neue Messwerte nicht geändert werden. Eine neue Messgröße, z. B. der Arbeitsspeicher, braucht nur diese Schritte in `monitoring.py`:

1. **Messfunktion** schreiben, die den Wert ermittelt, ausgibt und zurückgibt:

   ```python
   def arbeitsspeicher_ermitteln():
       """Ermittelt und gibt die Arbeitsspeicher-Auslastung in Prozent aus."""
       prozent = psutil.virtual_memory().percent
       print(f"Arbeitsspeicher belegt: {prozent}%")
       return prozent
   ```

2. **Prüffunktion** nach dem Muster von `prozesse_pruefen` schreiben, die den Wert an `alarm_pruefen` übergibt:

   ```python
   def arbeitsspeicher_pruefen(softlimit, hardlimit, **alarm_optionen):
       prozent = arbeitsspeicher_ermitteln()
       return alarm_pruefen(prozent, softlimit, hardlimit,
                            "Arbeitsspeicher belegt in %", **alarm_optionen)
   ```

3. **Parameter ergänzen** in `lese_parameter`: den Wert `memory` bei `--check` sowie `--memory-soft` und `--memory-hard`.
4. **Aufruf ergänzen** in `main`: `if parameter.check in ("memory", "all"): ...`
5. **Test schreiben** in `tests/test_monitoring.py`, nach dem Muster der vorhandenen Tests (`psutil` mit `monkeypatch` ersetzen).

Die Mail-Funktion ist über den Parameter `mail_sender` austauschbar, so lassen sich Tests ohne echten Mailversand schreiben.