from src.client.system import paths


def test_windows_data_dir_uses_localappdata(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert paths.default_data_dir("nt") == tmp_path / "MoWaTo"


def test_linux_data_dir_uses_xdg_state_home(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))

    assert paths.default_data_dir("posix") == tmp_path / "MoWaTo"


def test_empty_environment_variable_falls_back_to_home(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_STATE_HOME", "")
    monkeypatch.setattr(paths.Path, "home", lambda: tmp_path)

    assert paths.default_data_dir("posix") == (
        tmp_path / ".local" / "state" / "MoWaTo"
    )


def test_log_dir_is_inside_the_data_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert paths.default_log_dir("nt") == tmp_path / "MoWaTo" / "logs"
