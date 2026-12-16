"""Blueprint status: GET /status, for K3s and for people."""

from flask import Blueprint, jsonify


def create_status_blueprint(storage):
    """Builds the blueprint with the route GET /status."""
    # A blueprint is a group of routes that belong together. The storage
    # comes in as a parameter, just as create_app gets it. That way the
    # tests can still pass in a fake storage.
    blueprint = Blueprint("status", __name__)

    @blueprint.route("/status", methods=["GET"])
    def status():
        """Reports whether backend and database are ready (no authentication)."""
        # K3s asks this address regularly. Only with 200 does it send
        # requests to the backend (readinessProbe in deploy/k3s/).
        if not storage.is_reachable():
            return jsonify({"status": "ERROR",
                            "message": "Database unavailable"}), 503
        return jsonify({"status": "OK", "message": "Server running"}), 200

    return blueprint
