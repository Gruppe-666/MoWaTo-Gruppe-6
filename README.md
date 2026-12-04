# MoWaTo – Projektdokumentation

MoWaTo ist ein Monitoring-Projekt der Gruppe 6. Das langfristige Ziel ist eine
Client-Server-Lösung mit einem Hintergrundprogramm auf mehreren Clients und
einer zentralen Monitoring-Übersicht. Das Projekt ist noch nicht fertig;
geplante Komponenten sind in den Dokumenten ausdrücklich als solche
gekennzeichnet.

## Dokumente

- [Projektziel](Ziel.md) – Zielbild, geplanter Datenfluss und aktueller
  Entwicklungsstand.
- [Architektur und Struktur](Architektur.md) – geplante Komponenten,
  Verantwortlichkeiten und Verzeichnisstruktur.

## Aktueller Prototyp

Im Repository liegen bereits Python-Skripte für einfache Messungen und
Alarmierungen sowie Tests. Diese bilden einen frühen Prototyp und sind noch
nicht in die unten beschriebene Zielstruktur verschoben. Die vorhandenen
Skripte bleiben an ihrem aktuellen Ort, bis die Gruppe eine Migration gemeinsam
plant und umsetzt.

Die Tests können mit `python -m pytest` gestartet werden, sofern die
Abhängigkeiten aus `docs/requirements.txt` in der verwendeten
Python-Umgebung installiert sind.

## Lizenz

Das Projekt wird unter der MIT-Lizenz veröffentlicht. Die Lizenzbedingungen
stehen in der Datei `LICENSE` im Repository-Hauptverzeichnis.
