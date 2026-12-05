# Projektziel

## Kurzfassung

MoWaTo soll eine Monitoring-Lösung werden, die auf mehreren Clients installiert
werden kann. Ein Client-Programm soll im Hintergrund ausgewählte Messwerte
erfassen und sie an einen zentralen Dienst übertragen. Der Dienst soll die
Daten speichern und über ein Web-Frontend eine Monitoring-Übersicht
bereitstellen. Der zentrale Dienst, die Datenbank und das Frontend sollen in
einem K3s-Cluster betrieben werden.

## Geplante Datenfluss

1. Das Client-Programm wird auf einem oder mehreren Rechnern installiert.
2. Es erfasst die vereinbarten Messwerte in einem festzulegenden Intervall.
3. Es überträgt die Messwerte an den zentralen Backend-Dienst.
4. Der Backend-Dienst nimmt die Daten entgegen und speichert sie in einer
   Datenbank.
5. Das Frontend stellt die gespeicherten Daten als Monitoring-Übersicht dar.

## Projektstand

Das Projekt befindet sich noch in der Entwicklung. Die vorhandenen Python-
Dateien bilden einen frühen Monitoring- und Alarmierungsprototyp. Sie sind
noch nicht die vollständige Client-Server-Lösung: Eine produktive
Datenübertragung, ein zentraler Backend-Dienst, die Datenbank, das Web-Frontend
und das K3s-Deployment sind noch umzusetzen.

Die konkrete Auswahl der Messwerte, unterstützten Betriebssysteme,
Kommunikationsschnittstelle, Datenbank und Frontend-Technologie ist noch
festzulegen.

## Leitlinien

- Die Bestandteile sollen klar getrennte Aufgaben haben: Client, Backend,
  Datenbank, Frontend und Deployment.
- Der Client soll Messwerte zuverlässig und nachvollziehbar übertragen.
- Die Monitoring-Übersicht soll die gespeicherten Messwerte verständlich
  darstellen.
- Entscheidungen zu Technologien und Betrieb sollen dokumentiert werden,
  sobald sie gemeinsam getroffen wurden.
- Die Umsetzung erfolgt schrittweise; dieses Ziel beschreibt den geplanten
  Endzustand und nicht bereits fertige Funktionen.
