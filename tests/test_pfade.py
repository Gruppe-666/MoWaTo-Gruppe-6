from src.client import pfade


def test_windows_datenordner_nutzt_localappdata(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert pfade.datenordner_standard("nt") == tmp_path / "MoWaTo"


def test_linux_datenordner_nutzt_xdg_state_home(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))

    assert pfade.datenordner_standard("posix") == tmp_path / "MoWaTo"


def test_leere_umgebungsvariable_faellt_auf_home_zurueck(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_STATE_HOME", "")
    monkeypatch.setattr(pfade.Path, "home", lambda: tmp_path)

    assert pfade.datenordner_standard("posix") == (
        tmp_path / ".local" / "state" / "MoWaTo"
    )


def test_logordner_liegt_im_datenordner(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert pfade.logordner_standard("nt") == tmp_path / "MoWaTo" / "logs"
