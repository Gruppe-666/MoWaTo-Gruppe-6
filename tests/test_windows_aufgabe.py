from src.client import windows_aufgabe


def test_hintergrund_interpreter_nutzt_pythonw_wenn_verfuegbar(tmp_path):
    python_executable = tmp_path / "python.exe"
    pythonw_executable = tmp_path / "pythonw.exe"
    pythonw_executable.touch()

    ergebnis = windows_aufgabe.hintergrund_interpreter_ermitteln(
        python_executable,
        betriebssystem="nt",
    )

    assert ergebnis == str(pythonw_executable)


def test_hintergrund_interpreter_nutzt_pythonw_fallback(tmp_path):
    python_executable = tmp_path / "python.exe"

    ergebnis = windows_aufgabe.hintergrund_interpreter_ermitteln(
        python_executable,
        betriebssystem="nt",
    )

    assert ergebnis == str(python_executable)
