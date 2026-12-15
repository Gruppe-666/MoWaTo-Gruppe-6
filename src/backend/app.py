"""Module app: the backend (Flask). Accepts measurements and hands them out.

The clients send their measurements by POST to /measurements. The backend
validates them (validation.py) and stores them through a storage
(database.py). The frontend asks for the data with GET /clients and
GET /clients/<id>/measurements. Both log in with a key (auth.py). The
answers have the same format as src/frontend/mock_data.json.
Description of all endpoints and settings: docs/API.md.

Start (from the main folder of the repository, variables set):

    python -m src.backend.app

Then http://127.0.0.1:5001/status answers with "OK".
"""

import logging
import os

import waitress
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from src.backend.auth import is_key_valid
from src.backend.config import load_config
from src.backend.database import DatabaseUnavailable, PostgresStorage
from src.backend.validation import validate_measurement

# A logger of its own for the backend. Messages end up in the terminal or,
# in K3s, in the log of the pod (kubectl logs).
logger = logging.getLogger("mowato.backend")


def error_response(message, status_code):
    """Builds a JSON response {"errors": [message]} with the status code."""
    # All errors have the same format as the validation errors of
    # /measurements. That way a client only has to understand one kind of
    # error response.
    return jsonify({"errors": [message]}), status_code


def missing_auth(expected_key):
    """Returns a 401 response if the key is missing or wrong, otherwise None."""
    header = request.headers.get("Authorization")
    if is_key_valid(header, expected_key):
        return None
    # 401 means "Unauthorized": who are you? Please log in.
    return error_response(
        "Authentication missing or key is wrong "
        "(header: Authorization: Bearer <key>).", 401)


def register_error_handlers(app):
    """Makes sure that every error is answered as JSON too."""
    # Without this, Flask sends an HTML page on errors. A client that
    # expects JSON could not do anything with it.

    @app.errorhandler(HTTPException)
    def http_error(error):
        """Answers 404, 405 etc. with JSON instead of HTML."""
        return error_response(error.description, error.code)

    @app.errorhandler(DatabaseUnavailable)
    def database_error(error):
        """Answers with 503 if the database cannot be reached."""
        logger.error("Database unavailable: %s", error)
        # 503 means "Service Unavailable": try again later.
        # We do not reveal the reason (e.g. the host name of the database).
        return error_response("Database currently unavailable.", 503)

    @app.errorhandler(Exception)
    def unexpected_error(error):
        """Answers with 500 and writes the whole error to the log."""
        # logger.exception also writes the traceback, i.e. where exactly the
        # error happened. The client only gets a short message.
        logger.exception("Unexpected error")
        return error_response("Internal error in the backend.", 500)


def create_app(storage, config):
    """Builds the Flask application with storage and configuration and returns it."""
    # Storage and configuration come from outside, like the data source in
    # the frontend and mail_sender in alarm.py. Tests pass in a fake storage
    # that needs no database.
    app = Flask(__name__)
    register_error_handlers(app)

    @app.route("/status", methods=["GET"])
    def status():
        """Reports whether backend and database are ready (no authentication)."""
        # K3s asks this address regularly. Only with 200 does it send
        # requests to the backend (readinessProbe in deploy/k3s/).
        if not storage.is_reachable():
            return jsonify({"status": "ERROR",
                            "message": "Database unavailable"}), 503
        return jsonify({"status": "OK", "message": "Server running"}), 200

    @app.route("/measurements", methods=["POST"])
    def receive_measurement():
        """Accepts a measurement as JSON, validates it and stores it."""
        auth_error = missing_auth(config.client_key)
        if auth_error is not None:
            return auth_error

        # silent=True: with broken JSON Flask returns None instead of sending
        # an error page itself. That way we always answer with JSON.
        data = request.get_json(silent=True)
        if data is None:
            return error_response("The content is not valid JSON.", 400)

        errors = validate_measurement(data)
        if errors:
            # 400 means "Bad Request": the client sent something wrong.
            return jsonify({"errors": errors}), 400

        storage.save_measurement(data)
        # 201 means "Created": something new was created.
        return jsonify({"message": "Measurement saved"}), 201

    @app.route("/clients", methods=["GET"])
    def clients():
        """Returns all clients with their last measurement."""
        auth_error = missing_auth(config.read_key)
        if auth_error is not None:
            return auth_error
        return jsonify(storage.get_clients()), 200

    @app.route("/clients/<client_id>/measurements", methods=["GET"])
    def measurements(client_id):
        """Returns all measurements of a client, the oldest first."""
        auth_error = missing_auth(config.read_key)
        if auth_error is not None:
            return auth_error
        try:
            history = storage.get_history(client_id)
        except KeyError:
            # 404 means "Not Found": this client does not exist.
            return error_response(f"Unknown client ID: {client_id}", 404)
        return jsonify(history), 200

    return app


def main():
    """Reads the configuration, creates the tables and starts the server."""
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    try:
        config = load_config(os.environ)
        storage = PostgresStorage(config.database_url)
        storage.create_tables()
    except (ValueError, DatabaseUnavailable) as error:
        # SystemExit ends the program with exit code 1 and only prints the
        # message, without a long traceback. K3s then restarts the pod.
        raise SystemExit(f"Backend does not start: {error}") from error
    logger.info("Backend starting on %s:%s", config.host, config.port)
    # waitress instead of app.run(): app.run() starts the Flask development
    # server, which according to the Flask docs is not meant for production.
    # waitress is a real server and runs on Windows and Linux.
    waitress.serve(create_app(storage, config),
                   host=config.host, port=config.port)


if __name__ == "__main__":
    main()
