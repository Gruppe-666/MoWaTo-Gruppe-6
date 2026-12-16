from src.backend.domain.validation import (
    MAX_TEXT_LENGTH,
    is_number,
    validate_measurement,
)

# --- is_number ------------------------------------------------------------

def test_integer_and_float_are_numbers():
    assert is_number(3)
    assert is_number(3.5)


def test_boolean_is_no_number():
    assert not is_number(True)


def test_text_and_none_are_no_numbers():
    assert not is_number("3")
    assert not is_number(None)


# --- validate_measurement: normal cases and edge cases --------------------

def test_valid_measurement_has_no_errors(measurement):
    assert validate_measurement(measurement) == []


def test_temperature_as_number_is_valid(measurement):
    assert validate_measurement(measurement | {"temperature_celsius": 48.5}) == []


def test_percentages_exactly_at_0_and_100_are_valid(measurement):
    limits = {"disk_percent": 0, "cpu_percent": 100, "ram_percent": 100.0}
    assert validate_measurement(measurement | limits) == []


def test_process_count_0_is_valid(measurement):
    assert validate_measurement(measurement | {"process_count": 0}) == []


def test_text_with_exactly_max_length_is_valid(measurement):
    long_name = "x" * MAX_TEXT_LENGTH
    assert validate_measurement(measurement | {"hostname": long_name}) == []


def test_additional_fields_are_ignored(measurement):
    assert validate_measurement(measurement | {"new_field": "whatever"}) == []


# --- validate_measurement: error cases ------------------------------------

def test_list_instead_of_object_is_error(measurement):
    assert validate_measurement([measurement]) == [
        "The measurement must be a JSON object."]


def test_missing_client_id_is_error(measurement):
    del measurement["client_id"]
    assert validate_measurement(measurement) == ["client_id is missing or empty."]


def test_empty_hostname_is_error(measurement):
    assert validate_measurement(measurement | {"hostname": "   "}) == [
        "hostname is missing or empty."]


def test_too_long_text_is_error(measurement):
    too_long = "x" * (MAX_TEXT_LENGTH + 1)
    assert validate_measurement(measurement | {"operating_system": too_long}) == [
        f"operating_system is longer than {MAX_TEXT_LENGTH} characters."]


def test_cpu_above_100_is_error(measurement):
    assert validate_measurement(measurement | {"cpu_percent": 100.1}) == [
        "cpu_percent must be a number from 0 to 100."]


def test_negative_ram_is_error(measurement):
    assert validate_measurement(measurement | {"ram_percent": -1}) == [
        "ram_percent must be a number from 0 to 100."]


def test_percentage_as_text_is_error(measurement):
    assert validate_measurement(measurement | {"disk_percent": "72"}) == [
        "disk_percent must be a number from 0 to 100."]


def test_percentage_as_boolean_is_error(measurement):
    assert validate_measurement(measurement | {"cpu_percent": True}) == [
        "cpu_percent must be a number from 0 to 100."]


def test_process_count_with_decimals_is_error(measurement):
    assert validate_measurement(measurement | {"process_count": 180.5}) == [
        "process_count must be an integer from 0 upwards."]


def test_negative_process_count_is_error(measurement):
    assert validate_measurement(measurement | {"process_count": -1}) == [
        "process_count must be an integer from 0 upwards."]


def test_missing_temperature_is_error(measurement):
    del measurement["temperature_celsius"]
    assert validate_measurement(measurement) == [
        "temperature_celsius is missing (null is allowed)."]


def test_temperature_as_text_is_error(measurement):
    assert validate_measurement(measurement | {"temperature_celsius": "hot"}) == [
        "temperature_celsius must be a number or null."]


def test_missing_timestamp_is_error(measurement):
    del measurement["timestamp"]
    assert validate_measurement(measurement) == ["timestamp is missing."]


def test_timestamp_as_number_is_error(measurement):
    errors = validate_measurement(measurement | {"timestamp": 1765357200})
    assert errors == ["timestamp must be a text, e.g. 2026-12-10T09:00:00."]


def test_no_date_is_error(measurement):
    errors = validate_measurement(measurement | {"timestamp": "yesterday"})
    assert len(errors) == 1
    assert "not a valid date" in errors[0]


def test_timestamp_with_time_zone_is_error(measurement):
    errors = validate_measurement(
        measurement | {"timestamp": "2026-12-10T09:00:00+01:00"})
    assert errors == ["timestamp must not (yet) contain a time zone."]


def test_all_errors_are_collected():
    errors = validate_measurement({})
    # 3 text fields + timestamp + 3 percent fields + process count + temperature
    assert len(errors) == 9
