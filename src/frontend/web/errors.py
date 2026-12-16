"""Module errors: shows errors as an understandable page (or JSON)."""

import logging

from flask import jsonify, render_template, request

from src.frontend.data.datasource import AuthError, BackendError

# A logger of its own for the frontend. In the cluster the messages end up
# in the log of the pod (kubectl logs).
logger = logging.getLogger("mowato.frontend")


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
