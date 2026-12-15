# 0010: Das Backend-Image liegt in der GitHub Container Registry

- **Status:** angenommen
- **Datum:** 2026-12-15
- **Beteiligt:** Konrad

## Ausgangslage

Damit K3s das Backend starten kann, braucht es ein Container-Image. Das ist
ein fertig verpacktes Programm mit Python und allen Paketen. Es muss
festgelegt sein, wer das Image baut und woher K3s es holt.

## Betrachtete Möglichkeiten

| Möglichkeit | Vorteile | Nachteile |
|---|---|---|
| A: GitHub Actions baut, GitHub Container Registry (ghcr.io) speichert | Automatisch bei jedem Push auf `main`; liegt beim Code; für öffentliche Pakete kostenlos | Abhängigkeit von GitHub (siehe [Infrastruktur und Lock-in](../Infrastruktur-und-Lock-in.md)); Paket muss öffentlich sein oder K3s braucht Zugangsdaten |
| B: In der VM bauen und mit `k3s ctr images import` laden | Kein zusätzlicher Dienst | Bei jeder neuen Version Handarbeit; nicht nachvollziehbar, welcher Stand läuft |

## Entscheidung

Wir nehmen **Möglichkeit A**, weil das Image dann immer zum Stand von `main`
passt und niemand von Hand bauen muss.

## Folgen

- Der Workflow `.github/workflows/backend-image.yml` baut bei Änderungen in
  `src/backend/` das Image aus `src/backend/Dockerfile`. Auf `main` lädt er es
  als `ghcr.io/gruppe-666/mowato-backend:latest` und mit der Commit-ID hoch, bei
  Pull Requests baut er nur.
- Nach dem ersten Lauf muss jemand mit Adminrechten das Paket auf GitHub
  einmal auf „öffentlich“ stellen. Sonst braucht K3s ein `imagePullSecret`.
- Weg von GitHub ginge mit jeder anderen Registry: nur Workflow und
  `image:` in `deploy/k3s/` anpassen.
