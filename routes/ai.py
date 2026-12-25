"""AI Advisory and Context-Aware Chatbot routes."""

from typing import Any

from flask import Blueprint, current_app, jsonify, request, session

from database.db import get_chat_history, get_user_calculations, save_chat_message
from routes.auth import login_required
from services.ai_advisory import chat_with_tax_advisor

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


@ai_bp.post("/chat")
@login_required
def chat() -> Any:
    """Handle a conversational tax question using the user's latest calculation context."""
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify({"error": "Message cannot be empty."}), 400
    if len(message) > 1500:
        return jsonify({"error": "Message is too long (max 1500 characters)."}), 400

    user_id = session["user_id"]
    history = get_chat_history(user_id, limit=12)
    recent_calcs = get_user_calculations(user_id, limit=1)
    latest_calc = recent_calcs[0]["result_payload"] if recent_calcs else None
    latest_opt = latest_calc.get("optimization") if latest_calc else None

    result = chat_with_tax_advisor(
        user_message=message,
        chat_history=history,
        latest_calculation=latest_calc,
        optimization_result=latest_opt,
        api_key=current_app.config.get("GROQ_API_KEY", ""),
        model=current_app.config.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
    )

    save_chat_message(user_id, "user", message)
    save_chat_message(user_id, "assistant", result["reply"])

    return jsonify(result), 200


@ai_bp.get("/history")
@login_required
def chat_history() -> Any:
    """Return the user's recent chat conversation history."""
    user_id = session["user_id"]
    return jsonify({"messages": get_chat_history(user_id, limit=30)}), 200
