# Running the backend in K3s

This guide brings database and backend into a K3s cluster. The manifests are
in [`deploy/k3s/`](../deploy/k3s/). The frontend does not run in K3s yet.

> **Status:** The manifests are written and checked as YAML, but not tried in
> a real cluster yet. The VM with K3s (Vagrant) does not exist yet, see
> [Roadmap M6](Roadmap.md). The image and `cleanup` were tested locally with
> Docker.

## What runs where

```mermaid
flowchart LR
    CL[Clients] -->|"HTTP, bearer key"| ING[Ingress<br/>backend.mowato.local]
    subgraph K3s["K3s, namespace mowato"]
        ING --> BE[Deployment backend<br/>port 5001]
        BE --> PG[(StatefulSet postgres<br/>5 GiB storage)]
        CJ[CronJob cleanup<br/>daily 03:00] --> PG
        SEC{{Secret mowato-secrets}} -.-> BE
        SEC -.-> PG
        SEC -.-> CJ
    end
    GH[ghcr.io/gruppe-666/mowato-backend] -.->|image| BE
    GH -.->|image| CJ
```

| File | Content |
|---|---|
| `00-namespace.yaml` | Namespace `mowato` |
| `10-postgres.yaml` | PostgreSQL 17 with permanent storage, reachable in the cluster as `postgres:5432` |
| `20-backend.yaml` | Backend with probes: K3s only sends requests once `/status` reports 200 |
| `30-ingress.yaml` | Makes the backend reachable from outside as `backend.mowato.local` |
| `40-cleanup.yaml` | Deletes measurements older than 30 days every night ([0008](decisions/0008-measurement-retention.md)) |
| `secrets.yaml.example` | Example for the secret, without real values |

## Once: make the image public

GitHub builds the image at every push to `main`
([decision 0010](decisions/0010-image-registry-ghcr.md)). After the first
run, set the visibility to **Public** under *GitHub → organisation
Gruppe-666 → Packages → mowato-backend → Package settings*.

## Installing

All commands in the VM (or on the computer with K3s), from the main folder of
the repository.

1. **Create the namespace:**

   ```bash
   kubectl apply -f deploy/k3s/00-namespace.yaml
   ```

2. **Create the secrets.** Best create the values randomly and keep them in
   the team's password manager, not in the repository:

   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"   # once per value
   ```

   ```bash
   kubectl create secret generic mowato-secrets -n mowato \
     --from-literal=POSTGRES_PASSWORD='PASSWORD' \
     --from-literal=MOWATO_DATABASE_URL='postgresql://mowato:PASSWORD@postgres:5432/mowato' \
     --from-literal=MOWATO_CLIENT_KEY='CLIENT-KEY' \
     --from-literal=MOWATO_READ_KEY='READ-KEY'
   ```

   `PASSWORD` appears twice and must be the same both times. A password with
   characters like `@`, `/` or `:` would break the URL. The values of
   `token_urlsafe` do not contain such characters.

3. **Apply everything else:**

   ```bash
   kubectl apply -f deploy/k3s/
   ```

4. **Check:**

   ```bash
   kubectl get pods -n mowato             # postgres-0 and backend-… Running, READY 1/1
   kubectl logs -n mowato deploy/backend  # "Backend starting on 0.0.0.0:5001"
   ```

5. **Reach it from a client:** `backend.mowato.local` must point to the IP of
   the VM, e.g. with an entry in the hosts file (`/etc/hosts` or
   `C:\Windows\System32\drivers\etc\hosts`):

   ```text
   192.168.56.10  backend.mowato.local
   ```

   ```bash
   curl http://backend.mowato.local/status
   ```

## Installing a new version

After a merge to `main`, GitHub builds the new image. K3s pulls it when the
deployment restarts:

```bash
kubectl rollout restart -n mowato deploy/backend
```

## Coming from the German names

Before [decision 0011](decisions/0011-project-language-english.md) the secret
was called `mowato-geheimnisse`, the CronJob `aufraeumen` and the storage of
PostgreSQL `daten`. A cluster set up with these names has to be set up again:

```bash
kubectl delete namespace mowato   # deletes everything, including the measurements
```

Then install again as above.

## Troubleshooting

| Observation | Possible cause |
|---|---|
| Pod `backend` hangs in `ImagePullBackOff` | Image not built yet or package not public |
| Pod `backend` restarts all the time (`CrashLoopBackOff`) | `kubectl logs` shows "Backend does not start: …", mostly a value is missing in the secret or a key is shorter than 16 characters |
| Backend `Running`, but `READY 0/1` | `/status` reports 503: database unreachable, the password in `MOWATO_DATABASE_URL` is wrong |
| Clients get 401 | The `client_key` in the client's `config.json` does not match `MOWATO_CLIENT_KEY` |
| Test the cleanup by hand | `kubectl create job -n mowato --from=cronjob/cleanup cleanup-test` |

## Still open

- **HTTPS:** clients still send the key unencrypted. For operation outside a
  protected network, the ingress needs a certificate.
- **Database backup:** there is no backup yet. If the VM is gone, the
  measurements are gone.
- **Frontend in K3s:** still missing, it only runs locally so far
  (`MOWATO_DATA_SOURCE=api`, see [Frontend plan](Frontend-Plan.md#configuration)).
