# 0018: Charts with Chart.js from the repository, access by basic auth of Traefik

- **Status:** accepted
- **Date:** 2026-12-16
- **Involved:** Konrad

## Context

Two questions about the frontend came up at the same time. First: the detail
page needs charts, and decision [0002](0002-frontend-technology.md) left the
choice open. Second: the frontend runs in K3s next to the backend, and it must
not be open to everyone who can reach the VM. Both choices affect how the
frontend is built and what its security settings look like.

## Options considered

**Charts**

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Chart.js as a file in `src/frontend/static/vendor/` | Interactive (tooltips); works without internet; no foreign server sees the requests; the strict rule `script-src 'self'` stays | The file is part of the repository and has to be updated by hand; JavaScript cannot be tested with pytest |
| B: Chart.js from a CDN | Nothing to copy into the repository | Needs internet; the browser asks a foreign server; the security rule would need an exception |
| C: SVG drawn in Python | Testable with pytest; no JavaScript | Not interactive; more drawing code in Python |
| D: No charts | Nothing to build | The detail page loses its point (requirement 2 in [Frontend-Plan](../Frontend-Plan.md)) |

**Access**

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Basic auth in the Traefik middleware | No code in the frontend; the check happens before the request reaches Flask; the login is a Kubernetes secret | Basic auth sends the password with every request; without TLS it goes through the network in clear text |
| B: Port forwarding only, no public access | Nothing to configure in the cluster | Every team member needs a tunnel; no shared access for a demonstration |
| C: Login in Flask | Full control in the code | More code to learn and to test in a training project; a new place for mistakes |
| D: Nothing (open) | Simplest | Everyone who reaches the VM can read all client data |

## Decision

1. **Charts:** We take **option A**, because the frontend has to run in the
   VM without internet, no foreign server should see the requests, and the
   strict content security policy can stay as it is. `display.py` calculates
   all values in Python, so the JavaScript only draws them.
2. **Access:** We take **option A**, because the frontend then needs no
   login code and the protection is one file in the cluster
   (`deploy/k3s/50-frontend.yaml`). The login is a secret of type
   `kubernetes.io/basic-auth`, which is not in the repository.

## Consequences

- `src/frontend/static/vendor/chart.umd.min.js` is Chart.js 4.6.3 (MIT). The
  licence is next to it. An update means: replace the file, check the
  checksum, note the version in `docs/Licenses.md`.
- JavaScript (`history.js`) cannot be tested with pytest. It must be checked
  in the browser. The rules for the values stay in Python and are tested there.
- Chart.js draws datasets with a lower `order` on top. The limit lines have
  `order: 0`, the measurement `order: 1`, so the filled area does not hide the
  limits.
- Basic auth is only base64-encoded, not encrypted. **Known weakness:** without
  TLS the password travels in clear text on the network. For the training VM
  this is acceptable; before real use, TLS (e.g. with Traefik and a certificate)
  is required.
- The password is stored in the cluster as a plain secret value, as Traefik
  expects it (not hashed). The secret must not be committed to the repository.
- The open question "Diagramme später wählen" from
  [0002](0002-frontend-technology.md) is answered by option A here.
- Every change to the login (new user, new password) is made by hand with
  `kubectl`, see [Deployment](../Deployment.md).
