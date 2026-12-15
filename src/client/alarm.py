"""Modul alarm: zweistufiges Alarmsystem (Soft- und Hardlimit)."""

import smtplib
import socket
from datetime import datetime
from email.message import EmailMessage

OK = "ok"
SOFT = "soft"
HARD = "hard"


def pruefe_wert(wert, softlimit, hardlimit):
    """Vergleicht einen Wert mit den Grenzwerten und gibt die Stufe zurück."""
    if softlimit >= hardlimit:
        raise ValueError("Das Softlimit muss kleiner als das Hardlimit sein.")
    if wert > hardlimit:
        return HARD
    if wert > softlimit:
        return SOFT
    return OK


def erstelle_meldung(infotext, wert):
    """Baut die Meldung: Datum/Uhrzeit | Rechnername | Infotext | Wert."""
    zeitpunkt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rechnername = socket.gethostname()
    return f"{zeitpunkt} | {rechnername} | {infotext} | {wert}"


def schreibe_log(meldung, logdatei="alarm.log"):
    """Hängt die Meldung an das Ende der Logdatei an."""
    with open(logdatei, "a", encoding="utf-8") as datei:
        datei.write(meldung + "\n")


def sende_email(meldung, einstellungen):
    """Sendet die Meldung per SMTP an den Empfänger."""
    nachricht = EmailMessage()
    nachricht["Subject"] = "Monitoring-Alarm: Hardlimit überschritten"
    nachricht["From"] = einstellungen["absender"]
    nachricht["To"] = einstellungen["empfaenger"]
    nachricht.set_content(meldung)

    with smtplib.SMTP(einstellungen["server"], einstellungen["port"]) as server:
        if einstellungen.get("tls", True):
            server.starttls()
        if einstellungen.get("benutzer"):
            server.login(einstellungen["benutzer"], einstellungen["passwort"])
        server.send_message(nachricht)


def alarm_pruefen(wert, softlimit, hardlimit, meldungstext,
                  logdatei="alarm.log", mail_einstellungen=None,
                  mail_sender=sende_email):
    """Prüft den Wert und löst je nach Stufe Warnung, Log und E-Mail aus."""
    stufe = pruefe_wert(wert, softlimit, hardlimit)
    if stufe == OK:
        return stufe

    praefix = "WARNUNG (Softlimit)" if stufe == SOFT else "ALARM (Hardlimit)"
    meldung = erstelle_meldung(f"{praefix}: {meldungstext}", wert)
    print(meldung)
    schreibe_log(meldung, logdatei)

    if stufe == HARD and mail_einstellungen is not None:
        try:
            mail_sender(meldung, mail_einstellungen)
        except OSError as fehler:
            fehlermeldung = erstelle_meldung(
                f"E-Mail konnte nicht gesendet werden: {fehler}", wert)
            print(fehlermeldung)
            schreibe_log(fehlermeldung, logdatei)
    return stufe