"""SQLite database initialization and CRUD helpers."""

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

from flask import current_app, g


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    age_group TEXT NOT NULL DEFAULT 'below_60',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tax_calculations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    financial_year TEXT NOT NULL DEFAULT 'FY 2025-26',
    gross_income REAL NOT NULL,
    old_regime_tax REAL NOT NULL,
    new_regime_tax REAL NOT NULL,
    recommended_regime TEXT NOT NULL,
    tax_savings REAL NOT NULL,
    input_payload TEXT NOT NULL,
    result_payload TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);
"""


def get_db() -> sqlite3.Connection:
    """Return a request-scoped SQLite connection."""
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        g.db = conn
    return g.db


def close_db(_error: Optional[BaseException] = None) -> None:
    """Close the request-scoped SQLite connection if open."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Initialize SQLite tables if they do not exist."""
    db = get_db()
    db.executescript(SCHEMA_SQL)
    db.commit()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_user(
    full_name: str, email: str, password_hash: str, age_group: str = "below_60"
) -> int:
    """Insert a new user and return their ID."""
    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO users (full_name, email, password_hash, age_group, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (full_name.strip(), email.strip().lower(), password_hash, age_group, _utc_now_iso()),
    )
    db.commit()
    return int(cursor.lastrowid)


def get_user_by_email(email: str) -> Optional[dict[str, Any]]:
    """Fetch a user record by email."""
    db = get_db()
    row = db.execute(
        "SELECT id, full_name, email, password_hash, age_group, created_at FROM users WHERE email = ?",
        (email.strip().lower(),),
    ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int) -> Optional[dict[str, Any]]:
    """Fetch a user record (excluding password hash) by ID."""
    db = get_db()
    row = db.execute(
        "SELECT id, full_name, email, age_group, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return dict(row) if row else None


def save_tax_calculation(
    user_id: int,
    input_payload: dict[str, Any],
    result_payload: dict[str, Any],
) -> int:
    """Persist a tax calculation result for a user."""
    db = get_db()
    comparison = result_payload["comparison"]
    cursor = db.execute(
        """
        INSERT INTO tax_calculations (
            user_id, financial_year, gross_income, old_regime_tax,
            new_regime_tax, recommended_regime, tax_savings,
            input_payload, result_payload, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            result_payload.get("financial_year", "FY 2025-26"),
            float(result_payload["income_summary"]["gross_total_income"]),
            float(result_payload["old_regime"]["total_tax"]),
            float(result_payload["new_regime"]["total_tax"]),
            comparison["recommended_regime"],
            float(comparison["savings"]),
            json.dumps(input_payload),
            json.dumps(result_payload),
            _utc_now_iso(),
        ),
    )
    db.commit()
    return int(cursor.lastrowid)


def get_user_calculations(user_id: int, limit: int = 10) -> list[dict[str, Any]]:
    """Retrieve recent tax calculations for a user."""
    db = get_db()
    rows = db.execute(
        """
        SELECT id, financial_year, gross_income, old_regime_tax, new_regime_tax,
               recommended_regime, tax_savings, input_payload, result_payload, created_at
        FROM tax_calculations
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (user_id, limit),
    ).fetchall()

    results = []
    for row in rows:
        item = dict(row)
        item["input_payload"] = json.loads(item["input_payload"])
        item["result_payload"] = json.loads(item["result_payload"])
        results.append(item)
    return results


def get_calculation_by_id(calc_id: int, user_id: int) -> Optional[dict[str, Any]]:
    """Retrieve a specific calculation owned by a user."""
    db = get_db()
    row = db.execute(
        """
        SELECT id, financial_year, gross_income, old_regime_tax, new_regime_tax,
               recommended_regime, tax_savings, input_payload, result_payload, created_at
        FROM tax_calculations
        WHERE id = ? AND user_id = ?
        """,
        (calc_id, user_id),
    ).fetchone()
    if not row:
        return None
    item = dict(row)
    item["input_payload"] = json.loads(item["input_payload"])
    item["result_payload"] = json.loads(item["result_payload"])
    return item


def save_chat_message(user_id: int, role: str, message: str) -> None:
    """Save a chat message to history."""
    db = get_db()
    db.execute(
        """
        INSERT INTO chat_history (user_id, role, message, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (user_id, role, message, _utc_now_iso()),
    )
    db.commit()


def get_chat_history(user_id: int, limit: int = 20) -> list[dict[str, Any]]:
    """Retrieve recent chat messages for a user in chronological order."""
    db = get_db()
    rows = db.execute(
        """
        SELECT id, role, message, created_at
        FROM chat_history
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (user_id, limit),
    ).fetchall()
    return [dict(r) for r in reversed(rows)]
