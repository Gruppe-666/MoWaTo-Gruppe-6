# 0006: API und Datenformat folgen den Mock-Daten des Frontends

- **Status:** angenommen
- **Datum:** 2026-12-15
- **Beteiligt:** Konrad

## Ausgangslage

Client, Backend und Frontend müssen dieselbe Sprache sprechen. Das Frontend
arbeitet schon mit erfundenen Daten in `src/frontend/mockdaten.json` und
fragt sie über `hole_clients()` und `hole_verlauf()` ab
([Frontend-Plan](../Frontend-Plan.md)). Der Client schreibt heute ein eigenes,
verschachteltes JSON (`src/client/mowato.py`). Für das Backend (M3) muss
feststehen, welches Format die API annimmt und liefert.

## Betrachtete Möglichkeiten

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| A: Format der Frontend-Mockdaten, flach | Frontend braucht nur eine `ApiDatenquelle` mit denselben Methoden; einfach zu prüfen; leicht lesbar | Der Client muss in M4 sein JSON umbauen |
| B: JSON des Clients aus `mowato.py` | Am Client ändert sich nichts | Backend muss verschachtelte Daten umrechnen; Frontend-Format passt nicht dazu |

## Entscheidung

Wir nehmen **Möglichkeit A**, weil das Frontend-Format schon erprobt ist und
die spätere `ApiDatenquelle` dann nur JSON weiterreichen muss. Die genauen
Endpunkte und Felder stehen in der [API-Beschreibung](../API.md).

## Folgen

- Das Backend bietet `POST /messwerte`, `GET /clients`,
  `GET /clients/<id>/messungen` und `GET /status`.
- Der Client muss in M4 sein JSON in dieses Format umbauen und eine
  `client_id` mitschicken.
- Zeitpunkte sind vorerst ohne Zeitzone, weil das Frontend so rechnet.
  Weiter offen: Zeitzone, Schema-Version und eindeutige Client-ID (siehe
  [Offene Fragen zum Client](../Offene-Fragen-Client.md#6-datenformat-für-das-backend-wichtig-für-m4))
  sowie die Authentifizierung der Clients. Bis dahin darf jeder, der das
  Backend erreicht, Messwerte schicken. Es darf also nicht offen im Internet
  stehen.
