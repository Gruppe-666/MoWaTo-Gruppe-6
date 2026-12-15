# Bauanleitung für das Container-Image des Backends.
#
# Bauen (aus dem Hauptverzeichnis des Repositorys, der Punkt am Ende ist der
# Build-Kontext, also der Ordner, aus dem COPY Dateien holen darf):
#
#     docker build -f src/backend/Dockerfile -t mowato-backend .
#
# Starten, z. B. zum Ausprobieren (Werte sind Platzhalter):
#
#     docker run --rm -p 5001:5001 -e MOWATO_DATENBANK_URL=... \
#         -e MOWATO_CLIENT_SCHLUESSEL=... -e MOWATO_LESE_SCHLUESSEL=... \
#         mowato-backend
#
# Im Betrieb baut GitHub das Image (.github/workflows/backend-image.yml), und
# K3s startet es (deploy/k3s/). Siehe docs/Deployment.md.

# Ein schlankes offizielles Python-Image, gleiche Version wie in der CI.
FROM python:3.15-slim

# Python soll keine .pyc-Dateien schreiben und Ausgaben sofort zeigen.
# Sonst erscheinen Log-Meldungen erst verzögert in "kubectl logs".
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Erst nur die requirements kopieren und installieren. Docker merkt sich
# jeden Schritt (Cache). Ändert sich nur der Code, muss pip nicht neu laufen.
COPY src/backend/requirements.txt src/backend/requirements.txt
RUN pip install --no-cache-dir -r src/backend/requirements.txt

# Nur den Backend-Code kopieren, nicht Client, Frontend oder Tests.
COPY src/backend/ src/backend/

# Nicht als root laufen: Wird das Backend angegriffen, hat der Angreifer
# im Container dann nur die Rechte dieses einfachen Benutzers.
RUN useradd --create-home --uid 10001 mowato
USER 10001

# Im Container muss das Backend auf allen Netzwerkschnittstellen hören,
# sonst erreicht es von außen niemand.
ENV MOWATO_HOST=0.0.0.0 \
    MOWATO_PORT=5001
EXPOSE 5001

CMD ["python", "-m", "src.backend.app"]
