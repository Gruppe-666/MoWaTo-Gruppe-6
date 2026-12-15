# 0002: Frontend mit Python, Flask und serverseitig erzeugten Seiten

- **Status:** angenommen
- **Datum:** 2026-12-10, Flask festgelegt am 2026-12-11
- **Beteiligt:** Gruppe 6, Web-Framework abgestimmt mit dem Backend-Team

## Ausgangslage

Laut [Roadmap](../Roadmap.md) soll ein Web-Frontend die Messwerte aller
Clients anzeigen (M5). Backend und Datenbank gibt es noch nicht. Damit das Team
trotzdem schon am Frontend arbeiten kann, soll es zuerst mit erfundenen Daten
(Mock-Daten) laufen, siehe [Frontend-Plan](../Frontend-Plan.md). Dafür müssen
wir festlegen, mit welcher Technik das Frontend gebaut wird.

## Betrachtete Möglichkeiten

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| **A: Python mit serverseitig erzeugten Seiten** (Flask oder FastAPI mit Jinja2-Vorlagen) | Das Team bleibt bei Python. Tests mit pytest und die bestehende CI funktionieren wie bisher. Die Mock-Datenquelle ist einfach ein Python-Modul. Läuft unter Windows und Linux. | Für Diagramme ist trotzdem etwas JavaScript oder eine Bibliothek nötig. Eng verbunden mit der noch offenen Backend-Entscheidung. |
| **B: Reines HTML, CSS und JavaScript** (ohne Framework) | Man lernt die Grundlagen des Webs. Kein Build-Schritt; die Mock-Daten sind eine JSON-Datei. Im Cluster reicht ein kleiner Webserver-Container. | Zweite Programmiersprache. Tests nicht mit pytest, sondern mit eigenen Werkzeugen. |
| **C: JavaScript-Framework** (z. B. Vue oder React) | Verbreitet in der Industrie, gut für sehr interaktive Oberflächen. | Viel Neues auf einmal (npm, Build-Werkzeuge, Komponenten). Steilste Lernkurve. |
| **D: Streamlit** (Python-Dashboard-Bibliothek) | Am schnellsten etwas Sichtbares, alles in Python. | Man lernt wenig über Web-Grundlagen. Wenig Kontrolle über Aufbau und Aussehen. |

Bewertet wurde für ein Ausbildungsteam: Lernkurve, Doku, Aufwand und Lauffähigkeit
unter Windows und Linux ([Entscheidung 0001](0001-betriebssysteme.md)).

## Entscheidung

Wir nehmen **Möglichkeit A: Python mit serverseitig erzeugten Seiten**, weil
das Team gerade Python lernt und so Werkzeuge, Tests und CI weiter nutzen kann,
statt gleichzeitig eine zweite Sprache und neue Build-Werkzeuge zu lernen.

Als Web-Framework nehmen wir **Flask**. Das ist mit dem Backend-Team
abgesprochen: Frontend und Backend nutzen dasselbe Framework, damit das Team
nur eines lernen muss.

Flask oder FastAPI passten beide zu Möglichkeit A. Für Flask spricht bei uns:

- Wenige Konzepte für den Anfang: eine Funktion pro Seite, dazu eine
  HTML-Vorlage (Jinja2 ist in Flask schon eingebaut).
- Ausgereift, mit viel Doku und vielen Beispielen für Einsteiger.
- Mitgelieferter Test-Client, der sich mit pytest nutzen lässt.

FastAPI hat seine Stärken bei reinen Daten-Schnittstellen (automatische Prüfung
der Eingaben, automatische API-Doku). Es baut aber stark auf Typangaben auf und
ist auf `async` ausgelegt, zwei Themen, die im Team noch neu sind.

Datenquelle und Status-Logik bleiben trotzdem unabhängig von Flask (siehe
[Frontend-Plan](../Frontend-Plan.md#aufbau)).

## Folgen

- Das Frontend liegt in `src/frontend/`, seine Tests in `tests/frontend/`.
- Die Seiten holen ihre Daten nur über eine austauschbare Datenquelle. Zuerst
  liefert sie Mock-Daten, später Daten vom Backend.
- `flask` steht in `requirements.txt`. Jinja2 wird automatisch mit
  installiert.
- Das Backend wird ebenfalls mit Flask gebaut (abgestimmt mit dem
  Backend-Team).
- Für Diagramme in der Detailansicht muss später noch eine Lösung gewählt
  werden (z. B. eine kleine JavaScript-Bibliothek oder ein serverseitig
  erzeugtes Bild).
- Im Cluster (M6) wird das Frontend als Python-Container betrieben.
