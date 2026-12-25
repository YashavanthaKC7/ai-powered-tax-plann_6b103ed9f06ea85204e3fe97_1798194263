"""Tax calculation, optimisation, history, and report download routes."""

from typing import Any

from flask import Blueprint, Response, current_app, jsonify, request, session

from database.db import (
    get_calculation_by_id,
    get_user_by_id,
    get_user_calculations,
    save_tax_calculation,
)
from routes.auth import login_required
from services.ai_advisory import generate_tax_insights
from services.optimizer import generate_optimization_recommendations
from services.report_generator import generate_html_report, generate_text_report
from services.tax_engine import calculate_and_compare

tax_bp = Blueprint("tax", __name__, url_prefix="/api/tax")


@tax_bp.post("/calculate")
@login_required
def calculate_tax() -> Any:
    """Calculate Old vs New Regime taxes, optimisation suggestions, and AI insights."""
    payload = request.get_json(silent=True) or {}
    user_id = session["user_id"]

    try:
        result = calculate_and_compare(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    optimization = generate_optimization_recommendations(payload, result)
    insights = generate_tax_insights(
        result,
        optimization,
        api_key=current_app.config.get("GROQ_API_KEY", ""),
        model=current_app.config.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
    )

    result["optimization"] = optimization
    result["ai_insights"] = insights

    calc_id = save_tax_calculation(user_id, payload, result)
    result["calculation_id"] = calc_id
    return jsonify(result), 200


@tax_bp.get("/history")
@login_required
def calculation_history() -> Any:
    """Return the user's recent saved tax calculations."""
    user_id = session["user_id"]
    history = get_user_calculations(user_id, limit=10)
    return jsonify({"history": history}), 200


@tax_bp.get("/report/<int:calc_id>")
@login_required
def download_report(calc_id: int) -> Any:
    """Download a formatted tax summary report (HTML or TXT) for a calculation."""
    user_id = session["user_id"]
    fmt = request.args.get("format", "html").lower()

    calc_record = get_calculation_by_id(calc_id, user_id)
    if not calc_record:
        return jsonify({"error": "Calculation record not found."}), 404

    user = get_user_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found."}), 404

    if fmt == "txt":
        content = generate_text_report(user, calc_record)
        return Response(
            content,
            mimetype="text/plain; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="tax-summary-{calc_id}.txt"'
            },
        )

    content = generate_html_report(user, calc_record)
    return Response(
        content,
        mimetype="text/html; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="tax-summary-{calc_id}.html"'
        },
    )
