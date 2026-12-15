"""Modul versand: schickt Messungen per HTTP an das Backend.

Wir nutzen urllib aus der Standardbibliothek. So braucht der Agent keine
zusätzliche Bibliothek wie requests.

Was passiert, wenn das Senden scheitert?

- Backend nicht erreichbar oder Zeitüberschreitung: Die Messung kommt in den
  Puffer und wird beim nächsten Lauf nachgesendet.
- Backend meldet 5xx (Fehler im Server): ebenfalls Puffer.
- Backend meldet 401 oder 403 (Schlüssel fehlt oder falsch): ebenfalls
  Puffer. Das ist ein Fehler in der Einrichtung, nicht in der Messung.
  Sobald client_schluessel in config.json stimmt, wird nachgesendet.
- Backend meldet 4xx (Messung ungültig): Die Messung wird verworfen und
  geloggt. Erneut senden würde nichts ändern.
"""

import json
import logging
import urllib.error
import urllib.request

from src.client import speicher

GESENDET = "gesendet"
GEPUFFERT = "gepuffert"
ABGELEHNT = "abgelehnt"

ZEITLIMIT_SEKUNDEN = 10

logger = logging.getLogger(__name__)


class MessungAbgelehnt(Exception):
    """Das Backend hat die Messung als ungültig abgelehnt (HTTP 4xx)."""


def messung_senden(nachricht, backend_url, schluessel, zeitlimit=ZEITLIMIT_SEKUNDEN):
    """Schickt eine Messung per POST an /messwerte.

    Wirft MessungAbgelehnt, wenn das Backend die Messung für ungültig hält,
    und OSError, wenn sie später noch einmal versucht werden soll.
    """
    if not schluessel:
        raise OSError("client_schluessel fehlt in config.json.")

    adresse = backend_url.rstrip("/") + "/messwerte"
    anfrage = urllib.request.Request(
        adresse,
        data=json.dumps(nachricht).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            # Anmeldung beim Backend, siehe docs/API.md.
            "Authorization": f"Bearer {schluessel}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(anfrage, timeout=zeitlimit) as antwort:
            return antwort.status
    except urllib.error.HTTPError as fehler:
        # HTTPError heißt: Das Backend hat geantwortet, aber mit einem
        # Fehlercode. Die Antwort enthält die Fehlerliste (docs/API.md).
        text = fehler.read().decode("utf-8", errors="replace")
        if fehler.code in (401, 403):
            raise OSError(
                f"Anmeldung abgelehnt (HTTP {fehler.code}), "
                f"client_schluessel in config.json prüfen: {text}") from fehler
        if 400 <= fehler.code < 500:
            raise MessungAbgelehnt(f"HTTP {fehler.code}: {text}") from fehler
        raise OSError(f"Serverfehler HTTP {fehler.code}: {text}") from fehler


def gepufferte_messungen_senden(backend_url, schluessel, pufferordner, sender):
    """Schickt alle gepufferten Messungen, älteste zuerst.

    Gibt False zurück, sobald ein Senden später wiederholt werden muss.
    Dann ist es sinnlos, die übrigen Messungen jetzt noch zu versuchen.
    """
    for datei in speicher.gepufferte_dateien(pufferordner):
        try:
            nachricht = json.loads(datei.read_text(encoding="utf-8"))
            sender(nachricht, backend_url, schluessel)
        except (json.JSONDecodeError, MessungAbgelehnt) as fehler:
            logger.error("Gepufferte Messung %s verworfen: %s", datei.name, fehler)
        except OSError as fehler:
            logger.warning("Senden fehlgeschlagen, Puffer bleibt: %s", fehler)
            return False
        else:
            logger.info("Gepufferte Messung %s nachgesendet.", datei.name)
        datei.unlink(missing_ok=True)
    return True


def messung_zustellen(nachricht, backend_url, schluessel, pufferordner,
                      sender=messung_senden):
    """Sendet erst den Puffer, dann die neue Messung, und gibt das Ergebnis zurück.

    Ergebnis ist GESENDET, GEPUFFERT oder ABGELEHNT. Der Puffer kommt zuerst
    dran, damit das Backend die Messungen in zeitlicher Reihenfolge bekommt.
    """
    if gepufferte_messungen_senden(backend_url, schluessel, pufferordner, sender):
        try:
            sender(nachricht, backend_url, schluessel)
        except MessungAbgelehnt as fehler:
            logger.error("Backend hat die Messung abgelehnt: %s", fehler)
            return ABGELEHNT
        except OSError as fehler:
            logger.warning("Senden fehlgeschlagen: %s", fehler)
        else:
            logger.info("Messung an %s gesendet.", backend_url)
            return GESENDET

    datei = speicher.messung_puffern(nachricht, pufferordner)
    logger.info("Messung gepuffert: %s", datei.name)
    return GEPUFFERT
