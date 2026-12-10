"""Kompatibilitaetsimport fuer den bisherigen Aufruf `python monitoring.py`."""

from src.client.monitoring import *  # noqa: F403


def main(argumente=None):
    """Fuehrt die per Parameter gewaehlten Ueberpruefungen aus."""
    parameter = lese_parameter(argumente)
    optionen = {
        "logdatei": parameter.logdatei,
        "mail_einstellungen": baue_mail_einstellungen(parameter),
    }
    if parameter.check in ("disk", "all"):
        plattenplatz_pruefen(
            parameter.disk_soft,
            parameter.disk_hard,
            parameter.pfad,
            **optionen,
        )
    if parameter.check in ("processes", "all"):
        prozesse_pruefen(
            parameter.processes_soft,
            parameter.processes_hard,
            **optionen,
        )


if __name__ == "__main__":
    main()
