"""Unit tests for the Deduction Optimisation Module."""

from services.optimizer import generate_optimization_recommendations
from services.tax_engine import calculate_and_compare


def test_optimizer_identifies_unused_limits_and_savings():
    payload = {
        "salary_income": 1_800_000,
        "sec_80c": 50_000,
        "sec_80ccd_1b": 0,
        "sec_80d_self": 0,
    }
    calc = calculate_and_compare(payload)
    opt = generate_optimization_recommendations(payload, calc)

    sections = {o["section"]: o for o in opt["opportunities"]}
    assert "Section 80C" in sections
    assert sections["Section 80C"]["unused_limit"] == 100_000.0
    assert "Section 80CCD(2)" in sections
    assert opt["total_unused_deduction_capacity"] > 0
    assert opt["max_potential_additional_tax_saving"] > 0
