# Infrastruktur und Lock-in-Effekte

**Lock-in** heißt: Man hängt so stark von einem Anbieter oder einer Technik
ab, dass ein Wechsel teuer oder aufwendig wird. Dieses Dokument hält fest,
wo das bei MoWaTo der Fall ist und was wir dagegen tun.

## Verwendete Infrastruktur

- Git: Versionsverwaltung
- GitHub: Repository, Issues und Pull Requests
- GitHub Actions: CI-Pipeline unter Linux (`ci.yml`) und Windows
  (`ci-windows.yaml`)
- Python und psutil: Messdaten erfassen
- PyLibreHardwareMonitor: Temperatursensoren, nur unter Windows
- Flask: Web-Frontend ([Entscheidung 0002](entscheidungen/0002-frontend-technologie.md))
- pytest: Automatische Tests
- Ruff: Automatische Codeprüfung in der CI
- Windows und Linux: Betriebssysteme der Clients
  ([Entscheidung 0001](entscheidungen/0001-betriebssysteme.md))
- Windows-Aufgabenplanung: Startet die Messung regelmäßig
  ([Entscheidung 0003](entscheidungen/0003-regelmaessig-messen.md), vorgeschlagen)
- SMTP: Versand von Alarm-Mails
- Logdateien und JSON-Datei: Speicherung von Messdaten und Alarmen
- K3s: Geplant für Backend, Datenbank und Frontend

## Untersuchung der Lock-in-Effekte

| Technologie | Risiko | Begründung |
|---|---|---|
| Git | Gering | Repository und Historie lassen sich zu jedem Anbieter mitnehmen. |
| GitHub | Mittel | Issues, Pull Requests und Einstellungen sind anbietergebunden. |
| GitHub Actions | Hoch | Die Pipeline-Syntax gibt es nur bei GitHub. |
| Python, psutil, pytest, Ruff | Gering | Laufen auf jedem Rechner, unabhängig vom Git-Anbieter. |
| PyLibreHardwareMonitor | Mittel | Gibt es nur für Windows; unter Linux liest psutil die Temperatur. |
| Flask | Gering | Verbreitetes Open-Source-Framework; Datenquelle und Status-Logik sind davon getrennt. |
| Windows-Aufgabenplanung | Mittel | Nur unter Windows; für Linux fehlt noch cron oder ein systemd-Timer. |
| Logdateien, JSON | Gering | Lesbare Textformate ohne Herstellerbindung. |
| SMTP | Gering | Standardisiertes Protokoll, jeder Mailserver geht. |
| K3s | Gering | Nutzt die Kubernetes-Standards, läuft auf eigener Hardware. |

## Cloud-Abhängigkeit

GitHub stellt Repository und CI bereit. Das Monitoring selbst läuft lokal auf
den Clients. Eine weitere Cloud-Abhängigkeit gibt es bisher nicht.

## Maßnahmen zur Reduzierung von Lock-in

- Plattformunabhängigen Python-Code schreiben und Dateipfade mit `pathlib`
  bauen.
- Betriebssystem-spezifischen Code in eigene Module legen, wie es
  `src/client/windows_aufgabe.py` und `src/client/temperatur_auslesen.py`
  schon tun. Dann muss man bei einem Wechsel nur diese Stellen anfassen.
- Tests und Codeprüfung lokal ausführbar halten (`python -m pytest`,
  `python -m ruff check .`). Die CI ruft nur dieselben Befehle auf.
- Offene Datenformate wie TXT, CSV oder JSON verwenden.
- Pipeline-Konfiguration und Abhängigkeiten dokumentieren
  (`.github/workflows/`, `requirements.txt`).

## Fazit

Die größte Anbieterabhängigkeit besteht bei GitHub Actions. Ein Wechsel zu
GitLab oder einer anderen CI-Plattform ist möglich, erfordert aber, die
Pipeline neu zu schreiben. Weil sie nur `pip install` und `pytest` aufruft,
ist das überschaubar.

Das Monitoring selbst ist weitgehend anbieterunabhängig. Die Tests laufen in
der CI unter Linux und Windows. Offen ist noch, die regelmäßige Messung auch
unter Linux einzurichten (siehe Entscheidung 0003).

## Quellen

- [GitHub Actions: Workflow-Syntax](https://docs.github.com/de/actions/reference/workflows-and-actions/workflow-syntax)
- [GitLab CI: YAML-Syntax](https://docs.gitlab.com/ci/yaml/)
- [Git-Buch: Versionsverwaltung](https://git-scm.com/book/en/v2/Getting-Started-About-Version-Control)
