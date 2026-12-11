# 0004: Backend wird mit Flask gebaut

- **Status:** angenommen
- **Datum:** 2026-12-10
- **Beteiligt:** Konrad

## Ausgangslage

In Meilenstein M3 soll ein Backend Messwerte von den Clients entgegennehmen,
prüfen und speichern (siehe [Roadmap](../Roadmap.md#m3-backend-und-datenbank)).
Dafür brauchen wir ein Web-Framework, also eine Bibliothek, die HTTP-Anfragen
annimmt und an unsere Python-Funktionen weiterreicht. Bevor der erste
Backend-Code in `src/backend/` entsteht, müssen wir festlegen, welches.

## Betrachtete Möglichkeiten

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| Flask | Klein und leicht zu lernen; wenige Konzepte; viele Anleitungen für Einsteiger | Eingaben müssen wir selbst prüfen; API-Beschreibung müssen wir selbst schreiben |
| FastAPI | Prüft Eingaben automatisch über Python-Typen (Pydantic); erzeugt die API-Beschreibung unter `/docs` selbst | Mehr Konzepte auf einmal (Typangaben, Pydantic, asynchrone Funktionen) |

## Entscheidung

Wir nehmen **Flask**, weil es leicht zu lernen ist und das Team den Code
schnell versteht.

## Folgen

- `flask` kommt in die [`requirements.txt`](../../requirements.txt).
- Der Backend-Code entsteht in `src/backend/`, die Tests in `tests/backend/`.
  Für Tests nutzen wir den eingebauten Test-Client von Flask
  (`app.test_client()`), damit kein echter Server laufen muss.
- Eingaben (z. B. fehlende oder falsche Messwerte) prüfen wir selbst und
  lehnen ungültige Daten mit einer passenden Fehlermeldung ab. Das braucht
  eigene Tests.
- Die API-Beschreibung für M3 schreiben wir von Hand in `docs/`.
- Offen bleiben weiterhin API und Datenformat, Authentifizierung der Clients
  und die Datenbank. Dafür sind eigene Entscheidungen nötig.
