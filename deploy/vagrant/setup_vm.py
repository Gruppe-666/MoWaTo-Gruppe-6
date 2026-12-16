"""Starts the MoWaTo VM and checks that backend and frontend answer.

Runs on Windows and Linux, from any folder:

    python deploy/vagrant/setup_vm.py          # vagrant up, then check
    python deploy/vagrant/setup_vm.py check    # only check

What the VM does during "vagrant up" is described in the Vagrantfile.
Full guide: docs/Deployment.md.

Only the standard library is used, so the script works without the
packages of the project.
"""

import argparse
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

# Same address as VM_IP in the Vagrantfile.
VM_IP = "192.168.56.10"

# The folder with the Vagrantfile: two levels above this file.
PROJECT_FOLDER = Path(__file__).resolve().parents[2]

# Name in the hosts file and path that answers with 200 when the app runs.
SERVICES = {
    "backend": ("backend.mowato.local", "/status"),
    "frontend": ("frontend.mowato.local", "/"),
}

# VirtualBox on Windows often is not on the PATH, but in this folder.
VIRTUALBOX_WINDOWS = Path(r"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe")


def find_missing_tools(which=shutil.which, operating_system=None):
    """Returns the names of the tools that are not installed."""
    operating_system = operating_system or os.name
    missing = []
    if which("vagrant") is None:
        missing.append("Vagrant (https://developer.hashicorp.com/vagrant/install)")
    virtualbox_found = which("VBoxManage") is not None
    if not virtualbox_found and operating_system == "nt":
        virtualbox_found = VIRTUALBOX_WINDOWS.is_file()
    if not virtualbox_found:
        missing.append("VirtualBox (https://www.virtualbox.org/wiki/Downloads)")
    return missing


def check_service(host_name, path, ip=VM_IP, timeout=5):
    """Asks one app in the VM and returns (ok, text for the user).

    The request goes to the IP of the VM, with the name in the Host header.
    The ingress of K3s uses that name to choose the app. So this check
    works even before the name is in the hosts file.
    """
    request = urllib.request.Request(f"http://{ip}{path}", headers={"Host": host_name})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return True, f"HTTP {answer.status}"
    except urllib.error.HTTPError as error:
        return False, f"HTTP {error.code}"
    except (urllib.error.URLError, OSError) as error:
        return False, f"not reachable ({error})"


def check_all():
    """Checks all apps, prints the result and returns True if all answer."""
    all_ok = True
    for name, (host_name, path) in SERVICES.items():
        ok, text = check_service(host_name, path)
        mark = "OK  " if ok else "FAIL"
        print(f"[{mark}] {name:<8} http://{host_name}{path}  {text}")
        all_ok = all_ok and ok
    return all_ok


def print_next_steps():
    """Shows what the user still has to do once."""
    names = " ".join(host for host, _ in SERVICES.values())
    print()
    print("Next steps (details: docs/Deployment.md):")
    print(f"  1. Add to the hosts file:  {VM_IP}  {names}")
    print("     Linux: /etc/hosts   Windows: C:\\Windows\\System32\\drivers\\etc\\hosts")
    print("  2. Open http://frontend.mowato.local in the browser.")
    print("  3. Client key for config.json (shown only in your terminal):")
    print("     vagrant ssh -c \"sudo grep MOWATO_CLIENT_KEY /etc/mowato/secrets.env\"")


def main(arguments=None):
    """Starts the chosen command and returns the exit code."""
    parser = argparse.ArgumentParser(
        description="Start the MoWaTo VM (Vagrant) and check the apps.")
    parser.add_argument("command", nargs="?", default="up", choices=["up", "check"],
                        help="up: vagrant up and check (default); check: only check")
    command = parser.parse_args(arguments).command

    if command == "up":
        missing = find_missing_tools()
        if missing:
            print("Please install first:")
            for tool in missing:
                print(f"  - {tool}")
            return 1
        print(f"vagrant up in {PROJECT_FOLDER} (the first time takes about 10 minutes)")
        # check=False: no exception on failure, we look at the return code
        # ourselves and print a hint instead of a long traceback.
        result = subprocess.run(["vagrant", "up"], check=False, cwd=PROJECT_FOLDER)
        if result.returncode != 0:
            print("vagrant up failed, see the output above and docs/Deployment.md.")
            return result.returncode

    all_ok = check_all()
    print_next_steps()
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
