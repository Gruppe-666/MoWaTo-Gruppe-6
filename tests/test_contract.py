"""Contract tests: client, backend and frontend use the same field names.

The names are defined once in src/common/contract.py. These tests check
that every part really sticks to them. If someone renames a field on one
side only, a test here turns red, not only the running system.
"""

import json

from src.backend.domain.validation import validate_measurement
from src.client.transport.message import build_message
from src.common.contract import METRIC_FIELDS, REQUIRED_FIELDS
from src.frontend.data.datasource import DEFAULT_MOCK_FILE
from src.frontend.logic.display import METRICS


def test_client_message_contains_every_required_field(sample_measurements):
    message = build_message(sample_measurements, "pc-test")

    assert set(REQUIRED_FIELDS) <= set(message)


def test_backend_reports_every_required_field_as_missing():
    errors = validate_measurement({})

    assert len(errors) == len(REQUIRED_FIELDS)
    for field in REQUIRED_FIELDS:
        assert any(error.startswith(field) for error in errors), field


def test_frontend_shows_every_metric_in_the_agreed_order():
    assert list(METRICS) == METRIC_FIELDS


def test_mock_data_has_exactly_the_fields_of_the_backend():
    data = json.loads(DEFAULT_MOCK_FILE.read_text(encoding="utf-8"))

    for client in data["clients"]:
        for measurement in client["measurements"]:
            assert set(measurement) == {"timestamp"} | set(METRIC_FIELDS)
