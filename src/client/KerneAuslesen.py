"""Gibt physische und logische CPU-Kerne aus und protokolliert sie."""

import logging
from pathlib import Path

if __package__:
    from .pfade import logordner_standard
    from .sammler import cpu_kerne_ermitteln
else:
    from pfade import logordner_standard
    from sammler import cpu_kerne_ermitteln


def prozessoranzahl_ermitteln(logdatei=None):
    """Ermittelt CPU-Kerne und schreibt sie bei Aufruf in eine Logdatei."""
    kerne = cpu_kerne_ermitteln()
    if logdatei is None:
        logdatei = logordner_standard() / "kerne.log"
    logdatei = Path(logdatei)
    logdatei.parent.mkdir(parents=True, exist_ok=True)

    zeilen = [
        "----- Prozessorinformationen -----",
        f"Physische CPU-Kerne: {kerne['physisch']}",
        f"Logische Prozessoren: {kerne['logisch']}",
        "----------------------------------",
    ]
    for zeile in zeilen:
        print(zeile)

    logger = logging.getLogger("MoWaTo.Kerne")
    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(logdatei, mode="a", encoding="utf-8")
    try:
        logger.addHandler(handler)
        for zeile in zeilen:
            logger.info(zeile)
    finally:
        logger.removeHandler(handler)
        handler.close()
    return kerne


if __name__ == "__main__":
    prozessoranzahl_ermitteln()
