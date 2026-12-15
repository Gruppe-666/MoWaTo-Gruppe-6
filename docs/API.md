# API des Backends

Das Backend (`src/backend/app.py`) nimmt Messwerte der Clients an und gibt sie
an das Frontend weiter. Alle Daten sind JSON. Grundlage:
[Entscheidung 0006](entscheidungen/0006-api-datenformat.md).

> **Noch ohne Anmeldung:** Jeder, der das Backend erreicht, kann Messwerte
> schicken und lesen. Die Authentifizierung der Clients ist noch offen.

## Starten

```bash
# Linux
export MOWATO_DATENBANK_URL=postgresql://mowato:PASSWORT@localhost:5432/mowato
python -m src.backend.app
```

```powershell
# Windows (PowerShell)
$env:MOWATO_DATENBANK_URL = "postgresql://mowato:PASSWORT@localhost:5432/mowato"
python -m src.backend.app
```

`PASSWORT` ist ein Platzhalter. Das echte Passwort kommt nie in den Code oder
in ein Commit. Das Backend legt die Tabellen beim Start selbst an und läuft
auf Port **5001** (das Frontend nutzt 5000). Eine Datenbank zum Ausprobieren
startet man mit Docker wie in [Tests](Tests.md#datenbanktests).

## Übersicht

| Methode | Adresse | Wofür | Antworten |
|---|---|---|---|
| GET | `/status` | Läuft der Server? | 200 |
| POST | `/messwerte` | Client schickt eine Messung | 201, 400 |
| GET | `/clients` | Alle Clients mit letzter Messung | 200 |
| GET | `/clients/<id>/messungen` | Verlauf eines Clients | 200, 404 |

## Eine Messung

So sieht eine Messung aus, die ein Client an `POST /messwerte` schickt:

```json
{
  "client_id": "pc-labor-01",
  "rechnername": "pc-labor-01",
  "betriebssystem": "Windows",
  "zeitpunkt": "2026-12-10T09:00:00",
  "festplatte_prozent": 72.5,
  "prozessanzahl": 180,
  "cpu_prozent": 35.0,
  "ram_prozent": 61.2,
  "temperatur_grad": null
}
```

| Feld | Typ | Regel |
|---|---|---|
| `client_id` | Text | Pflicht, nicht leer. Erkennt den Client wieder. |
| `rechnername` | Text | Pflicht, nicht leer. Ändert er sich, wird er beim Client aktualisiert. |
| `betriebssystem` | Text | Pflicht, nicht leer, z. B. `Windows` oder `Linux`. |
| `zeitpunkt` | Text | Pflicht. ISO-Format **ohne** Zeitzone, z. B. `2026-12-10T09:00:00`. |
| `festplatte_prozent` | Zahl | Pflicht, 0 bis 100. |
| `cpu_prozent` | Zahl | Pflicht, 0 bis 100. |
| `ram_prozent` | Zahl | Pflicht, 0 bis 100. |
| `prozessanzahl` | ganze Zahl | Pflicht, ab 0. |
| `temperatur_grad` | Zahl oder `null` | Pflicht, darf aber `null` sein (z. B. Windows ohne Adminrechte). |

Weitere Felder sind erlaubt, werden aber nicht gespeichert. Der Agent
(`src/client/nachricht.py`) schickt alle übrigen Messwerte (je Laufwerk,
Netzwerk, Prozesse, Benutzer, Akku …) unter `details` mit.

## Antworten

**201 Created**, Messung gespeichert:

```json
{"meldung": "Messung gespeichert"}
```

**400 Bad Request**, Messung ungültig. Das Backend listet alle Fehler auf
einmal auf, nichts wird gespeichert:

```json
{"fehler": ["cpu_prozent muss eine Zahl von 0 bis 100 sein.", "zeitpunkt fehlt."]}
```

**`GET /clients`** liefert eine Liste. `letzte_messung` ist `null`, wenn es
für einen Client noch keine Messung gibt:

```json
[
  {
    "id": "pc-labor-01",
    "rechnername": "pc-labor-01",
    "betriebssystem": "Windows",
    "letzte_messung": {
      "zeitpunkt": "2026-12-10T09:00:00",
      "festplatte_prozent": 72.5,
      "prozessanzahl": 180,
      "cpu_prozent": 35.0,
      "ram_prozent": 61.2,
      "temperatur_grad": null
    }
  }
]
```

**`GET /clients/<id>/messungen`** liefert alle Messungen dieses Clients, die
älteste zuerst, im selben Format wie `letzte_messung`. Für eine unbekannte ID
kommt **404** mit `{"fehler": ["Unbekannte Client-ID: <id>"]}`.

Das entspricht genau dem, was `MockDatenquelle.hole_clients()` und
`hole_verlauf()` im Frontend liefern.

## Ausprobieren mit curl

```bash
curl http://127.0.0.1:5001/status

curl -X POST http://127.0.0.1:5001/messwerte \
  -H "Content-Type: application/json" \
  -d '{"client_id": "pc-test", "rechnername": "pc-test", "betriebssystem": "Linux", "zeitpunkt": "2026-12-15T19:00:00", "festplatte_prozent": 50, "prozessanzahl": 120, "cpu_prozent": 12.5, "ram_prozent": 40, "temperatur_grad": null}'

curl http://127.0.0.1:5001/clients
curl http://127.0.0.1:5001/clients/pc-test/messungen
```

## Datenbank

Zwei Tabellen in PostgreSQL ([Entscheidung 0005](entscheidungen/0005-datenbank-postgresql.md)),
angelegt in `src/backend/datenbank.py`:

```mermaid
erDiagram
    clients ||--o{ messungen : hat
    clients {
        TEXT id PK
        TEXT rechnername
        TEXT betriebssystem
    }
    messungen {
        SERIAL id PK
        TEXT client_id FK
        TIMESTAMP zeitpunkt
        DOUBLE festplatte_prozent
        INTEGER prozessanzahl
        DOUBLE cpu_prozent
        DOUBLE ram_prozent
        DOUBLE temperatur_grad "darf leer sein"
    }
```
