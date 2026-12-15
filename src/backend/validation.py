"""Module validation: checks whether a measurement from a client is valid.

The backend only accepts measurements that give no error here. Which fields
exist and which rules apply is described in docs/API.md#a-measurement.
"""

from datetime import datetime

# Text fields that appear in every measurement and must not be empty.
TEXT_FIELDS = ["client_id", "hostname", "operating_system"]

# Fields with percentages: a number from 0 to 100.
PERCENT_FIELDS = ["disk_percent", "cpu_percent", "ram_percent"]

# We reject longer texts so that nobody fills the database with nonsense.
MAX_TEXT_LENGTH = 200


def is_number(value):
    """Returns True if the value is a number (int or float)."""
    # Careful: in Python, True is a number (True == 1). But a client that
    # sends "cpu_percent": true has a bug. So we check for it separately.
    if isinstance(value, bool):
        return False
    return isinstance(value, (int, float))


def check_text_field(data, field):
    """Checks a text field and returns an error message or None."""
    value = data.get(field)
    if not isinstance(value, str) or value.strip() == "":
        return f"{field} is missing or empty."
    if len(value) > MAX_TEXT_LENGTH:
        return f"{field} is longer than {MAX_TEXT_LENGTH} characters."
    return None


def check_timestamp(data):
    """Checks the timestamp and returns an error message or None."""
    if "timestamp" not in data:
        return "timestamp is missing."
    value = data["timestamp"]
    if not isinstance(value, str):
        return "timestamp must be a text, e.g. 2026-12-10T09:00:00."
    try:
        timestamp = datetime.fromisoformat(value)
    except ValueError:
        return f"timestamp '{value}' is not a valid date in ISO format."
    # The frontend currently works with times without a time zone. Mixed
    # values could not be compared. See docs/Client-Open-Questions.md, 6.
    if timestamp.tzinfo is not None:
        return "timestamp must not (yet) contain a time zone."
    return None


def check_percent_field(data, field):
    """Checks a percentage and returns an error message or None."""
    value = data.get(field)
    if not is_number(value) or not 0 <= value <= 100:
        return f"{field} must be a number from 0 to 100."
    return None


def check_process_count(data):
    """Checks the process count and returns an error message or None."""
    value = data.get("process_count")
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return "process_count must be an integer from 0 upwards."
    return None


def check_temperature(data):
    """Checks the temperature and returns an error message or None."""
    # The temperature is required, but may be null: on Windows it cannot be
    # read without admin rights (see docs/Client-Open-Questions.md, 3).
    if "temperature_celsius" not in data:
        return "temperature_celsius is missing (null is allowed)."
    value = data["temperature_celsius"]
    if value is not None and not is_number(value):
        return "temperature_celsius must be a number or null."
    return None


def validate_measurement(data):
    """Checks a measurement and returns the list of errors (empty = valid)."""
    if not isinstance(data, dict):
        return ["The measurement must be a JSON object."]

    # Every check returns a message or None. We collect all messages instead
    # of stopping at the first error. That way the client sees at a glance
    # everything it has to fix.
    results = []
    for field in TEXT_FIELDS:
        results.append(check_text_field(data, field))
    results.append(check_timestamp(data))
    for field in PERCENT_FIELDS:
        results.append(check_percent_field(data, field))
    results.append(check_process_count(data))
    results.append(check_temperature(data))

    return [message for message in results if message is not None]
