"""Module errors: every error of the backend is answered as JSON."""

import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.backend.db.database import DatabaseUnavailable

# A logger of its own for the backend. Messages end up in the terminal or,
# in K3s, in the log of the pod (kubectl logs).
logger = logging.getLogger("mowato.backend")


def error_response(message, status_code):
    """Builds a JSON response {"errors": [message]} with the status code."""
    # All errors have the same format as the validation errors of
    # /measurements. That way a client only has to understand one kind of
    # error response.
    return jsonify({"errors": [message]}), status_code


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
