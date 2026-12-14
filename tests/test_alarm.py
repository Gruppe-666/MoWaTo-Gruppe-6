import pytest

from src.client.alarm import HARD, OK, SOFT, alarm_pruefen, pruefe_wert


def test_wert_unter_softlimit_ist_ok():
    assert pruefe_wert(50, 80, 95) == OK


def test_wert_zwischen_soft_und_hardlimit_ist_soft():
    assert pruefe_wert(85, 80, 95) == SOFT


def test_wert_ueber_hardlimit_ist_hard():
    assert pruefe_wert(99, 80, 95) == HARD


def test_wert_genau_auf_softlimit_ist_noch_ok():
    assert pruefe_wert(80, 80, 95) == OK


def test_softlimit_groesser_hardlimit_ist_fehler():
    with pytest.raises(ValueError):
        pruefe_wert(10, 95, 80)


def test_softlimit_schreibt_log_aber_keine_mail(tmp_path):
    logdatei = tmp_path / "alarm.log"
    gesendet = []

    alarm_pruefen(85, 80, 95, "Plattenplatz", str(logdatei),
                  {"empfaenger": "x"}, lambda m, e: gesendet.append(m))

    assert "Plattenplatz" in logdatei.read_text(encoding="utf-8")
    assert gesendet == []


def test_hardlimit_schreibt_log_und_sendet_mail(tmp_path):
    logdatei = tmp_path / "alarm.log"
    gesendet = []

    alarm_pruefen(99, 80, 95, "Plattenplatz", str(logdatei),
                  {"empfaenger": "x"}, lambda m, e: gesendet.append(m))

    assert len(gesendet) == 1
    assert "99" in logdatei.read_text(encoding="utf-8")


def test_fehlgeschlagene_mail_bricht_das_programm_nicht_ab(tmp_path):
    logdatei = tmp_path / "alarm.log"

    def kaputter_mailversand(meldung, einstellungen):
        raise ConnectionRefusedError("Server nicht erreichbar")

    stufe = alarm_pruefen(99, 80, 95, "Plattenplatz", str(logdatei),
                          {"empfaenger": "x"}, kaputter_mailversand)

    assert stufe == HARD
    inhalt = logdatei.read_text(encoding="utf-8")
    assert "E-Mail konnte nicht gesendet werden" in inhalt