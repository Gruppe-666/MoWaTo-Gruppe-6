"""Module app: the backend (Flask). Accepts measurements and hands them out.

The clients send their measurements by POST to /measurements. The backend
validates them (validation.py) and stores them through a storage
(database.py). The frontend asks for the data with GET /clients and
GET /clients/<id>/measurements. Both log in with a key (auth.py). The
answers have the same format as src/frontend/data/mock_data.json.
Description of all endpoints and settings: docs/API.md.

The backend has three layers (docs/Architecture.md#backend):

    api/      HTTP: routes (blueprints), authentication, error answers
    domain/   rules: is a measurement valid? (no Flask, no database)
    db/       storing and reading in PostgreSQL

This file only puts the parts together.

Start (from the main folder of the repository, variables set):

    python -m src.backend.app

Then http://127.0.0.1:5001/status answers with "OK".
"""

import logging
import os

import waitress
from flask import Flask

from src.backend.api.clients import create_clients_blueprint
from src.backend.api.errors import register_error_handlers
from src.backend.api.measurements import create_measurements_blueprint
from src.backend.api.status import create_status_blueprint
from src.backend.config import load_config
from src.backend.db.database import DatabaseUnavailable, PostgresStorage

logger = logging.getLogger("mowato.backend")


def create_app(storage, config):
    """Builds the Flask application with storage and configuration and returns it."""
    # Storage and configuration come from outside, like the data source in
    # the frontend and mail_sender in alarm.py. Tests pass in a fake storage
    # that needs no database.
    app = Flask(__name__)
    register_error_handlers(app)
    # Each blueprint brings its routes along (api/status.py, ...).
    app.register_blueprint(create_status_blueprint(storage))
    app.register_blueprint(
        create_measurements_blueprint(storage, config.client_key))
    app.register_blueprint(create_clients_blueprint(storage, config.read_key))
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
