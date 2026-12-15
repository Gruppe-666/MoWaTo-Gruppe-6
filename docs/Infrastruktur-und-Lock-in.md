# Infrastruktur und Lock-in-Effekte

## Verwendete Infrastruktur

- GitHub: Repository und Zusammenarbeit
- Git: Versionsverwaltung
- GitHub Actions: CI-Pipeline
- Python und psutil: Monitoring und Messdatenerfassung
- pytest: Automatisierte Tests
- Ruff: Automatische Codepruefung
- Windows und Linux: Vorgesehene Ausfuehrungsumgebungen
- SMTP: Versand von Alarmmeldungen
- Logdateien: Speicherung der Messdaten und Alarme

## Untersuchung der Lock-in-Effekte

| Technologie | Risiko | Begruendung |
|---|---|---|
| GitHub | Mittel | Pull Requests und Einstellungen sind anbietergebunden. |
| GitHub Actions | Hoch | Anbieterspezifische Pipeline-Syntax. |
| Git | Gering | Repository und Historie sind uebertragbar. |
| Python | Gering | Unabhaengig vom Git-Anbieter ausfuehrbar. |
| Windows | Mittel | Windows-spezifische Befehle erschweren den Wechsel zu Linux. |
| Logdateien | Gering | Lesbare Textdateien ohne proprietaeres Format. |
| SMTP | Gering | Standardisiertes Protokoll. |

## Cloud-Abhaengigkeit

GitHub stellt das Repository und die CI-Infrastruktur bereit.
Das Monitoring selbst kann lokal ausgefuehrt werden.
Eine weitere Cloud-Abhaengigkeit ist bisher nicht nachgewiesen.

## Massnahmen zur Reduzierung von Lock-in

- Plattformunabhaengigen Python-Code verwenden.
- Dateipfade mit pathlib verwalten.
- Windows-spezifische Befehle ersetzen.
- Tests und Codepruefungen lokal ausfuehrbar halten.
- Offene Datenformate wie TXT, CSV oder JSON bevorzugen.
- Pipeline-Konfiguration und Abhaengigkeiten dokumentieren.

## Fazit

Die groesste Anbieterabhaengigkeit besteht bei GitHub Actions.
Das Monitoring selbst ist weitgehend anbieterunabhaengig.
Ein Wechsel zu GitLab oder einer anderen CI-Plattform ist
moeglich, erfordert jedoch Anpassungen an der Pipeline.
Die vollstaendige Linux-Kompatibilitaet muss noch geprueft werden.

## Quellen

- https://docs.github.com/de/actions/reference/workflows-and-actions/workflow-syntax
- https://docs.gitlab.com/ci/yaml/
- https://git-scm.com/book/en/v2/Getting-Started-About-Version-Control
