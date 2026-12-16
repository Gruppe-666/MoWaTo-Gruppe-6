"""Blueprint clients: GET /clients and GET /clients/<id>/measurements.

Used by the frontend. The answers have the same format as
src/frontend/data/mock_data.json.
"""

from flask import Blueprint, jsonify

from src.backend.api.auth import missing_auth
from src.backend.api.errors import error_response


def create_clients_blueprint(storage, read_key):
    """Builds the blueprint with the routes for clients and their history."""
    blueprint = Blueprint("clients", __name__)

    @blueprint.route("/clients", methods=["GET"])
    def clients():
        """Returns all clients with their last measurement."""
        auth_error = missing_auth(read_key)
        if auth_error is not None:
            return auth_error
        return jsonify(storage.get_clients()), 200

    @blueprint.route("/clients/<client_id>/measurements", methods=["GET"])
    def measurements(client_id):
        """Returns all measurements of a client, the oldest first."""
        auth_error = missing_auth(read_key)
        if auth_error is not None:
            return auth_error
        try:
            history = storage.get_history(client_id)
        except KeyError:
            # 404 means "Not Found": this client does not exist.
            return error_response(f"Unknown client ID: {client_id}", 404)
        return jsonify(history), 200

    return blueprint
