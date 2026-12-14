# Lizenzen und Kosten

Stand: 14. Dezember 2026

Diese Übersicht beschreibt den aktuellen Entwicklungsstand. Sie ist keine
Rechtsberatung. Lizenz- und Produktbedingungen koennen sich aendern; vor einer
kommerziellen Nutzung sollten die aktuellen Anbieterbedingungen geprueft
werden.

## Projektlizenz

MoWaTo steht unter der [MIT-Lizenz](../LICENSE). Das erlaubt Nutzung,
Vervielfaeltigung, Veraenderung und Weitergabe. Bei Weitergabe muss der
MIT-Hinweis und der Copyright-Vermerk erhalten bleiben. Die Software wird
„wie besehen“ bereitgestellt, ohne Gewaehrleistung oder Haftung.

## Aktuell verwendete Komponenten

| Komponente | Verwendung | Lizenz | Kosten |
|---|---|---|---|
| Python | Laufzeit fuer Agent und Tests | Python Software Foundation License (PSF) | Keine Lizenzgebuehr fuer die Nutzung |
| pytest | Unit-Tests | MIT | Keine Lizenzgebuehr |
| psutil | Prozess-, CPU-, Speicher- und Laufzeitmessung | BSD-3-Clause | Keine Lizenzgebuehr |
| PyLibreHardwareMonitor | Windows-Sensorzugriff | MPL-2.0 | Keine Lizenzgebuehr |
| K3s | Geplantes Cluster-Deployment | Apache-2.0 | Keine Lizenzgebuehr fuer die Software |

Python, psutil und pytest sind freie Open-Source-Komponenten. Die genaue
Lizenztextdatei und die Metadaten sollten bei einer Distribution mitkopiert
oder in einer weiteren Abhaengigkeitsliste nachgewiesen werden.

PyLibreHardwareMonitor ist unter der Mozilla Public License 2.0 (MPL-2.0)
verwendbar. MPL-Covered-Source bleibt unter MPL-2.0; Aenderungen daran muessen
nach den Lizenzbedingungen fuer Empfaenger zugänglich gemacht werden. Das
eigene MoWaTo-Projekt kann weiterhin unter MIT stehen.

## Geplante, noch nicht gewaehlte Komponenten

Backend, Datenbank und Web-Frontend sind noch nicht festgelegt. Deshalb koennen
dafuer keine verbindlichen Lizenzangaben oder Kosten gemacht werden. Bei der
Entscheidung muessen insbesondere geprueft werden:

- Lizenz des Laufzeitrahmens und aller verbundenen Pakete
- Lizenz des Datenbanksystems und optionaler Extensions
- Nutzung eines Managed-Cloud-Angebots statt eigener Server
- Copyleft-Pflichten bei verteilten Anwendungen
- Lizenzbedingungen fuer Handels-, Bildungs- oder Produktionsnutzung
- Kosten fuer Support, Security-Updates und Speicher

Bevor eine Datenbank oder ein Framework gewählt wird, sollte eine separate
Entscheidung mit einer Lizenzpruefung dokumentiert werden.

## Betrieb und Dienste

| Kostenpunkt | Aktuelle Einschätzung |
|---|---|
| GitHub-Repository | Oeffentlich: keine Repository-Gebuehr. Private Repositories koennen im Rahmen eines Plans liegen |
| GitHub Actions | Standard-Runner fuer oeffentliche Repositories sind laut GitHub derzeit kostenlos; private Repositories nutzen das inklusive Kontingent und koennen darueber hinaus kostenpflichtig werden |
| Lokale Python-Umgebung | Keine Softwarelizenz; vorhandene Windows- oder Linux-Rechner verwenden |
| Windows-Clients | Fuer Windows muss eine passende, lizenzierte Windows-Installation vorhanden sein. MoWaTo selbst braucht keine zusätzliche Windows-Lizenz |
| Linux-Clients | Haeufig keine Lizenzgebuehr bei Community-Distributionen. Support-, Enterprise- oder Managed-Angebote koennen kosten |
| K3s-Cluster | K3s selbst kostenlos. Kosten entstehen fuer Hardware, Strom, Netzwerk, Wartung, Backups und ggf. Cloud-Ressourcen |
| SMTP-/E-Mail-Versand | Lokaler Testserver ohne laufende Gebuehr; ein externer Maildienst kann nach Versandmenge, Domain oder Nutzer rechnen |
| Datenbank-/Backend-Betrieb | Offen; Kosten haengen von gewaehlter Technologie und gehosteter oder lokaler Bereitstellung ab |

Die genauen GitHub-Kontingente und Preisstufen koennen sich aendern und stehen
auf der gebundenen Abrechnungsseite des jeweiligen Accounts.

## Windows und Sensorrechte

Die Temperaturmessung mit PyLibreHardwareMonitor funktioniert nur auf Windows
und kann fuer bestimmte Sensoren erweiterte Rechte oder eine laufende
LibreHardwareMonitor-Komponente benoetigen. Es entsteht dadurch keine
MoWaTo-Lizenzgebuehr, aber der Betrieb kann Administratorrechte und Wartung
erfordern.

## Empfohlene DoD-Schritte fuer neue Abhaengigkeiten

Vor dem Hinzufuegen einer neuen Abhaengigkeit sollte das Team:

1. Projektlizenz und SPDX-Lizenzkennung der Abhaengigkeit pruefen.
2. Transitive Abhaengigkeiten mitpruefen.
3. Copyleft-, Namens- und Patentklauseln feststellen.
4. Lizenztexte fuer Distributionen dokumentieren.
5. Kosten fuer Hosting, Support und Nutzen pro Nutzer oder Rechner pruefen.
6. Die Entscheidung in einer [ADR](entscheidungen/0000-vorlage.md) festhalten,
   wenn es eine neue Architekturtechnik oder einen kostenpflichtigen Dienst
   betrifft.

## Quellen

- [MoWaTo MIT-Lizenz](../LICENSE)
- [Python Lizenz](https://docs.python.org/3/license.html)
- [psutil PyPI](https://pypi.org/project/psutil/)
- [pytest PyPI](https://pypi.org/project/pytest/)
- [PyLibreHardwareMonitor PyPI](https://pypi.org/project/PyLibreHardwareMonitor/)
- [LibreHardwareMonitor-Lizenz](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/blob/master/LICENSE)
- [K3s Lizenz](https://github.com/k3s-io/k3s/blob/master/LICENSE)
- [K3s Dokumentation](https://docs.k3s.io/)
- [GitHub Actions Abrechnung](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
