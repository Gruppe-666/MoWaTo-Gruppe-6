"""Tests for app.py: choosing data source and clock."""

from datetime import datetime

from src.frontend.app import MOCK_NOW, build_data_source, clock_for, create_app
from src.frontend.config import Config
from src.frontend.data.datasource import (
    ApiDataSource,
    BackendError,
    CachingDataSource,
    MockDataSource,
)
from tests.frontend.helpers import fixed_clock

# --- Choosing data source and clock ---

def test_mock_config_gives_mock_data_source():
    source = build_data_source(Config(cache_seconds=0))

    assert isinstance(source, MockDataSource)


def test_api_config_gives_api_data_source():
    config = Config(
        data_source="api", backend_url="http://backend.test:5001",
        read_key="read-key-0123456789", cache_seconds=0)

    source = build_data_source(config)

    assert isinstance(source, ApiDataSource)
    assert source.base_url == "http://backend.test:5001"
    assert source.key == "read-key-0123456789"


def test_with_cache_the_data_source_is_wrapped():
    source = build_data_source(Config(cache_seconds=5))

    assert isinstance(source, CachingDataSource)
    assert isinstance(source.inner, MockDataSource)
    assert source.seconds == 5


def test_unreachable_backend_shows_hint_with_503():
    class GoneBackend:
        """Data source whose backend does not answer."""

        def get_clients(self):
            raise BackendError("Connection refused")

    test_client = create_app(GoneBackend(), fixed_clock).test_client()

    page = test_client.get("/")
    alarms = test_client.get("/alarms.json")

    assert page.status_code == 503
    assert "backend cannot be reached" in page.get_data(as_text=True)
    assert alarms.status_code == 503


def test_mock_data_source_gets_a_fixed_clock():
    clock = clock_for(Config(data_source="mock"))

    assert clock() == MOCK_NOW


def test_api_data_source_gets_the_real_clock():
    clock = clock_for(Config(data_source="api"))

    # == instead of is: datetime.now is a new object at every access, but
    # it means the same method.
    assert clock == datetime.now
