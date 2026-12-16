"""Blueprint measurements: POST /measurements, used by the agents."""

from flask import Blueprint, jsonify, request

from src.backend.api.auth import missing_auth
from src.backend.api.errors import error_response
from src.backend.domain.validation import validate_measurement


def create_measurements_blueprint(storage, client_key):
    """Builds the blueprint with the route POST /measurements."""
    blueprint = Blueprint("measurements", __name__)

    @blueprint.route("/measurements", methods=["POST"])
    def receive_measurement():
        """Accepts a measurement as JSON, validates it and stores it."""
        auth_error = missing_auth(client_key)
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

    return blueprint
