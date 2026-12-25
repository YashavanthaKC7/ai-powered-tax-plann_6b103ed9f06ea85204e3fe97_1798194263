"""Main Flask application factory and page routes for Tax Saving Assistant."""

import os
from typing import Any

from flask import Flask, jsonify, redirect, render_template, session, url_for

from config import config_map
from database.db import close_db, init_db
from routes.ai import ai_bp
from routes.auth import auth_bp
from routes.tax import tax_bp


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application."""
    env_name = config_name or os.getenv("FLASK_ENV", "development")
    app = Flask(__name__)
    app.config.from_object(config_map.get(env_name, config_map["development"]))

    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()

    app.register_blueprint(auth_bp)
    app.register_blueprint(tax_bp)
    app.register_blueprint(ai_bp)

    @app.get("/")
    def index() -> Any:
        return render_template("index.html", authenticated=bool(session.get("user_id")))

    @app.get("/auth")
    def auth_page() -> Any:
        if session.get("user_id"):
            return redirect(url_for("dashboard_page"))
        return render_template("auth.html")

    @app.get("/dashboard")
    def dashboard_page() -> Any:
        if not session.get("user_id"):
            return redirect(url_for("auth_page"))
        return render_template("dashboard.html")

    @app.get("/health")
    def health_check() -> Any:
        return jsonify({"status": "ok", "service": "Tax Saving Assistant"}), 200

    @app.errorhandler(404)
    def not_found(_err: Any) -> Any:
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(500)
    def server_error(_err: Any) -> Any:
        return jsonify({"error": "An unexpected server error occurred."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=app.config.get("DEBUG", False))
