# Lizenzen und Kosten

Stand: 15. Dezember 2026

Diese Übersicht beschreibt den aktuellen Entwicklungsstand. Sie ist keine
Rechtsberatung. Lizenz- und Produktbedingungen können sich ändern; vor einer
kommerziellen Nutzung sollten die aktuellen Anbieterbedingungen geprüft
werden.

## Projektlizenz

MoWaTo steht unter der [MIT-Lizenz](../LICENSE). Das erlaubt Nutzung,
Vervielfältigung, Veränderung und Weitergabe. Bei Weitergabe müssen der
MIT-Hinweis und der Copyright-Vermerk erhalten bleiben. Die Software wird
„wie besehen“ bereitgestellt, ohne Gewährleistung oder Haftung.

## Aktuell verwendete Komponenten

Die Pakete stehen in [requirements.txt](../requirements.txt).

| Komponente | Verwendung | Lizenz | Kosten |
|---|---|---|---|
| Python | Laufzeit für Agent, Frontend und Tests | Python Software Foundation License (PSF) | Keine Lizenzgebühr |
| psutil | Prozess-, CPU-, Speicher- und Laufzeitmessung | BSD-3-Clause | Keine Lizenzgebühr |
| PyLibreHardwareMonitor | Temperatursensoren, nur unter Windows installiert | MPL-2.0 | Keine Lizenzgebühr |
| Flask | Web-Frontend ([Entscheidung 0002](entscheidungen/0002-frontend-technologie.md)); bringt Jinja2 und Werkzeug mit (beide BSD-3-Clause) | BSD-3-Clause | Keine Lizenzgebühr |
| pytest | Automatische Tests | MIT | Keine Lizenzgebühr |
| Ruff | Codeprüfung in der CI | MIT | Keine Lizenzgebühr |
| K3s | Geplantes Cluster-Deployment | Apache-2.0 | Keine Lizenzgebühr für die Software |

Alle genannten Komponenten sind freie Open-Source-Software. Wird MoWaTo
weitergegeben, sollten die Lizenztexte der mitgelieferten Pakete beiliegen
oder in einer Liste der Abhängigkeiten nachgewiesen werden.

PyLibreHardwareMonitor steht unter der Mozilla Public License 2.0 (MPL-2.0).
Das ist ein schwaches Copyleft: Ändert man die Dateien des Pakets selbst und
gibt sie weiter, müssen diese Änderungen ebenfalls unter MPL-2.0 offengelegt
werden. Unser eigener Code, der das Paket nur benutzt, kann weiter unter MIT
stehen.

## Noch nicht gewählte Komponenten

Backend und Datenbank sind noch nicht festgelegt (siehe
[Entscheidungen](entscheidungen/README.md)). Deshalb gibt es dafür noch keine
verbindlichen Lizenzangaben oder Kosten. Bei der Entscheidung sollte geprüft
werden:

- Lizenz des Frameworks und aller Pakete, die es mitbringt
- Lizenz des Datenbanksystems und optionaler Erweiterungen
- Eigener Server oder Managed-Cloud-Angebot
- Copyleft-Pflichten bei Weitergabe der Anwendung
- Bedingungen für Bildungs-, Handels- oder Produktionsnutzung
- Kosten für Support, Sicherheitsupdates und Speicher

Die Lizenzprüfung gehört in die jeweilige
[Entscheidung](entscheidungen/0000-vorlage.md).

## Betrieb und Dienste

| Kostenpunkt | Aktuelle Einschätzung |
|---|---|
| GitHub-Repository | Öffentlich: keine Gebühr. Private Repositories hängen vom gewählten Plan ab |
| GitHub Actions | Standard-Runner sind für öffentliche Repositories laut GitHub derzeit kostenlos; private Repositories nutzen ein Freikontingent und können darüber hinaus Geld kosten. Wir nutzen Linux- und Windows-Runner (`ci.yml`, `ci-windows.yaml`) |
| Lokale Python-Umgebung | Keine Softwarelizenz; vorhandene Windows- oder Linux-Rechner |
| Windows-Clients | Brauchen eine gültige Windows-Lizenz. MoWaTo selbst braucht keine zusätzliche |
| Linux-Clients | Bei Community-Distributionen meist keine Lizenzgebühr. Support-, Enterprise- oder Managed-Angebote können kosten |
| K3s-Cluster | K3s selbst kostenlos. Kosten entstehen für Hardware, Strom, Netzwerk, Wartung, Backups und ggf. Cloud-Ressourcen |
| SMTP-/E-Mail-Versand | Lokaler Testserver ohne laufende Gebühr; ein externer Maildienst rechnet oft nach Versandmenge, Domain oder Nutzern ab |
| Datenbank-/Backend-Betrieb | Offen; hängt von Technologie und Betrieb (selbst oder gehostet) ab |

Die genauen GitHub-Kontingente und Preise können sich ändern. Sie stehen auf
der Abrechnungsseite des jeweiligen GitHub-Kontos.

## Windows und Sensorrechte

PyLibreHardwareMonitor wird nur unter Windows installiert und genutzt; unter
Linux liest `psutil` die Temperaturen. Für CPU-Werte braucht Windows meist
Administratorrechte. Der Agent läuft bewusst ohne
([Entscheidung 0009](entscheidungen/0009-agent-client-id-rechte-festplatte.md)),
deshalb fehlt die CPU-Temperatur unter Windows meist. Das kostet keine
Lizenzgebühr.

## Prüfschritte für neue Abhängigkeiten

Bevor eine neue Abhängigkeit in `requirements.txt` kommt:

1. Lizenz der Abhängigkeit prüfen (SPDX-Kennung, z. B. `MIT`, steht auf PyPI).
2. Die Pakete prüfen, die sie selbst mitbringt.
3. Copyleft-, Namens- und Patentklauseln feststellen.
4. Diese Übersicht ergänzen.
5. Kosten für Hosting, Support oder pro Nutzer bzw. Rechner prüfen.
6. Bei neuer Technik oder einem kostenpflichtigen Dienst eine
   [Entscheidung](entscheidungen/0000-vorlage.md) schreiben.

## Quellen

- [MoWaTo MIT-Lizenz](../LICENSE)
- [Python Lizenz](https://docs.python.org/3/license.html)
- [psutil auf PyPI](https://pypi.org/project/psutil/)
- [PyLibreHardwareMonitor auf PyPI](https://pypi.org/project/PyLibreHardwareMonitor/)
- [LibreHardwareMonitor-Lizenz](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/blob/master/LICENSE)
- [Flask auf PyPI](https://pypi.org/project/Flask/)
- [pytest auf PyPI](https://pypi.org/project/pytest/)
- [Ruff auf PyPI](https://pypi.org/project/ruff/)
- [K3s Lizenz](https://github.com/k3s-io/k3s/blob/master/LICENSE)
- [GitHub Actions Abrechnung](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
