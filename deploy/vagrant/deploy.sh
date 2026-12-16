#!/usr/bin/env bash
# Step 5 of the VM setup (see Vagrantfile): the first deploy.
#
# Applies all manifests in deploy/k3s/ (backend, frontend, ingress, cleanup)
# and waits until the apps run. Later versions arrive through Keel; only
# changes to the manifests themselves need this script again:
#
#   vagrant provision --provision-with deploy
#
# Runs as root inside the VM. Safe to repeat.

set -euo pipefail

echo "==> Applying deploy/k3s/"
kubectl apply -f /vagrant/deploy/k3s/

# Wait for every deployment in the namespace mowato. If an image is not on
# GHCR yet (e.g. before the first push to main), the VM is still usable:
# Keel rolls the app out as soon as the image exists. So this is a warning,
# not an error that stops "vagrant up".
problems=0
for deployment in $(kubectl get deployments --namespace mowato -o name); do
    echo "Waiting for ${deployment} ..."
    if ! kubectl rollout status "${deployment}" --namespace mowato --timeout=180s; then
        problems=$((problems + 1))
        echo "WARNING: ${deployment} is not ready. Check with:" >&2
        echo "  vagrant ssh -c 'kubectl get pods -n mowato'" >&2
        echo "  vagrant ssh -c 'kubectl describe ${deployment} -n mowato'" >&2
    fi
done

kubectl get pods --namespace mowato
if [ "${problems}" -eq 0 ]; then
    echo "Deploy finished. Guide: docs/Deployment.md"
else
    echo "Deploy finished with ${problems} warning(s), see above." >&2
fi
