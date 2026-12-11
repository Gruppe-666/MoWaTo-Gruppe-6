from src.client import KerneAuslesen


def test_prozessorinformationen_werden_erst_bei_aufruf_geschrieben(
    monkeypatch,
    tmp_path,
    capsys,
):
    logdatei = tmp_path / "logs" / "kerne.log"
    monkeypatch.setattr(
        KerneAuslesen,
        "cpu_kerne_ermitteln",
        lambda: {"physisch": 4, "logisch": 8},
    )

    ergebnis = KerneAuslesen.prozessoranzahl_ermitteln(logdatei)

    assert ergebnis == {"physisch": 4, "logisch": 8}
    assert "Physische CPU-Kerne: 4" in capsys.readouterr().out
    assert "Logische Prozessoren: 8" in logdatei.read_text(encoding="utf-8")
