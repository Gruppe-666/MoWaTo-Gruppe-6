"""Module delivery: sends measurements to the backend via HTTP.

We use urllib from the standard library. That way the agent needs no
additional library such as requests.

What happens when sending fails?

- Backend not reachable or timeout: the measurement goes into the buffer and
  is sent on the next run.
- Backend answers 5xx (error in the server): also buffer.
- Backend answers 401 or 403 (key missing or wrong): also buffer. This is an
  error in the setup, not in the measurement. As soon as client_key in
  config.json is correct, the measurement is sent afterwards.
- Backend answers 4xx (invalid measurement): the measurement is discarded and
  logged. Sending it again would not change anything.
"""

import json
import logging
import urllib.error
import urllib.request

from src.client.transport import storage

SENT = "sent"
BUFFERED = "buffered"
REJECTED = "rejected"

TIMEOUT_SECONDS = 10

logger = logging.getLogger(__name__)


class MeasurementRejected(Exception):
    """The backend rejected the measurement as invalid (HTTP 4xx)."""


def send_measurement(message, backend_url, key, timeout=TIMEOUT_SECONDS):
    """Sends a measurement via POST to /measurements.

    Raises MeasurementRejected if the backend considers the measurement
    invalid, and OSError if it should be tried again later.
    """
    if not key:
        raise OSError("client_key is missing in config.json.")

    address = backend_url.rstrip("/") + "/measurements"
    request = urllib.request.Request(
        address,
        data=json.dumps(message).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            # Authentication with the backend, see docs/API.md.
            "Authorization": f"Bearer {key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status
    except urllib.error.HTTPError as error:
        # HTTPError means: the backend answered, but with an error code.
        # The answer contains the list of errors (docs/API.md).
        text = error.read().decode("utf-8", errors="replace")
        if error.code in (401, 403):
            raise OSError(
                f"Authentication rejected (HTTP {error.code}), "
                f"check client_key in config.json: {text}") from error
        if 400 <= error.code < 500:
            raise MeasurementRejected(f"HTTP {error.code}: {text}") from error
        raise OSError(f"Server error HTTP {error.code}: {text}") from error


def send_buffered_measurements(backend_url, key, buffer_dir, sender):
    """Sends all buffered measurements, oldest first.

    Returns False as soon as a send has to be repeated later.
    Then there is no point in trying the remaining measurements now.
    """
    for file in storage.buffered_files(buffer_dir):
        try:
            message = json.loads(file.read_text(encoding="utf-8"))
            sender(message, backend_url, key)
        except (json.JSONDecodeError, MeasurementRejected) as error:
            logger.error("Buffered measurement %s discarded: %s", file.name, error)
        except OSError as error:
            logger.warning("Sending failed, buffer is kept: %s", error)
            return False
        else:
            logger.info("Buffered measurement %s sent.", file.name)
        file.unlink(missing_ok=True)
    return True


def deliver_measurement(message, backend_url, key, buffer_dir,
                        sender=send_measurement):
    """Sends the buffer first, then the new measurement, and returns the result.

    The result is SENT, BUFFERED or REJECTED. The buffer goes first so that
    the backend receives the measurements in the order in which they were taken.
    """
    if send_buffered_measurements(backend_url, key, buffer_dir, sender):
        try:
            sender(message, backend_url, key)
        except MeasurementRejected as error:
            logger.error("The backend rejected the measurement: %s", error)
            return REJECTED
        except OSError as error:
            logger.warning("Sending failed: %s", error)
        else:
            logger.info("Measurement sent to %s.", backend_url)
            return SENT

    file = storage.buffer_measurement(message, buffer_dir)
    logger.info("Measurement buffered: %s", file.name)
    return BUFFERED
