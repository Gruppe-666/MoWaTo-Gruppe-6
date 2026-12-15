"""Modul anmeldung: prüft den Schlüssel, den eine Anfrage mitschickt.

Clients und Frontend schicken ihren Schlüssel im HTTP-Header
"Authorization: Bearer <schlüssel>". Das ist der übliche Weg für
Schlüssel bei Web-APIs. Siehe docs/entscheidungen/0007-anmeldung-clients.md.
"""

import hmac

PRAEFIX = "Bearer "


def schluessel_aus_header(header):
    """Holt den Schlüssel aus "Bearer <schlüssel>", sonst gibt es None."""
    if header is None or not header.startswith(PRAEFIX):
        return None
    schluessel = header[len(PRAEFIX):].strip()
    if schluessel == "":
        return None
    return schluessel


def ist_schluessel_gueltig(header, erwarteter_schluessel):
    """Gibt True zurück, wenn der Header den erwarteten Schlüssel enthält."""
    gesendet = schluessel_aus_header(header)
    if gesendet is None:
        return False
    # Warum nicht einfach gesendet == erwarteter_schluessel?
    # "==" hört beim ersten falschen Zeichen auf. Ein Angreifer könnte an der
    # Antwortzeit messen, wie viele Zeichen schon stimmen, und den Schlüssel
    # so Zeichen für Zeichen erraten. compare_digest braucht immer gleich lang.
    return hmac.compare_digest(gesendet.encode("utf-8"),
                               erwarteter_schluessel.encode("utf-8"))
