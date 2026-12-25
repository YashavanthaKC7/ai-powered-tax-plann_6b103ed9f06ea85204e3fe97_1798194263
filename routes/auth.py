"""Authentication routes: register, login, logout, and current session."""

from functools import wraps
from typing import Any, Callable

from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import create_user, get_user_by_email, get_user_by_id

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def login_required(view_func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator enforcing an authenticated user session."""

    @wraps(view_func)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        user_id = session.get("user_id")
        if not user_id:
            return jsonify({"error": "Authentication required."}), 401
        user = get_user_by_id(user_id)
        if not user:
            session.clear()
            return jsonify({"error": "Session invalid. Please log in again."}), 401
        return view_func(*args, **kwargs)

    return wrapped


@auth_bp.post("/register")
def register() -> Any:
    """Register a new taxpayer account."""
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    age_group = str(data.get("age_group", "below_60"))

    if len(full_name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters."}), 400
    if "@" not in email or "." not in email:
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400
    if age_group not in {"below_60", "senior_60_80", "super_senior_80_plus"}:
        age_group = "below_60"

    if get_user_by_email(email):
        return jsonify({"error": "An account with this email already exists."}), 409

    password_hash = generate_password_hash(password)
    user_id = create_user(full_name, email, password_hash, age_group)
    session["user_id"] = user_id

    user = get_user_by_id(user_id)
    return jsonify({"message": "Registration successful.", "user": user}), 201


@auth_bp.post("/login")
def login() -> Any:
    """Authenticate an existing user and start a session."""
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = get_user_by_email(email)
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password."}), 401

    session["user_id"] = user["id"]
    return jsonify(
        {
            "message": "Login successful.",
            "user": {
                "id": user["id"],
                "full_name": user["full_name"],
                "email": user["email"],
                "age_group": user["age_group"],
            },
        }
    )


@auth_bp.post("/logout")
def logout() -> Any:
    """Clear the current user session."""
    session.clear()
    return jsonify({"message": "Logged out successfully."})


@auth_bp.get("/me")
def current_user() -> Any:
    """Return the currently authenticated user, if any."""
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"authenticated": False, "user": None}), 200
    user = get_user_by_id(user_id)
    if not user:
        session.clear()
        return jsonify({"authenticated": False, "user": None}), 200
    return jsonify({"authenticated": True, "user": user}), 200
