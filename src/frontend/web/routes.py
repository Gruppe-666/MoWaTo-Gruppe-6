"""Module routes: the pages and addresses of the frontend (Flask blueprint).

A blueprint is a group of routes. app.py plugs it into the application.
The routes never fetch data themselves, but always ask the data source
(data/), and they never calculate, that happens in logic/. The templates
only show the finished texts.
"""

from flask import Blueprint, abort, jsonify, render_template, request

from src.frontend.logic.alarms import (
    POLL_SECONDS,
    alarm_messages,
    build_test_alarm,
)
from src.frontend.logic.detail import build_detail, find_client
from src.frontend.logic.display import APPEARANCE, METRICS
from src.frontend.logic.overview import (
    build_overview,
    build_tiles,
    current_problems,
    summary,
)
from src.frontend.logic.status import OFFLINE_AFTER


def create_pages_blueprint(data_source, clock, with_test_alarm):
    """Builds the blueprint "pages" with all pages and addresses."""
    # Data source, clock and the switch for the test alarm come in as
    # parameters, just as create_app gets them. That way the tests can
    # still pass in their own mock data and a fixed clock.

    # This is where the blueprint remembers the triggered test alarms while
    # the app runs. After a restart the list is empty again.
    test_alarms = []

    blueprint = Blueprint("pages", __name__)

    # Values that every template needs (header in base.html). That way not
    # every page has to pass them one by one.
    @blueprint.app_context_processor
    def shared_values():
        """Returns the values that are available in every template."""
        return {
            "as_of": clock().strftime("%Y-%m-%d %H:%M"),
            "poll_seconds": POLL_SECONDS,
            "with_test_alarm": with_test_alarm,
            "appearance": APPEARANCE,
        }

    # @blueprint.route("/") connects the address "/" (start page) with the
    # function below. When someone opens the page, Flask runs it and sends the result
    # as HTML to the browser.
    @blueprint.route("/")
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
    @blueprint.route("/clients/<path:client_id>")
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
    @blueprint.route("/alarms.json")
    def alarms():
        """Returns the problems that trigger an alarm sound as JSON."""
        now = clock()
        problems = current_problems(data_source.get_clients(), now)
        # Append test alarms at the end. For alarm.js they look like real ones.
        return jsonify({"alarms": alarm_messages(problems) + test_alarms})

    # methods=["POST"]: this address changes something on the server. You use
    # POST for that, not GET. The browser sometimes opens GET addresses on
    # its own (e.g. when preloading), and that must not trigger an alarm.
    @blueprint.route("/demo/test-alarm", methods=["POST"])
    def test_alarm():
        """Creates a made-up alarm that comes along with /alarms.json."""
        if not with_test_alarm:
            abort(404)  # with real data this address does not exist
        new_alarm = build_test_alarm(len(test_alarms) + 1)
        test_alarms.append(new_alarm)
        # 201 means "created": the server made something new.
        return jsonify({"test_alarm": new_alarm}), 201

    @blueprint.route("/status")
    def status():
        """Reports that the frontend is running (for K3s, without backend)."""
        # K3s asks this address regularly (probes in deploy/k3s/).
        # Deliberately without asking the backend: if only the backend is
        # gone, the frontend should stay reachable and show the hint
        # "Backend unreachable". Restarting the frontend would not help.
        return jsonify({"status": "OK", "message": "Frontend running"}), 200

    return blueprint
