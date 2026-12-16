# -*- mode: ruby -*-
# Vagrantfile: describes the virtual machine (VM) in which MoWaTo runs.
#
#   vagrant up          create and set up the VM (first time: about 10 min)
#   vagrant ssh         log in to the VM
#   vagrant provision   run the setup scripts again (they are safe to repeat)
#   vagrant destroy     delete the VM, including the database
#
# Easier: python deploy/vagrant/setup_vm.py (checks the tools first).
# Full guide: docs/Deployment.md.
#
# What happens in the VM, in this order (scripts in deploy/vagrant/):
#   1. install-k3s.sh      K3s, a small Kubernetes
#   2. create-secrets.sh   random passwords and keys, stored only in the VM
#   3. start-database.sh   PostgreSQL as a Docker container, outside of K3s
#   4. install-keel.sh     Keel, which rolls out new images from GHCR
#   5. deploy.sh           backend and frontend into K3s (deploy/k3s/)
#
# After that every push to main reaches the VM by itself: GitHub builds the
# images, Keel in the VM asks GHCR every few minutes and rolls them out.
# GitHub never connects to the VM (pull principle).

# The fixed IP address of the VM in the host-only network. Clients and the
# hosts file point to it (backend.mowato.local, frontend.mowato.local).
VM_IP = "192.168.56.10"

# A fixed K3s version: every "vagrant up" builds the same cluster.
# Newer versions: https://github.com/k3s-io/k3s/releases
K3S_VERSION = "v1.37.3+k3s1"

Vagrant.configure("2") do |config|
  # Ubuntu 24.04 LTS, prepared for Vagrant by the Bento project.
  config.vm.box = "bento/ubuntu-24.04"
  config.vm.hostname = "mowato-k3s"

  # Host-only network: the VM is reachable from this computer under VM_IP,
  # but not from the internet.
  config.vm.network "private_network", ip: VM_IP

  config.vm.provider "virtualbox" do |vb|
    vb.name = "mowato-k3s"
    vb.cpus = 2
    vb.memory = 4096
  end

  # The project folder appears in the VM as /vagrant (shared folder).
  # The scripts read deploy/k3s/ and deploy/vagrant/keel.yaml from there.

  config.vm.provision "k3s", type: "shell",
    path: "deploy/vagrant/install-k3s.sh",
    env: { "K3S_VERSION" => K3S_VERSION, "VM_IP" => VM_IP }

  # The secrets come first: the database needs its password at the first start.
  config.vm.provision "secrets", type: "shell",
    path: "deploy/vagrant/create-secrets.sh",
    env: { "VM_IP" => VM_IP }

  config.vm.provision "database", type: "shell",
    path: "deploy/vagrant/start-database.sh",
    env: { "VM_IP" => VM_IP }

  config.vm.provision "keel", type: "shell",
    path: "deploy/vagrant/install-keel.sh"

  config.vm.provision "deploy", type: "shell",
    path: "deploy/vagrant/deploy.sh"
end
