from types import SimpleNamespace

from src.client import monitoring
import pytest

from src.client.alarm import HARD, OK

def test_plattenplatz_ermitteln_uses_requested_path(monkeypatch):
    expected = SimpleNamespace(
        total=1024**3, used=512 * 1024**2, free=512 * 1024**2, percent=50
    )
    paths = []

    def fake_disk_usage(path):
        paths.append(path)
        return expected

    monkeypatch.setattr(
        monitoring.sammler.psutil,
        "disk_usage",
        fake_disk_usage,
    )

    result = monitoring.plattenplatz_ermitteln("C:\\")

    assert result is expected
    assert paths == ["C:\\"]


def test_plattenplatz_ermitteln_defaults_to_c_drive(monkeypatch, capsys):
    expected = SimpleNamespace(
        total=1024**3, used=512 * 1024**2, free=512 * 1024**2, percent=50
    )
    paths = []
    monkeypatch.setattr(
        monitoring.sammler.psutil,
        "disk_usage",
        lambda path: paths.append(path) or expected,
    )

    result = monitoring.plattenplatz_ermitteln()

    assert result is expected
    assert paths == ["C:/"]
    assert capsys.readouterr().out == (
        "Gesamtspeicher: 1.00 GiB\n"
        "Belegter Speicher: 0.50 GiB\n"
        "Freier Speicher: 0.50 GiB\n"
        "Auslastung: 50%\n"
    )

def test_prozessanzahl_ermitteln_zaehlt_pids(monkeypatch, capsys):
    monkeypatch.setattr(
        monitoring.sammler.psutil,
        "pids",
        lambda: [1, 2, 3],
    )

    assert monitoring.prozessanzahl_ermitteln() == 3
    assert "3" in capsys.readouterr().out


def test_plattenplatz_ueber_hardlimit_loest_log_und_mail_aus(monkeypatch, tmp_path):
    speicher = SimpleNamespace(total=1024**3, used=0, free=0, percent=95)
    monkeypatch.setattr(
        monitoring.sammler.psutil,
        "disk_usage",
        lambda pfad: speicher,
    )
    logdatei = tmp_path / "alarm.log"
    gesendet = []

    stufe = monitoring.plattenplatz_pruefen(
        80, 90, "/", logdatei=str(logdatei),
        mail_einstellungen={"empfaenger": "x"},
        mail_sender=lambda meldung, einstellungen: gesendet.append(meldung))

    assert stufe == HARD
    assert len(gesendet) == 1
    assert "95" in logdatei.read_text(encoding="utf-8")


def test_prozesse_unter_softlimit_schreiben_kein_log(monkeypatch, tmp_path):
    monkeypatch.setattr(
        monitoring.sammler.psutil,
        "pids",
        lambda: list(range(10)),
    )
    logdatei = tmp_path / "alarm.log"

    stufe = monitoring.prozesse_pruefen(100, 200, logdatei=str(logdatei))

    assert stufe == OK
    assert not logdatei.exists()


def test_check_processes_prueft_nur_prozesse(monkeypatch):
    aufrufe = []
    monkeypatch.setattr(monitoring, "plattenplatz_pruefen",
                        lambda *args, **kwargs: aufrufe.append("disk"))
    monkeypatch.setattr(monitoring, "prozesse_pruefen",
                        lambda *args, **kwargs: aufrufe.append("processes"))

    monitoring.main(["--check", "processes"])

    assert aufrufe == ["processes"]


def test_ohne_empfaenger_gibt_es_keine_mail_einstellungen():
    parameter = monitoring.lese_parameter([])

    assert monitoring.baue_mail_einstellungen(parameter) is None


def test_hilfe_zeigt_parameter_und_beendet_programm(capsys):
    with pytest.raises(SystemExit) as fehler:
        monitoring.lese_parameter(["-h"])

    assert fehler.value.code == 0
    assert "--check" in capsys.readouterr().out

def test_prozesse_pruefen_schreibt_messdaten_log(monkeypatch, tmp_path):
    monkeypatch.setattr(monitoring.sammler.psutil, "pids", lambda: [1, 2, 3])
    messdaten = tmp_path / "logs" / "messdaten.log"

    monitoring.prozesse_pruefen(
        100, 200,
        messdaten_logdatei=messdaten,
        logdatei=str(tmp_path / "alarm.log"),
    )

    assert "Laufende Prozesse: 3" in messdaten.read_text(encoding="utf-8")
