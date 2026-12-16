"""Module contract: the field names of a measurement (the API "contract").

The client sends these fields, the backend checks and stores them, the
frontend shows them. Rules per field: docs/API.md#a-measurement.
tests/test_contract.py checks that all three parts use the same names.
"""

# Text fields that appear in every measurement and must not be empty.
TEXT_FIELDS = ["client_id", "hostname", "operating_system"]

# Fields with percentages: a number from 0 to 100.
PERCENT_FIELDS = ["disk_percent", "cpu_percent", "ram_percent"]

# The measured values, in the order in which the frontend shows them.
METRIC_FIELDS = ["cpu_percent", "ram_percent", "disk_percent",
                 "process_count", "temperature_celsius"]

# Every field that a measurement must contain ("details" is optional).
REQUIRED_FIELDS = TEXT_FIELDS + ["timestamp"] + METRIC_FIELDS
