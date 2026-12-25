"""Integration tests for Flask auth, tax calculation, AI chat, and report download."""

import pytest

from app import create_app
from database.db import init_db


@pytest.fixture()
def client(tmp_path):
    app = create_app("testing")
    app.config["DATABASE_PATH"] = str(tmp_path / "test_tax.db")
    with app.app_context():
        init_db()
    with app.test_client() as test_client:
        yield test_client


def test_health_and_landing_page(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"

    landing = client.get("/")
    assert landing.status_code == 200
    assert b"Tax Saving Assistant" in landing.data


def test_auth_calculation_chat_and_report_flow(client):
    # 1. Protected route requires auth
    unauth = client.post("/api/tax/calculate", json={"salary_income": 1_000_000})
    assert unauth.status_code == 401

    # 2. Register user
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Nair",
            "email": "priya@example.com",
            "password": "password123",
            "age_group": "below_60",
        },
    )
    assert reg.status_code == 201
    assert reg.get_json()["user"]["email"] == "priya@example.com"

    # 3. Calculate tax
    calc = client.post(
        "/api/tax/calculate",
        json={
            "salary_income": 1_650_000,
            "other_income": 25_000,
            "sec_80c": 80_000,
            "sec_80d_self": 15_000,
        },
    )
    assert calc.status_code == 200
    calc_data = calc.get_json()
    calc_id = calc_data["calculation_id"]
    assert calc_data["comparison"]["recommended_regime"] in {"Old Regime", "New Regime"}
    assert len(calc_data["ai_insights"]["insights"]) >= 1

    # 4. Context-aware AI chat
    chat = client.post(
        "/api/ai/chat",
        json={"message": "Which regime is better for me?"},
    )
    assert chat.status_code == 200
    assert "Regime" in chat.get_json()["reply"]

    # 5. Download HTML and TXT reports
    html_rep = client.get(f"/api/tax/report/{calc_id}?format=html")
    assert html_rep.status_code == 200
    assert b"Tax Saving Assistant" in html_rep.data

    txt_rep = client.get(f"/api/tax/report/{calc_id}?format=txt")
    assert txt_rep.status_code == 200
    assert b"INCOME TAX SUMMARY REPORT" in txt_rep.data

    # 6. Logout
    logout = client.post("/api/auth/logout")
    assert logout.status_code == 200
