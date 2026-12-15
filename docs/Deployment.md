# Backend in K3s betreiben

Diese Anleitung bringt Datenbank und Backend in einen K3s-Cluster. Die
Manifeste liegen in [`deploy/k3s/`](../deploy/k3s/). Das Frontend läuft noch
nicht in K3s.

> **Stand:** Die Manifeste sind geschrieben und als YAML geprüft, aber noch in
> keinem echten Cluster ausprobiert. Die VM mit K3s (Vagrant) gibt es noch
> nicht, siehe [Roadmap M6](Roadmap.md). Das Image und `aufraeumen` sind
> lokal mit Docker getestet.

## Was wo läuft

```mermaid
flowchart LR
    CL[Clients] -->|"HTTP, Bearer-Schlüssel"| ING[Ingress<br/>backend.mowato.local]
    subgraph K3s["K3s, Namensraum mowato"]
        ING --> BE[Deployment backend<br/>Port 5001]
        BE --> PG[(StatefulSet postgres<br/>5 GiB Speicher)]
        CJ[CronJob aufraeumen<br/>täglich 03:00] --> PG
        SEC{{Secret mowato-geheimnisse}} -.-> BE
        SEC -.-> PG
        SEC -.-> CJ
    end
    GH[ghcr.io/gruppe-666/mowato-backend] -.->|Image| BE
    GH -.->|Image| CJ
```

| Datei | Inhalt |
|---|---|
| `00-namespace.yaml` | Namensraum `mowato` |
| `10-postgres.yaml` | PostgreSQL 17 mit dauerhaftem Speicher, erreichbar im Cluster als `postgres:5432` |
| `20-backend.yaml` | Backend mit Prüfungen: K3s schickt erst Anfragen, wenn `/status` 200 meldet |
| `30-ingress.yaml` | Macht das Backend unter `backend.mowato.local` von außen erreichbar |
| `40-aufraeumen.yaml` | Löscht jede Nacht Messungen, die älter als 30 Tage sind ([0008](entscheidungen/0008-aufbewahrung-messwerte.md)) |
| `geheimnisse.yaml.beispiel` | Beispiel für das Secret, ohne echte Werte |

## Einmalig: Image öffentlich machen

Das Image baut GitHub bei jedem Push auf `main`
([Entscheidung 0010](entscheidungen/0010-image-registry-ghcr.md)). Nach dem
ersten Lauf unter *GitHub → Organisation Gruppe-666 → Packages →
mowato-backend → Package settings* die Sichtbarkeit auf **Public** stellen.

## Installieren

Alle Befehle in der VM (bzw. auf dem Rechner mit K3s), aus dem Hauptordner
des Repositorys.

1. **Namensraum anlegen:**

   ```bash
   kubectl apply -f deploy/k3s/00-namespace.yaml
   ```

2. **Geheimnisse anlegen.** Die Werte erzeugt man am besten zufällig und
   speichert sie im Passwortmanager des Teams, nicht im Repository:

   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"   # je Wert einmal
   ```

   ```bash
   kubectl create secret generic mowato-geheimnisse -n mowato \
     --from-literal=POSTGRES_PASSWORD='PASSWORT' \
     --from-literal=MOWATO_DATENBANK_URL='postgresql://mowato:PASSWORT@postgres:5432/mowato' \
     --from-literal=MOWATO_CLIENT_SCHLUESSEL='CLIENT-SCHLUESSEL' \
     --from-literal=MOWATO_LESE_SCHLUESSEL='LESE-SCHLUESSEL'
   ```

   `PASSWORT` kommt zweimal vor und muss beide Male gleich sein. Ein
   Passwort mit Zeichen wie `@`, `/` oder `:` würde die URL zerstören. Die
   Werte von `token_urlsafe` enthalten solche Zeichen nicht.

3. **Alles andere anwenden:**

   ```bash
   kubectl apply -f deploy/k3s/
   ```

4. **Prüfen:**

   ```bash
   kubectl get pods -n mowato             # postgres-0 und backend-… auf Running, READY 1/1
   kubectl logs -n mowato deploy/backend  # "Backend startet auf 0.0.0.0:5001"
   ```

5. **Von einem Client aus erreichen:** `backend.mowato.local` muss auf die
   IP der VM zeigen, z. B. mit einem Eintrag in der hosts-Datei
   (`/etc/hosts` bzw. `C:\Windows\System32\drivers\etc\hosts`):

   ```text
   192.168.56.10  backend.mowato.local
   ```

   ```bash
   curl http://backend.mowato.local/status
   ```

## Neue Version einspielen

Nach einem Merge auf `main` baut GitHub das neue Image. K3s holt es beim
Neustart des Deployments:

```bash
kubectl rollout restart -n mowato deploy/backend
```

## Fehlersuche

| Beobachtung | Mögliche Ursache |
|---|---|
| Pod `backend` hängt in `ImagePullBackOff` | Image noch nicht gebaut oder Paket nicht öffentlich |
| Pod `backend` startet immer neu (`CrashLoopBackOff`) | `kubectl logs` zeigt „Backend startet nicht: …“, meist fehlt ein Wert im Secret oder ein Schlüssel ist kürzer als 16 Zeichen |
| Backend `Running`, aber `READY 0/1` | `/status` meldet 503: Datenbank nicht erreichbar, Passwort in `MOWATO_DATENBANK_URL` stimmt nicht |
| Clients bekommen 401 | Client-Schlüssel in der `config.json` des Clients passt nicht zu `MOWATO_CLIENT_SCHLUESSEL` |
| Aufräumen von Hand testen | `kubectl create job -n mowato --from=cronjob/aufraeumen aufraeumen-test` |

## Noch offen

- **HTTPS:** Clients senden den Schlüssel bisher unverschlüsselt. Für den
  Betrieb außerhalb eines geschützten Netzes braucht der Ingress ein
  Zertifikat.
- **Sicherung der Datenbank:** Es gibt noch kein Backup. Ist die VM weg,
  sind die Messwerte weg.
- **Frontend in K3s:** fehlt noch, es läuft bisher nur lokal
  (`MOWATO_DATENQUELLE=api`, siehe [API](API.md)).
