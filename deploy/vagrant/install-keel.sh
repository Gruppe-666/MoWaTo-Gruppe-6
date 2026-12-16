#!/usr/bin/env bash
# Step 4 of the VM setup (see Vagrantfile): installs Keel.
#
# Keel rolls out new images from GHCR by itself (details: keel.yaml).
# Runs as root inside the VM. Safe to repeat.

set -euo pipefail

echo "==> Installing Keel"
kubectl apply -f /vagrant/deploy/vagrant/keel.yaml

# K3s starts a small job that installs the chart. Until it has finished,
# the deployment "keel" does not exist yet, so we first wait for it to appear.
echo "Waiting for Keel ..."
for _ in $(seq 1 60); do
    if kubectl get deployment keel --namespace keel >/dev/null 2>&1; then
        break
    fi
    sleep 5
done
kubectl rollout status deployment/keel --namespace keel --timeout=300s

echo "Keel is running."
