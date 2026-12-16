"""Module measurement: collects all measurements of the computer with psutil.

Each function measures exactly one area (CPU, RAM, disks, ...) and returns a
dictionary or a list. These values can be saved or sent as JSON directly.
measure_all() puts all areas together.

Runs on Windows and Linux. What a computer does not provide (battery, CPU
frequency, temperature) is None or an empty list.
"""

import os
import platform
import socket
import subprocess
import time
from datetime import datetime

import psutil

from src.client.collect.temperature import measure_temperature

# File systems that are not real disks. Snap packages on Linux, for example,
# are squashfs images that are always 100 % full. Without this filter every
# Ubuntu computer would raise a disk alarm all the time.
# iso9660 and udf are CDs and DVDs, which are also always "full".
NOT_A_DISK = {"squashfs", "iso9660", "udf"}


def to_gib(byte_count):
    """Converts bytes to gibibytes (GiB), rounded to two decimals."""
    return round(byte_count / 1024**3, 2)


def to_mib(byte_count):
    """Converts bytes to mebibytes (MiB), rounded to one decimal."""
    return round(byte_count / 1024**2, 1)


def current_timestamp():
    """Returns the current local time in ISO format without a time zone."""
    # Without a time zone, because the backend requires that (docs/API.md).
    return datetime.now().isoformat(timespec="seconds")


def measure_system():
    """Determines hostname, operating system and processor."""
    return {
        "hostname": socket.gethostname(),
        "operating_system": platform.system(),
        "os_version": platform.release(),
        "os_build": platform.version(),
        "architecture": platform.machine(),
        "processor": platform.processor() or None,
        "python_version": platform.python_version(),
    }


def measure_cpu(duration=0.5):
    """Measures CPU usage over `duration` seconds, in total and per core.

    psutil compares two points in time for this. That is why the function
    waits `duration` seconds.
    """
    per_core = psutil.cpu_percent(interval=duration, percpu=True)
    total = round(sum(per_core) / len(per_core), 1) if per_core else 0.0

    frequency = psutil.cpu_freq()
    try:
        load_1, load_5, load_15 = psutil.getloadavg()
        load_average = [round(load_1, 2), round(load_5, 2), round(load_15, 2)]
    except (AttributeError, OSError):
        load_average = None

    return {
        "usage_percent": total,
        "usage_per_core_percent": per_core,
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_cores": psutil.cpu_count(logical=True),
        "frequency_mhz": round(frequency.current) if frequency else None,
        "max_frequency_mhz": (
            round(frequency.max) if frequency and frequency.max else None),
        # Average number of waiting processes over 1, 5 and 15 minutes.
        "load_average": load_average,
    }


def measure_ram():
    """Determines main memory (RAM) and swap."""
    ram = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {
        "total_gib": to_gib(ram.total),
        "available_gib": to_gib(ram.available),
        "used_gib": to_gib(ram.total - ram.available),
        "usage_percent": ram.percent,
        "swap_total_gib": to_gib(swap.total),
        "swap_used_gib": to_gib(swap.used),
        "swap_usage_percent": swap.percent,
    }


def is_real_disk(partition):
    """Checks whether a partition is a real disk (no CD, no snap)."""
    if partition.fstype.lower() in NOT_A_DISK:
        return False
    # Empty CD drives on Windows have the option "cdrom".
    return "cdrom" not in partition.opts


def measure_disks():
    """Determines size and usage of all real disks."""
    disks = []
    already_seen = set()

    for partition in psutil.disk_partitions(all=False):
        if partition.mountpoint in already_seen:
            continue
        if not is_real_disk(partition):
            continue
        already_seen.add(partition.mountpoint)

        try:
            usage = psutil.disk_usage(partition.mountpoint)
        except OSError:
            # Happens with drives without a medium or without read rights.
            continue
        if usage.total == 0:
            continue

        disks.append({
            "path": partition.mountpoint,
            "device": partition.device,
            "file_system": partition.fstype,
            "total_gib": to_gib(usage.total),
            "used_gib": to_gib(usage.used),
            "free_gib": to_gib(usage.free),
            "usage_percent": usage.percent,
        })
    return disks


def measure_network():
    """Determines sent and received data and the network interfaces."""
    counters = psutil.net_io_counters()
    status_per_interface = psutil.net_if_stats()
    addresses_per_interface = psutil.net_if_addrs()

    interfaces = []
    for name, status in sorted(status_per_interface.items()):
        ipv4 = [
            address.address
            for address in addresses_per_interface.get(name, [])
            if address.family == socket.AF_INET
        ]
        # 127.0.0.1 is the computer itself and says nothing about the network.
        if ipv4 == ["127.0.0.1"]:
            continue
        interfaces.append({
            "name": name,
            "up": status.isup,
            "speed_mbit": status.speed or None,
            "ipv4": ipv4,
        })

    return {
        # Counters since the system started.
        "sent_mib": to_mib(counters.bytes_sent),
        "received_mib": to_mib(counters.bytes_recv),
        "errors_in": counters.errin,
        "errors_out": counters.errout,
        "interfaces": interfaces,
    }


def is_kernel_thread(process, linux=psutil.LINUX):
    """Checks whether a process is an internal thread of the Linux kernel.

    psutil lists them like programs, often more than 100 of them. They would
    push every Linux computer over the limit for the number of processes.
    All of them are kthreadd (PID 2) or one of its children.
    """
    return linux and (process.info["pid"] == 2 or process.info.get("ppid") == 2)


def prepare_processes():
    """Gets all processes and starts the CPU measurement for each one.

    psutil can only calculate the CPU usage of a process as the difference
    between two calls. The first call always returns 0. This function makes
    the first call, evaluate_processes() makes the second one later.
    """
    processes = []
    for process in psutil.process_iter(["pid", "ppid", "name", "username"]):
        if is_kernel_thread(process):
            continue
        try:
            process.cpu_percent(interval=None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        processes.append(process)
    return processes


def evaluate_processes(processes, process_limit=5):
    """Reads CPU and RAM usage of the processes and returns the largest ones."""
    cores = psutil.cpu_count(logical=True) or 1
    entries = []

    for process in processes:
        # PID 0 is the "System Idle Process" on Windows. It shows the free
        # CPU time and would otherwise always be the "largest" process.
        if process.info["pid"] == 0:
            continue
        try:
            # psutil counts up to 100 % per core. Divided by the number of
            # cores this gives the share of the whole CPU, as in Task Manager.
            cpu = process.cpu_percent(interval=None) / cores
            ram = process.memory_percent()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        entries.append({
            "pid": process.info["pid"],
            "name": process.info["name"],
            "user": process.info["username"],
            "cpu_percent": round(cpu, 1),
            "ram_percent": round(ram, 1),
        })

    by_cpu = sorted(entries, key=lambda entry: entry["cpu_percent"], reverse=True)
    by_ram = sorted(entries, key=lambda entry: entry["ram_percent"], reverse=True)
    return {
        "count": len(processes),
        "by_cpu": by_cpu[:process_limit],
        "by_ram": by_ram[:process_limit],
    }


def run_loginctl(arguments):
    """Runs loginctl and returns its output, or "" if that does not work."""
    try:
        return subprocess.run(
            ["loginctl", *arguments], capture_output=True, text=True,
            check=True, timeout=5,
            # English output, whatever language the computer uses.
            env=os.environ | {"LC_ALL": "C"}).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def users_from_logind(execute=run_loginctl):
    """Asks systemd (loginctl) who is logged in.

    Newer Linux systems such as Ubuntu 26.04 no longer write the file utmp.
    psutil.users() reads that file and then finds nobody.
    """
    listing = execute(["list-sessions", "--no-legend"])
    session_ids = [line.split()[0] for line in listing.splitlines() if line.strip()]
    if not session_ids:
        return []

    # One block of "Name=value" lines per session, separated by empty lines.
    # loginctl needs one -p per value; it does not accept a list with commas.
    details = execute([
        "show-session", *session_ids, "-p", "Name", "-p", "TTY",
        "-p", "RemoteHost", "-p", "Timestamp", "-p", "Class"])

    users = []
    for block in details.strip().split("\n\n"):
        values = dict(
            line.split("=", 1) for line in block.splitlines() if "=" in line)
        # Other classes are not logins, e.g. "manager" for background services.
        if values.get("Class") != "user":
            continue
        # The value looks like "Tue 2026-12-15 09:27:32 CET" (local time).
        try:
            date, clock = values["Timestamp"].split()[1:3]
            started = datetime.fromisoformat(f"{date}T{clock}")
        except (KeyError, ValueError):
            continue
        users.append({
            "name": values.get("Name"),
            "terminal": values.get("TTY") or None,
            "host": values.get("RemoteHost") or None,
            "logged_in_since": started.isoformat(timespec="seconds"),
        })
    return users


def measure_users(linux=psutil.LINUX):
    """Determines the logged-in users and when they logged in."""
    users = [
        {
            "name": user.name,
            "terminal": user.terminal,
            "host": user.host,
            "logged_in_since": datetime.fromtimestamp(
                user.started).isoformat(timespec="seconds"),
        }
        for user in psutil.users()
    ]
    if not users and linux:
        return users_from_logind()
    return users


def measure_uptime(now_seconds=None):
    """Determines boot time and uptime of the computer since the last start."""
    boot_time = psutil.boot_time()
    if now_seconds is None:
        now_seconds = time.time()
    return {
        "boot_time": datetime.fromtimestamp(boot_time).isoformat(timespec="seconds"),
        "uptime_seconds": max(0, int(now_seconds - boot_time)),
    }


def measure_battery():
    """Determines the battery level, or None if the computer has no battery."""
    # Not every system knows sensors_battery, so getattr with a fallback.
    battery_function = getattr(psutil, "sensors_battery", None)
    battery = battery_function() if battery_function else None
    if battery is None:
        return None
    return {
        "charge_percent": round(battery.percent),
        "power_plugged": battery.power_plugged,
    }


def measure_all(process_limit=5, duration=0.5):
    """Collects all measurements and returns them as one dictionary."""
    timestamp = current_timestamp()

    # The order matters: the CPU measurement waits `duration` seconds. We use
    # this pause as the pause between the two calls for the CPU usage of
    # the processes as well (see prepare_processes).
    processes = prepare_processes()
    cpu = measure_cpu(duration)

    return {
        "timestamp": timestamp,
        "system": measure_system(),
        "cpu": cpu,
        "ram": measure_ram(),
        "disks": measure_disks(),
        "network": measure_network(),
        "processes": evaluate_processes(processes, process_limit),
        "users": measure_users(),
        "uptime": measure_uptime(),
        "battery": measure_battery(),
        "temperature": measure_temperature(),
    }
