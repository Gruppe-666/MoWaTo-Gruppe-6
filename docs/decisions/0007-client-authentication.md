# 0007: Clients and frontend log in with a shared key

- **Status:** accepted
- **Date:** 2026-12-15
- **Involved:** Konrad

## Context

The backend accepts measurements over the network ([API](../API.md)).
Without authentication, anyone who reaches the backend could send wrong
measurements or read all data. Before the backend runs in K3s and can be
reached from outside, it must be clear how clients and frontend identify
themselves.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: One key for all clients, a separate read key for the frontend | Very little code; easy to understand; the key comes from an environment variable | A lost client key has to be replaced on all clients; the backend cannot check whether a client really is who it claims to be |
| B: One key per client, stored as a hash in the database | Single clients can be blocked; a client cannot send in the name of another | More code (table, command to create keys, hashing); more concepts at once |

## Decision

We take **option A**, because it is enough to start with and the team
understands it quickly. We can switch to B later without anything changing in
the header for the clients.

## Consequences

- Clients send `Authorization: Bearer <key>` along. The backend compares it
  with `MOWATO_CLIENT_KEY` (POST) or `MOWATO_READ_KEY` (GET). Wrong or
  missing: answer 401.
- Separate keys: the frontend cannot send measurements, a client cannot read
  data.
- The comparison uses `hmac.compare_digest`, so that the key cannot be
  guessed through the response time (`src/backend/auth.py`).
- Keys must be at least 16 characters long and are never in the code.
  Create one e.g. with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
- The key goes over the network in plain text as long as there is no HTTPS.
  HTTPS through the ingress in K3s is still open.
- `/status` stays without authentication, so that K3s can check the service.
