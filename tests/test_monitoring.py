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


# --- Parameterpruefung fuer den Dauerbetrieb ---

@pytest.mark.parametrize("argumente", [
    ["--intervall", "0"],
    ["--durchlaeufe", "0"],
    ["--durchlaeufe", "2"],  # mehrere Durchlaeufe ohne Intervall
])
def test_ungueltige_intervall_parameter_beenden_programm(argumente):
    with pytest.raises(SystemExit) as fehler:
        monitoring.lese_parameter(argumente)

    assert fehler.value.code == 2


def test_ein_durchlauf_ohne_intervall_ist_erlaubt():
    parameter = monitoring.lese_parameter(["--durchlaeufe", "1"])

    assert parameter.durchlaeufe == 1
    assert parameter.intervall is None


# --- Messschleife in main() ---

def ersetze_pruefungen_und_warten(monkeypatch, fehler_in_durchlauf=None):
    """Ersetzt Messung und time.sleep und merkt sich die Aufrufe."""
    aufrufe = {"durchlaeufe": 0, "wartezeiten": []}

    def falsche_pruefungen(parameter, nutzer_logger=None):
        aufrufe["durchlaeufe"] += 1
        if aufrufe["durchlaeufe"] == fehler_in_durchlauf:
            raise PermissionError("Log nicht beschreibbar")

    monkeypatch.setattr(monitoring, "pruefungen_ausfuehren", falsche_pruefungen)
    monkeypatch.setattr(monitoring.time, "sleep",
                        lambda sekunden: aufrufe["wartezeiten"].append(sekunden))
    return aufrufe


def test_ohne_intervall_gibt_es_genau_einen_durchlauf(monkeypatch):
    aufrufe = ersetze_pruefungen_und_warten(monkeypatch)

    monitoring.main(["--check", "processes"])

    assert aufrufe["durchlaeufe"] == 1
    assert aufrufe["wartezeiten"] == []


def test_schleife_endet_nach_der_gewuenschten_zahl_an_durchlaeufen(monkeypatch):
    aufrufe = ersetze_pruefungen_und_warten(monkeypatch)

    monitoring.main(["--check", "processes",
                     "--intervall", "60", "--durchlaeufe", "3"])

    assert aufrufe["durchlaeufe"] == 3
    # Nach dem letzten Durchlauf wird nicht mehr gewartet.
    assert aufrufe["wartezeiten"] == [60, 60]


def test_fehler_im_dauerbetrieb_beendet_die_schleife_nicht(monkeypatch, capsys):
    aufrufe = ersetze_pruefungen_und_warten(monkeypatch, fehler_in_durchlauf=1)

    monitoring.main(["--check", "processes",
                     "--intervall", "1", "--durchlaeufe", "2"])

    assert aufrufe["durchlaeufe"] == 2
    ausgabe = capsys.readouterr()
    assert "Fehler in Messdurchlauf 1" in ausgabe.err
    assert "Messdurchlauf 2 abgeschlossen." in ausgabe.out


def test_fehler_im_einzellauf_wird_weitergegeben(monkeypatch):
    ersetze_pruefungen_und_warten(monkeypatch, fehler_in_durchlauf=1)

    with pytest.raises(PermissionError):
        monitoring.main(["--check", "processes"])


# --- Nutzer- und Systemdaten ---

def test_nutzer_log_liegt_standardmaessig_im_logordner(monkeypatch, tmp_path):
    logdateien = []
    monkeypatch.setattr(monitoring, "logordner_standard", lambda: tmp_path)
    monkeypatch.setattr(monitoring, "konfiguriere_logger",
                        lambda logdatei: logdateien.append(logdatei) or "logger")
    monkeypatch.setattr(monitoring, "eingeloggte_nutzer_ermitteln",
                        lambda logger: None)

    monitoring.main(["--check", "users"])

    assert logdateien == [tmp_path / "benutzer.log"]


def test_check_users_ruft_nutzerermittlung_mit_logger_auf(monkeypatch, tmp_path):
    erhaltene_logger = []
    monkeypatch.setattr(monitoring, "konfiguriere_logger",
                        lambda logdatei: "mein-logger")
    monkeypatch.setattr(monitoring, "eingeloggte_nutzer_ermitteln",
                        lambda logger: erhaltene_logger.append(logger))

    monitoring.main(["--check", "users", "--nutzer-logordner", str(tmp_path)])

    assert erhaltene_logger == ["mein-logger"]


def ersetze_systemdaten(monkeypatch, akku):
    """Liefert feste System- und Akkudaten statt echter Messwerte."""
    monkeypatch.setattr(monitoring.sammler, "systemdaten_ermitteln", lambda: {
        "betriebssystem": "Linux",
        "betriebssystemversion": "6.0",
        "prozessor": "",
        "cpu_auslastung_prozent": 12.5,
        "cpu_kerne_physisch": 4,
        "cpu_kerne_logisch": 8,
        "ram": {"gesamt_gib": 16.0, "verfuegbar_gib": 6.0,
                "auslastung_prozent": 62.5},
    })
    monkeypatch.setattr(monitoring.sammler, "akku_ermitteln", lambda: akku)


def test_systemdaten_werden_ins_messdaten_log_geschrieben(monkeypatch, tmp_path):
    ersetze_systemdaten(monkeypatch, akku={
        "ladestand_prozent": 99, "netzteil_angeschlossen": True})
    logdatei = tmp_path / "messdaten.log"

    monitoring.systemdaten_speichern(logdatei)

    inhalt = logdatei.read_text(encoding="utf-8")
    assert "Betriebssystem: Linux 6.0" in inhalt
    assert "Prozessor: unbekannt" in inhalt
    assert "RAM Gesamt: 16.00 GiB" in inhalt
    assert "Akkustand: 99%" in inhalt
    assert "Netzteil angeschlossen: True" in inhalt


def test_ohne_akku_gibt_es_keine_akkuzeilen(monkeypatch, tmp_path):
    ersetze_systemdaten(monkeypatch, akku=None)
    logdatei = tmp_path / "messdaten.log"

    monitoring.systemdaten_speichern(logdatei)

    assert "Akkustand" not in logdatei.read_text(encoding="utf-8")
