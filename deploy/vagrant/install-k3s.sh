#!/usr/bin/env bash
# Step 1 of the VM setup (see Vagrantfile): installs K3s.
#
# Runs as root inside the VM. Safe to repeat: if K3s is already installed
# in the right version, nothing changes.
#
# Environment variables (set by the Vagrantfile):
#   K3S_VERSION  e.g. v1.37.3+k3s1
#   VM_IP        e.g. 192.168.56.10

# Stop at the first error (-e), on unset variables (-u) and on errors inside
# a pipe (-o pipefail). Without this, a failed step would go unnoticed.
set -euo pipefail

: "${K3S_VERSION:?K3S_VERSION is missing}"
: "${VM_IP:?VM_IP is missing}"

echo "==> K3s ${K3S_VERSION} on ${VM_IP}"

# The VM has two network cards: one for NAT (internet) and one for the
# host-only network with VM_IP. K3s must use the second one, otherwise it
# announces the NAT address 10.0.2.15, which no other computer can reach.
interface=$(ip -o -4 addr show | awk -v ip="${VM_IP}" '$4 ~ "^"ip"/" {print $2}')
if [ -z "${interface}" ]; then
    echo "No network card has the address ${VM_IP}." >&2
    exit 1
fi

# The settings of K3s in a file instead of a long command line.
# K3s reads this file at every start.
mkdir -p /etc/rancher/k3s
cat > /etc/rancher/k3s/config.yaml <<EOF
node-ip: ${VM_IP}
flannel-iface: ${interface}
# Only root may read the access file for the cluster (admin rights).
write-kubeconfig-mode: "0600"
EOF

installed=$(k3s --version 2>/dev/null | head -n 1 || true)
if [[ "${installed}" == *"${K3S_VERSION}"* ]]; then
    echo "K3s ${K3S_VERSION} is already installed."
else
    # The official install script. It sets up K3s as a systemd service and
    # creates the command kubectl.
    curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION="${K3S_VERSION}" sh -
fi

# Wait until the node exists and is ready. Right after the start, K3s
# needs a moment before kubectl can answer. After that the list of nodes is
# still empty for a while, and "kubectl wait" fails on an empty list. So we
# wait until a node shows up.
echo "Waiting for the K3s node ..."
for _ in $(seq 1 60); do
    if kubectl get nodes -o name 2>/dev/null | grep -q .; then
        break
    fi
    sleep 5
done
kubectl wait --for=condition=Ready node --all --timeout=300s

# Give the user vagrant its own copy of the access file, so that
# "vagrant ssh" and then "kubectl get pods -A" works without sudo.
mkdir -p /home/vagrant/.kube
cp /etc/rancher/k3s/k3s.yaml /home/vagrant/.kube/config
chown -R vagrant:vagrant /home/vagrant/.kube
chmod 600 /home/vagrant/.kube/config

# The kubectl of K3s ignores ~/.kube/config unless KUBECONFIG names it.
# Files in /etc/profile.d are read at every login, so also by "vagrant ssh".
cat > /etc/profile.d/mowato-kubeconfig.sh <<'EOF2'
if [ -r "$HOME/.kube/config" ]; then
    export KUBECONFIG="$HOME/.kube/config"
fi
EOF2

echo "K3s is ready."
