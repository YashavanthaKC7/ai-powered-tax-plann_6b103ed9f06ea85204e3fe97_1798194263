"""Unit tests for FY 2025-26 Indian Income Tax Engine."""

import pytest

from services.tax_engine import calculate_and_compare


def test_salaried_up_to_12_75_lakh_zero_tax_new_regime():
    """Salaried individual earning ₹12,75,000 gets ₹75k std ded + 87A rebate -> ₹0 tax."""
    result = calculate_and_compare({"salary_income": 1_275_000})
    new_r = result["new_regime"]

    assert new_r["applied_deductions"]["standard_deduction"] == 75_000.0
    assert new_r["taxable_income"] == 1_200_000.0
    assert new_r["slab_tax"] == 60_000.0
    assert new_r["rebate_87a"] == 60_000.0
    assert new_r["total_tax"] == 0.0
    assert result["comparison"]["recommended_regime"] == "New Regime"


def test_old_regime_statutory_deduction_caps():
    """Verify statutory caps are enforced under Old Regime."""
    result = calculate_and_compare(
        {
            "salary_income": 1_800_000,
            "sec_80c": 300_000,       # capped at 1,50,000
            "sec_80ccd_1b": 100_000, # capped at 50,000
            "sec_80d_self": 60_000,  # capped at 25,000 for below_60
            "sec_24b": 350_000,      # capped at 2,00,000
            "sec_80tta_ttb": 25_000, # capped at 10,000 for below_60
        }
    )
    applied = result["old_regime"]["applied_deductions"]

    assert applied["standard_deduction"] == 50_000.0
    assert applied["sec_80c"] == 150_000.0
    assert applied["sec_80ccd_1b"] == 50_000.0
    assert applied["sec_80d_self"] == 25_000.0
    assert applied["sec_24b"] == 200_000.0
    assert applied["sec_80tta_ttb"] == 10_000.0


def test_senior_citizen_old_regime_slabs():
    """Senior citizens (60-79) get ₹3,00,000 basic exemption in Old Regime."""
    result = calculate_and_compare(
        {"age_group": "senior_60_80", "other_income": 400_000}
    )
    old_r = result["old_regime"]
    assert old_r["slab_tax"] == 5_000.0  # 5% of (4L - 3L)
    assert old_r["rebate_87a"] == 5_000.0
    assert old_r["total_tax"] == 0.0


def test_negative_input_raises_value_error():
    """Negative income or deduction inputs must be rejected."""
    with pytest.raises(ValueError):
        calculate_and_compare({"salary_income": -50_000})
