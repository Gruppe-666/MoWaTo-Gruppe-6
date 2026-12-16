# Build instructions for the container image of the backend.
#
# Build (from the main folder of the repository; the dot at the end is the
# build context, i.e. the folder COPY may take files from):
#
#     docker build -f src/backend/Dockerfile -t mowato-backend .
#
# Start, e.g. to try it out (values are placeholders):
#
#     docker run --rm -p 5001:5001 -e MOWATO_DATABASE_URL=... \
#         -e MOWATO_CLIENT_KEY=... -e MOWATO_READ_KEY=... \
#         mowato-backend
#
# In production GitHub builds the image (.github/workflows/backend-image.yml)
# and K3s starts it (deploy/k3s/). See docs/Deployment.md.

# A slim official Python image, same version as in the CI.
FROM python:3.15-slim

# Python should not write .pyc files and should show output immediately.
# Otherwise log messages show up late in "kubectl logs".
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# First copy and install only the requirements. Docker remembers every step
# (cache). If only the code changes, pip does not have to run again.
COPY src/backend/requirements.txt src/backend/requirements.txt
RUN pip install --no-cache-dir -r src/backend/requirements.txt

# Copy only the backend code and what it shares with the others, not
# client, frontend or tests. src/__init__.py makes src a package, src/common/
# holds the field names of a measurement (decision 0012).
COPY src/__init__.py src/__init__.py
COPY src/common/ src/common/
COPY src/backend/ src/backend/

# Do not run as root: if the backend is attacked, the attacker only has the
# rights of this simple user inside the container.
RUN useradd --create-home --uid 10001 mowato
USER 10001

# In the container the backend must listen on all network interfaces,
# otherwise nobody can reach it from outside.
ENV MOWATO_HOST=0.0.0.0 \
    MOWATO_PORT=5001
EXPOSE 5001

CMD ["python", "-m", "src.backend.app"]
