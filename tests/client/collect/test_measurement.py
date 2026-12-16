"""Tests for src/client/measurement.py.

psutil is replaced by fakes (monkeypatch). That way the measurements are
fixed and the tests run the same on every computer.
"""

import socket
from types import SimpleNamespace

import psutil

from src.client.collect import measurement


def partition(path, fstype="ext4", opts="rw"):
    """Builds a fake partition, as psutil.disk_partitions returns it."""
    return SimpleNamespace(mountpoint=path, device=f"/dev{path}",
                           fstype=fstype, opts=opts)


def test_snap_and_cd_drives_are_not_disks():
    assert measurement.is_real_disk(partition("/"))
    assert not measurement.is_real_disk(partition("/snap/x", "squashfs"))
    assert not measurement.is_real_disk(partition("D:\\", "", "cdrom"))


def test_disks_without_snap_without_errors_and_without_duplicates(monkeypatch):
    partitions = [
        partition("/"),
        partition("/"),                          # duplicate
        partition("/snap/core", "squashfs"),     # snap: always 100 %
        partition("/broken"),                    # raises OSError
        partition("/empty"),                     # size 0
    ]
    usage = {
        "/": SimpleNamespace(total=100 * 1024**3, used=40 * 1024**3,
                             free=60 * 1024**3, percent=40.0),
        "/empty": SimpleNamespace(total=0, used=0, free=0, percent=0.0),
    }

    def fake_usage(path):
        if path not in usage:
            raise OSError("no medium")
        return usage[path]

    monkeypatch.setattr(measurement.psutil, "disk_partitions", lambda all: partitions)
    monkeypatch.setattr(measurement.psutil, "disk_usage", fake_usage)

    result = measurement.measure_disks()

    assert [disk["path"] for disk in result] == ["/"]
    assert result[0]["usage_percent"] == 40.0
    assert result[0]["free_gib"] == 60.0


def test_cpu_total_is_the_average_of_the_cores(monkeypatch):
    monkeypatch.setattr(measurement.psutil, "cpu_percent",
                        lambda interval, percpu: [20.0, 40.0, 60.0, 80.0])
    monkeypatch.setattr(measurement.psutil, "cpu_freq", lambda: None)
    monkeypatch.setattr(measurement.psutil, "cpu_count", lambda logical: 4)
    monkeypatch.setattr(measurement.psutil, "getloadavg", lambda: (1.0, 0.5, 0.25))

    cpu = measurement.measure_cpu(duration=0)

    assert cpu["usage_percent"] == 50.0
    assert cpu["frequency_mhz"] is None
    assert cpu["load_average"] == [1.0, 0.5, 0.25]


class FakeProcess:
    """Fake for psutil.Process: first CPU call 0, second the real value."""

    def __init__(self, pid, name, cpu, ram, disappears=False):
        self.info = {"pid": pid, "name": name, "username": "anna"}
        self.cpu_values = [0.0, cpu]
        self.ram = ram
        self.disappears = disappears

    def cpu_percent(self, interval=None):
        if self.disappears and len(self.cpu_values) == 1:
            raise psutil.NoSuchProcess(self.info["pid"])
        return self.cpu_values.pop(0)

    def memory_percent(self):
        return self.ram


def test_process_cpu_usage_needs_two_calls_and_is_divided_by_cores(monkeypatch):
    processes = [
        FakeProcess(0, "System Idle Process", 700.0, 0.0),
        FakeProcess(10, "calculator", 200.0, 5.0),
        FakeProcess(11, "browser", 40.0, 30.0),
        FakeProcess(12, "gone", 10.0, 1.0, disappears=True),
    ]
    monkeypatch.setattr(measurement.psutil, "process_iter", lambda attrs: processes)
    monkeypatch.setattr(measurement.psutil, "cpu_count", lambda logical: 4)

    prepared = measurement.prepare_processes()
    result = measurement.evaluate_processes(prepared, process_limit=1)

    assert result["count"] == 4
    # 200 % on 4 cores is 50 % of the whole CPU.
    assert result["by_cpu"] == [{"pid": 10, "name": "calculator", "user": "anna",
                                 "cpu_percent": 50.0, "ram_percent": 5.0}]
    assert result["by_ram"][0]["name"] == "browser"


def test_network_leaves_out_only_loopback(monkeypatch):
    counters = SimpleNamespace(bytes_sent=2 * 1024**2, bytes_recv=1024**2,
                               errin=0, errout=1)
    status = {"lo": SimpleNamespace(isup=True, speed=0),
              "eth0": SimpleNamespace(isup=True, speed=1000)}
    addresses = {"lo": [SimpleNamespace(family=socket.AF_INET, address="127.0.0.1")],
                 "eth0": [SimpleNamespace(family=socket.AF_INET, address="10.0.0.5")]}
    monkeypatch.setattr(measurement.psutil, "net_io_counters", lambda: counters)
    monkeypatch.setattr(measurement.psutil, "net_if_stats", lambda: status)
    monkeypatch.setattr(measurement.psutil, "net_if_addrs", lambda: addresses)

    network = measurement.measure_network()

    assert network["sent_mib"] == 2.0
    assert network["interfaces"] == [{"name": "eth0", "up": True,
                                      "speed_mbit": 1000, "ipv4": ["10.0.0.5"]}]


def test_no_battery_gives_none(monkeypatch):
    monkeypatch.setattr(measurement.psutil, "sensors_battery", lambda: None)
    assert measurement.measure_battery() is None


def test_battery_with_charge(monkeypatch):
    battery = SimpleNamespace(percent=79.6, power_plugged=False)
    monkeypatch.setattr(measurement.psutil, "sensors_battery", lambda: battery)
    assert measurement.measure_battery() == {"charge_percent": 80,
                                             "power_plugged": False}


def test_uptime_in_seconds(monkeypatch):
    monkeypatch.setattr(measurement.psutil, "boot_time", lambda: 1000.0)
    assert measurement.measure_uptime(now_seconds=4600.5)["uptime_seconds"] == 3600


def test_timestamp_has_no_time_zone():
    # The backend rejects timestamps with a time zone (docs/API.md).
    timestamp = measurement.current_timestamp()
    assert "+" not in timestamp and not timestamp.endswith("Z")


def test_measure_all_on_this_computer(monkeypatch):
    # Real measurement without fakes: does it run on Windows and Linux (CI)?
    # Only the temperature is replaced: sensors differ per computer, and
    # Windows does not measure it (decision 0019). The temperature has its
    # own tests with fakes (test_temperature.py).
    monkeypatch.setattr(measurement, "measure_temperature", lambda: {
        "cpu_celsius": None, "values": [], "hint": "replaced in the test"})

    measurements = measurement.measure_all(process_limit=3, duration=0.1)

    assert set(measurements) == {
        "timestamp", "system", "cpu", "ram", "disks", "network",
        "processes", "users", "uptime", "battery", "temperature",
    }
    assert len(measurements["processes"]["by_cpu"]) <= 3
    assert measurements["disks"], "at least one disk expected"


def test_kernel_threads_are_recognised_only_on_linux():
    kthreadd = SimpleNamespace(info={"pid": 2, "ppid": 0})
    thread = SimpleNamespace(info={"pid": 17, "ppid": 2})
    program = SimpleNamespace(info={"pid": 4000, "ppid": 1})

    assert measurement.is_kernel_thread(kthreadd, linux=True)
    assert measurement.is_kernel_thread(thread, linux=True)
    assert not measurement.is_kernel_thread(program, linux=True)
    # On Windows PID 2 has no special meaning.
    assert not measurement.is_kernel_thread(thread, linux=False)


def fake_loginctl(arguments):
    """Answers like loginctl with one login and one background session."""
    if arguments[0] == "list-sessions":
        return "2 1000 anna seat0 100 user tty2 no -\n3 1000 anna - 101 manager - no -\n"
    return (
        "Name=anna\nTTY=tty2\nRemoteHost=\nTimestamp=Tue 2026-12-15 09:27:32 CET\nClass=user\n"
        "\n"
        "Name=anna\nTTY=\nRemoteHost=\nTimestamp=Tue 2026-12-15 09:27:32 CET\nClass=manager\n"
    )


def test_users_from_logind_keeps_only_logins():
    users = measurement.users_from_logind(execute=fake_loginctl)

    assert users == [{
        "name": "anna", "terminal": "tty2", "host": None,
        "logged_in_since": "2026-12-15T09:27:32",
    }]


def test_users_from_logind_without_loginctl():
    # run_loginctl returns "" if the command is missing or fails.
    assert measurement.users_from_logind(execute=lambda arguments: "") == []


def test_users_fall_back_to_logind_when_psutil_finds_nobody(monkeypatch):
    monkeypatch.setattr(measurement.psutil, "users", lambda: [])
    monkeypatch.setattr(measurement, "users_from_logind", lambda: ["from logind"])

    assert measurement.measure_users(linux=True) == ["from logind"]
    assert measurement.measure_users(linux=False) == []
