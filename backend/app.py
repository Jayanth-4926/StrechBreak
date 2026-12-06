"""
Flask REST API for the Smart Long Weekend & Holiday Planner.

Connects frontend HTTP requests to the HolidayViewModel (MVVM pattern).
"""

import sys
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

# Ensure backend directory is on sys.path even when executed directly.
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from services.ml_service import train_and_evaluate_model
from viewmodel.holiday_viewmodel import HolidayViewModel


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    CORS(app)
    viewmodel = HolidayViewModel()

    @app.get("/api/health")
    def health_check():
        return jsonify({"status": "ok", "service": "Smart Long Weekend & Holiday Planner"})

    @app.post("/api/plan")
    def plan_holidays():
        try:
            payload = request.get_json(silent=True) or {}
            result = viewmodel.plan_holidays(payload)
            return jsonify(result), 200
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except FileNotFoundError as exc:
            return jsonify({"error": str(exc)}), 404
        except Exception as exc:
            return jsonify({"error": f"Unexpected server error: {exc}"}), 500

    @app.get("/api/festivals")
    def list_festivals():
        try:
            year = request.args.get("year")
            state = request.args.get("state")
            result = viewmodel.get_festivals(year=year, state=state)
            return jsonify(result), 200
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except Exception as exc:
            return jsonify({"error": f"Unexpected server error: {exc}"}), 500

    @app.post("/api/festivals")
    def save_festival():
        try:
            payload = request.get_json(silent=True) or {}
            result = viewmodel.save_festival(payload)
            return jsonify(result), 201
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except Exception as exc:
            return jsonify({"error": f"Unexpected server error: {exc}"}), 500

    @app.get("/api/ml-info")
    def ml_info():
        try:
            return jsonify(viewmodel.get_model_info()), 200
        except Exception as exc:
            return jsonify({"error": f"Unexpected server error: {exc}"}), 500

    @app.post("/api/ml-retrain")
    def ml_retrain():
        try:
            bundle = train_and_evaluate_model()
            return jsonify(
                {
                    "message": "Random Forest model retrained successfully.",
                    "algorithm": "RandomForestClassifier",
                    "metrics": bundle.metrics,
                }
            ), 200
        except Exception as exc:
            return jsonify({"error": f"Unexpected server error: {exc}"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
