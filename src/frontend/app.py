"""Module app: the web application of the frontend (Flask).

This module connects data source, preparation (display.py) and HTML
templates. It never fetches the data itself, but always asks the data
source. Calculating and formatting happens in display.py, the templates only
show the finished texts. See docs/Frontend-Plan.md.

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
from flask import Flask, abort, jsonify, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

from src.frontend.config import MOCK, load_config
from src.frontend.datasource import (
    ApiDataSource,
    AuthError,
    BackendError,
    CachingDataSource,
    MockDataSource,
)
from src.frontend.display import (
    APPEARANCE,
    METRICS,
    POLL_SECONDS,
    alarm_messages,
    build_detail,
    build_overview,
    build_test_alarm,
    build_tiles,
    current_problems,
    find_client,
    summary,
)
from src.frontend.status import OFFLINE_AFTER

# A logger of its own for the frontend. In the cluster the messages end up
# in the log of the pod (kubectl logs).
logger = logging.getLogger("mowato.frontend")

# The mock data has fixed timestamps (2026-12-10, newest at 09:00). If the
# page calculated with the real time, all clients would be "offline". So in
# mock mode it calculates with this fixed time.
MOCK_NOW = datetime(2026, 12, 10, 9, 5, 0)

# Security headers that are sent with every response. They tell the browser
# what it must not do on our page.
SECURITY_HEADERS = {
    # Content-Security-Policy (CSP): scripts only from our own address.
    # Even if someone manages to smuggle <script> into a hostname and Jinja2
    # misses it, the browser does not run it.
    # 'unsafe-inline' in style-src allows style="width: 72%" on the bars.
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"),
    # Do not guess the content type, believe the server.
    "X-Content-Type-Options": "nosniff",
    # Do not tell other sites where you came from when clicking a link.
    "Referrer-Policy": "same-origin",
}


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


def set_security_headers(response):
    """Adds the security headers to a response and returns it."""
    for name, value in SECURITY_HEADERS.items():
        # setdefault: if a response already has the header, its value stays.
        response.headers.setdefault(name, value)
    return response


def register_error_pages(app):
    """Makes sure that errors are shown as an understandable page."""

    def error_page(title, text, status_code):
        """Shows the error page, for /alarms.json JSON instead."""
        # alarm.js expects JSON. It could not read an HTML page.
        if request.path == "/alarms.json":
            return jsonify({"errors": [text]}), status_code
        return render_template("error.html", title=title, text=text,
                               status_code=status_code), status_code

    # Flask chooses the order itself: it takes the handler of the most
    # specific class. AuthError is more specific than BackendError.
    @app.errorhandler(AuthError)
    def auth_error(error):
        """The backend rejects the key: an error in the setup."""
        logger.error("Backend rejected authentication: %s", error)
        # 502 "Bad Gateway": the frontend works correctly, but the service
        # behind it turned us away. We never show the key.
        return error_page(
            "Authentication with the backend failed",
            "The backend rejects the read key of the frontend. "
            "Please check the setup (MOWATO_READ_KEY).", 502)

    @app.errorhandler(BackendError)
    def backend_error(error):
        """Shows a hint if the backend does not answer."""
        logger.error("Backend error: %s", error)
        # 503 means "service currently unavailable". alarm.js checks
        # response.ok and tries again next time.
        return error_page(
            "Backend unreachable",
            "The backend cannot be reached right now. "
            "Please reload later.", 503)

    @app.errorhandler(404)
    def not_found(error):
        """Shows a page of its own for unknown addresses and clients."""
        return error_page("Not found",
                          "This page or this client does not exist.", 404)


def create_app(data_source, clock=datetime.now, with_test_alarm=None):
    """Builds the Flask application with data source and clock and returns it."""
    # Data source and clock come from outside, like mail_sender in alarm.py.
    # Tests pass in their own mock data and a fixed clock.
    if with_test_alarm is None:
        # Test alarm only with mock data: it is made up anyway. With real
        # data nobody should be able to trigger fake alarms that could be
        # taken for real ones.
        with_test_alarm = isinstance(data_source, MockDataSource)
    # This is where the app remembers the triggered test alarms while it
    # runs. After a restart the list is empty again.
    test_alarms = []

    app = Flask(__name__)
    app.after_request(set_security_headers)
    register_error_pages(app)

    # Values that every template needs (header in base.html). That way not
    # every page has to pass them one by one.
    @app.context_processor
    def shared_values():
        """Returns the values that are available in every template."""
        return {
            "as_of": clock().strftime("%Y-%m-%d %H:%M"),
            "poll_seconds": POLL_SECONDS,
            "with_test_alarm": with_test_alarm,
            "appearance": APPEARANCE,
        }

    # @app.route("/") connects the address "/" (start page) with the function
    # below. When someone opens the page, Flask runs it and sends the result
    # as HTML to the browser.
    @app.route("/")
    def overview():
        """Shows summary, current problems and all clients."""
        now = clock()
        clients = data_source.get_clients()
        rows = build_overview(clients, now)
        columns = [metric["name"] for metric in METRICS.values()]
        return render_template(
            "overview.html",
            tiles=build_tiles(summary(rows)),
            problems=current_problems(clients, now),
            columns=columns,
            rows=rows,
            offline_minutes=int(OFFLINE_AFTER.total_seconds() // 60),
        )

    # <path:client_id>: the part of the address after /clients/ is passed as
    # client_id, even if it contains a "/".
    @app.route("/clients/<path:client_id>")
    def client_detail(client_id):
        """Shows the history of the measurements of a client."""
        now = clock()
        client = find_client(data_source.get_clients(), client_id)
        if client is None:
            abort(404)
        try:
            history = data_source.get_history(client_id)
        except KeyError:
            abort(404)
        # request.args are the values after "?" in the address,
        # e.g. /clients/pc-1?range=7d.
        detail = build_detail(client, history, now,
                              request.args.get("range", ""))
        columns = [metric["name"] for metric in METRICS.values()]
        return render_template("client.html", detail=detail,
                               columns=columns)

    # This address does not deliver a page, but data in JSON format. It is
    # meant for static/alarm.js, which asks it regularly in the background.
    @app.route("/alarms.json")
    def alarms():
        """Returns the problems that trigger an alarm sound as JSON."""
        now = clock()
        problems = current_problems(data_source.get_clients(), now)
        # Append test alarms at the end. For alarm.js they look like real ones.
        return jsonify({"alarms": alarm_messages(problems) + test_alarms})

    # methods=["POST"]: this address changes something on the server. You use
    # POST for that, not GET. The browser sometimes opens GET addresses on
    # its own (e.g. when preloading), and that must not trigger an alarm.
    @app.route("/demo/test-alarm", methods=["POST"])
    def test_alarm():
        """Creates a made-up alarm that comes along with /alarms.json."""
        if not with_test_alarm:
            abort(404)  # with real data this address does not exist
        new_alarm = build_test_alarm(len(test_alarms) + 1)
        test_alarms.append(new_alarm)
        # 201 means "created": the server made something new.
        return jsonify({"test_alarm": new_alarm}), 201

    @app.route("/status")
    def status():
        """Reports that the frontend is running (for K3s, without backend)."""
        # K3s asks this address regularly (probes in deploy/k3s/).
        # Deliberately without asking the backend: if only the backend is
        # gone, the frontend should stay reachable and show the hint
        # "Backend unreachable". Restarting the frontend would not help.
        return jsonify({"status": "OK", "message": "Frontend running"}), 200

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
