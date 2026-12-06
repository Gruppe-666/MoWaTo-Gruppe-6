# 0001: Agent unterstützt Windows und Linux

- **Status:** angenommen
- **Datum:** 2026-12-06
- **Beteiligt:** Gruppe 6

## Ausgangslage

Der Agent soll später auf mehreren Rechnern laufen. Einige Prototyp-Skripte
(`BenutzerAuslesen.py`, `KerneAuslesen.py`) nutzen feste Windows-Pfade
(`C:\Logs`) und Windows-Befehle (`taskkill`). Wir müssen festlegen, für welche
Betriebssysteme wir entwickeln.

## Betrachtete Möglichkeiten

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| Nur Windows | Bestehende Skripte laufen schon | Server und K3s-Umgebung laufen typischerweise unter Linux; schließt Linux-Clients aus |
| Nur Linux | Passt zur Serverwelt | Bestehende Skripte müssten umgebaut werden; viele Arbeitsplatzrechner laufen unter Windows |
| Windows und Linux | Deckt Arbeitsplätze und Server ab; gute Übung für plattformunabhängigen Code | Mehr Testaufwand; manche Werte (z. B. Temperatur) sind je System anders abzufragen |

## Entscheidung

Der Agent unterstützt **Windows und Linux**.

## Folgen

- Pfade werden mit `os.path` oder `pathlib` gebaut, nicht fest eingetragen.
- Systemabhängiger Code (z. B. Prozess im Hintergrund starten oder beenden)
  wird in eigene Funktionen gekapselt und klar gekennzeichnet.
- Die CI sollte die Tests unter Windows und Linux ausführen.
- Messwerte, die ein System nicht liefert (z. B. Temperatur), werden als
  „nicht verfügbar“ gemeldet, statt dass das Programm abstürzt.
- `BenutzerAuslesen.py` und `KerneAuslesen.py` müssen angepasst werden, siehe
  [Bestandsaufnahme](../Bestandsaufnahme.md#bekannte-baustellen).
