# 0007: Clients und Frontend melden sich mit einem gemeinsamen Schlüssel an

- **Status:** angenommen
- **Datum:** 2026-12-15
- **Beteiligt:** Konrad

## Ausgangslage

Das Backend nimmt Messungen über das Netzwerk an ([API](../API.md)). Ohne
Anmeldung könnte jeder, der das Backend erreicht, falsche Messwerte schicken
oder alle Daten lesen. Bevor das Backend in K3s läuft und von außen erreichbar
ist, muss feststehen, wie sich Clients und Frontend ausweisen.

## Betrachtete Möglichkeiten

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| A: Ein Schlüssel für alle Clients, ein eigener Lese-Schlüssel für das Frontend | Sehr wenig Code; leicht zu verstehen; Schlüssel kommt aus einer Umgebungsvariable | Ein verlorener Client-Schlüssel muss auf allen Clients getauscht werden; das Backend kann nicht prüfen, ob ein Client wirklich der ist, der er vorgibt zu sein |
| B: Ein Schlüssel pro Client, gespeichert als Hash in der Datenbank | Einzelne Clients sperrbar; ein Client kann nicht im Namen eines anderen senden | Mehr Code (Tabelle, Befehl zum Anlegen, Hashing); mehr Konzepte auf einmal |

## Entscheidung

Wir nehmen **Möglichkeit A**, weil sie für den Anfang reicht und das Team sie
schnell versteht. Auf B können wir später umsteigen, ohne dass sich für die
Clients etwas am Header ändert.

## Folgen

- Clients schicken `Authorization: Bearer <schlüssel>` mit. Das Backend
  vergleicht mit `MOWATO_CLIENT_SCHLUESSEL` (POST) bzw.
  `MOWATO_LESE_SCHLUESSEL` (GET). Falsch oder fehlend: Antwort 401.
- Getrennte Schlüssel: Das Frontend kann keine Messungen schicken, ein Client
  kann keine Daten lesen.
- Der Vergleich nutzt `hmac.compare_digest`, damit man den Schlüssel nicht
  über die Antwortzeit erraten kann (`src/backend/anmeldung.py`).
- Schlüssel müssen mindestens 16 Zeichen lang sein und stehen nie im Code.
  Erzeugen z. B. mit `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
- Der Schlüssel geht im Klartext über das Netz, solange es kein HTTPS gibt.
  HTTPS über den Ingress in K3s ist noch offen.
- `/status` bleibt ohne Anmeldung, damit K3s den Dienst prüfen kann.
