"""Module auth: checks the key that a request sends along.

Clients and frontend send their key in the HTTP header
"Authorization: Bearer <key>". That is the usual way for keys in web APIs.
See docs/decisions/0007-client-authentication.md.
"""

import hmac

PREFIX = "Bearer "


def key_from_header(header):
    """Takes the key out of "Bearer <key>", otherwise returns None."""
    if header is None or not header.startswith(PREFIX):
        return None
    key = header[len(PREFIX):].strip()
    if key == "":
        return None
    return key


def is_key_valid(header, expected_key):
    """Returns True if the header contains the expected key."""
    sent = key_from_header(header)
    if sent is None:
        return False
    # Why not simply sent == expected_key?
    # "==" stops at the first wrong character. An attacker could measure the
    # response time to see how many characters are already right and guess
    # the key character by character. compare_digest always takes as long.
    return hmac.compare_digest(sent.encode("utf-8"),
                               expected_key.encode("utf-8"))
