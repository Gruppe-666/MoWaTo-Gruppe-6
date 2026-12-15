"""Tests für src/client/autostart.py.

Hier wird nichts wirklich eingerichtet. Statt schtasks oder systemctl
aufzurufen, merkt sich eine falsche Funktion nur die Befehle.
"""

from src.client import autostart


class FalscheAusfuehrung:
    """Attrappe für befehl_ausfuehren: merkt sich nur die Befehle."""

    def __init__(self):
        self.befehle = []

    def __call__(self, befehl, pruefen=True):
        self.befehle.append(befehl)


def test_windows_befehl_setzt_pfade_mit_leerzeichen_in_anfuehrungszeichen():
    befehle = autostart.windows_befehle(
        r"C:\Program Files\Python\pythonw.exe", r"C:\Mein Ordner\mowato.py")

    anlegen = befehle[0]
    aufruf = anlegen[anlegen.index("/TR") + 1]
    assert aufruf == (r'"C:\Program Files\Python\pythonw.exe" '
                      r'"C:\Mein Ordner\mowato.py" lauf')
    assert "/RL" not in anlegen          # ohne Adminrechte (Entscheidung 0009)
    assert ["/SC", "MINUTE", "/MO", "1"] == anlegen[5:9]
    assert befehle[1] == ["schtasks", "/Run", "/TN", autostart.AUFGABENNAME]


def test_hintergrund_interpreter_nimmt_pythonw_wenn_vorhanden(tmp_path):
    python = tmp_path / "python.exe"
    (tmp_path / "pythonw.exe").write_text("", encoding="utf-8")

    assert autostart.hintergrund_interpreter(python, "nt") == str(
        tmp_path / "pythonw.exe")
    assert autostart.hintergrund_interpreter(python, "posix") == str(python)


def test_systemd_dateien():
    dateien = autostart.systemd_dateien("/venv/bin/python", "/repo/mowato.py")

    service = dateien["mowato-agent.service"]
    timer = dateien["mowato-agent.timer"]
    assert 'ExecStart="/venv/bin/python" "/repo/mowato.py" lauf' in service
    assert "Type=oneshot" in service
    assert "OnUnitActiveSec=1min" in timer
    assert "WantedBy=timers.target" in timer


def test_linux_einrichten_und_entfernen(tmp_path):
    ausfuehrung = FalscheAusfuehrung()

    autostart.linux_einrichten(ausfuehrung, ordner=tmp_path)

    assert (tmp_path / "mowato-agent.service").exists()
    assert (tmp_path / "mowato-agent.timer").exists()
    assert ["systemctl", "--user", "enable", "--now",
            "mowato-agent.timer"] in ausfuehrung.befehle

    autostart.linux_entfernen(ausfuehrung, ordner=tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_windows_einrichten_entfernt_alte_aufgabe(monkeypatch):
    ausfuehrung = FalscheAusfuehrung()

    autostart.windows_einrichten(ausfuehrung)

    assert ausfuehrung.befehle[0] == [
        "schtasks", "/Delete", "/F", "/TN", autostart.ALTER_AUFGABENNAME]
    assert ausfuehrung.befehle[1][:2] == ["schtasks", "/Create"]


def test_startdatei_gibt_es():
    assert autostart.STARTDATEI.name == "mowato.py"
    assert autostart.STARTDATEI.is_file()


# --- Fertige Datei (PyInstaller) statt python mowato.py ---


def test_hintergrund_variante_gilt_auch_fuer_den_fertigen_agenten(tmp_path):
    agent = tmp_path / "mowato-agent.exe"
    (tmp_path / "mowato-agentw.exe").write_text("", encoding="utf-8")

    assert autostart.hintergrund_interpreter(agent, "nt") == str(
        tmp_path / "mowato-agentw.exe")


def test_startprogramm_aus_dem_repository_braucht_mowato_py():
    programm, startdatei = autostart.startprogramm(
        eingefroren=False, programm="/venv/bin/python", betriebssystem="posix")

    assert programm == "/venv/bin/python"
    assert startdatei == autostart.STARTDATEI


def test_startprogramm_als_fertige_datei_startet_sich_selbst():
    programm, startdatei = autostart.startprogramm(
        eingefroren=True, programm="/opt/mowato/mowato-agent",
        betriebssystem="posix")

    assert programm == "/opt/mowato/mowato-agent"
    assert startdatei is None


def test_windows_befehl_fuer_fertige_datei_ohne_startdatei():
    befehle = autostart.windows_befehle(r"C:\MoWaTo\mowato-agentw.exe", None)

    anlegen = befehle[0]
    assert anlegen[anlegen.index("/TR") + 1] == r"C:\MoWaTo\mowato-agentw.exe lauf"


def test_systemd_dateien_fuer_fertige_datei():
    dateien = autostart.systemd_dateien("/opt/mowato/mowato-agent", None)

    assert 'ExecStart="/opt/mowato/mowato-agent" lauf' in dateien["mowato-agent.service"]
