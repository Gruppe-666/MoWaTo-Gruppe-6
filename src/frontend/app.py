"""Module app: the web application of the frontend (Flask).

The frontend has three layers (docs/Architecture.md#frontend):

    data/    where clients and measurements come from (mock data or backend)
    logic/   levels, problems, texts and chart data (no Flask)
    web/     routes, error pages, security headers (Flask)

This file chooses data source and clock, puts the parts together and
starts the server. See docs/Frontend-Plan.md.

Start (from the main folder of the repository):

    python -m src.frontend.app

Then open http://127.0.0.1:5000 in the browser. Without further settings the
frontend shows mock data. Real data: MOWATO_DATA_SOURCE=api, see
docs/Frontend-Plan.md#configuration.
"""

import logging
import os
from datetime import datetime

import waitress
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from src.frontend.config import MOCK, load_config
from src.frontend.data.datasource import (
    ApiDataSource,
    CachingDataSource,
    MockDataSource,
)
from src.frontend.web.errors import register_error_pages
from src.frontend.web.routes import create_pages_blueprint
from src.frontend.web.security import set_security_headers

logger = logging.getLogger("mowato.frontend")

# The mock data has fixed timestamps (2026-12-10, newest at 09:00). If the
# page calculated with the real time, all clients would be "offline". So in
# mock mode it calculates with this fixed time.
MOCK_NOW = datetime(2026, 12, 10, 9, 5, 0)

def mock_clock():
    """Always returns the same time, matching the mock data."""
    return MOCK_NOW


def build_data_source(config):
    """Builds the data source that matches the configuration."""
    if config.data_source == MOCK:
        source = MockDataSource()
    else:
        source = ApiDataSource(config.backend_url, config.read_key)
    if config.cache_seconds > 0:
        # Around the actual data source: see CachingDataSource in
        # datasource.py.
        source = CachingDataSource(source, config.cache_seconds)
    return source


def clock_for(config):
    """Returns the right clock: a fixed time for mock data, otherwise the real one."""
    if config.data_source == MOCK:
        return mock_clock
    # Careful: datetime.now without brackets. We return the function itself,
    # not the current time. It is only called later.
    return datetime.now


def create_app(data_source, clock=datetime.now, with_test_alarm=None):
    """Builds the Flask application with data source and clock and returns it."""
    # Data source and clock come from outside, like mail_sender in alarm.py.
    # Tests pass in their own mock data and a fixed clock.
    if with_test_alarm is None:
        # Test alarm only with mock data: it is made up anyway. With real
        # data nobody should be able to trigger fake alarms that could be
        # taken for real ones.
        with_test_alarm = isinstance(data_source, MockDataSource)
    app = Flask(__name__)
    app.after_request(set_security_headers)
    register_error_pages(app)
    app.register_blueprint(
        create_pages_blueprint(data_source, clock, with_test_alarm))
    return app


def main():
    """Reads the configuration and starts the frontend with waitress."""
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    try:
        config = load_config(os.environ)
    except ValueError as error:
        # As in the backend: a short message, exit code 1. K3s shows it in
        # the log and restarts the pod.
        raise SystemExit(f"Frontend does not start: {error}") from error

    app = create_app(build_data_source(config), clock_for(config),
                     with_test_alarm=config.data_source == MOCK)
    if config.behind_proxy:
        # In the cluster, Traefik is in front of the frontend. For Flask it
        # then looks as if every request came from Traefik. ProxyFix reads
        # the X-Forwarded-... headers that Traefik sets and restores the real
        # address of the browser. Only switch it on if there really is a
        # proxy in front: otherwise anyone could fake these headers.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    logger.info("Frontend starting on %s:%s with data source '%s'",
                config.host, config.port, config.data_source)
    # waitress instead of app.run(): app.run() starts the Flask development
    # server, which according to the Flask docs is not meant for production.
    # As in the backend.
    waitress.serve(app, host=config.host, port=config.port)


if __name__ == "__main__":
    main()
