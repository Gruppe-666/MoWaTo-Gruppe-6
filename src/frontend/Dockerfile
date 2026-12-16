# Build instructions for the container image of the frontend.
#
# Build (from the main folder of the repository; the dot at the end is the
# build context, i.e. the folder COPY may take files from):
#
#     docker build -f src/frontend/Dockerfile -t mowato-frontend .
#
# Start, e.g. to try it out with mock data (no backend needed):
#
#     docker run --rm -p 5000:5000 -e MOWATO_DATA_SOURCE=mock mowato-frontend
#
# In production GitHub builds the image (.github/workflows/frontend-image.yml)
# and K3s starts it (deploy/k3s/50-frontend.yaml). See docs/Deployment.md.

# A slim official Python image, same version as in the CI and the backend.
FROM python:3.15-slim

# Python should not write .pyc files and should show output immediately.
# Otherwise log messages show up late in "kubectl logs".
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# First copy and install only the requirements. Docker remembers every step
# (cache). If only the code changes, pip does not have to run again.
COPY src/frontend/requirements.txt src/frontend/requirements.txt
RUN pip install --no-cache-dir -r src/frontend/requirements.txt

# Copy only the frontend code and what it shares with the others, not
# backend, client or tests. src/__init__.py makes src a package, src/common/
# holds the shared rules (decision 0012); the frontend imports them.
COPY src/__init__.py src/__init__.py
COPY src/common/ src/common/
COPY src/frontend/ src/frontend/

# Do not run as root: if the frontend is attacked, the attacker only has the
# rights of this simple user inside the container.
RUN useradd --create-home --uid 10001 mowato
USER 10001

# In the container the frontend must listen on all network interfaces,
# otherwise Traefik cannot reach it.
ENV MOWATO_HOST=0.0.0.0 \
    MOWATO_PORT=5000
EXPOSE 5000

CMD ["python", "-m", "src.frontend.app"]
