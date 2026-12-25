"""FY 2025-26 Indian Income Tax Calculation & Regime Comparison Engine."""

from typing import Any

FINANCIAL_YEAR = "FY 2025-26 (AY 2026-27)"
CESS_RATE = 0.04

# Progressive tax slabs: list of (upper_limit_or_None, rate)
NEW_REGIME_SLABS = [
    (400_000, 0.00),
    (800_000, 0.05),
    (1_200_000, 0.10),
    (1_600_000, 0.15),
    (2_000_000, 0.20),
    (2_400_000, 0.25),
    (None, 0.30),
]

OLD_REGIME_SLABS_BY_AGE = {
    "below_60": [
        (250_000, 0.00),
        (500_000, 0.05),
        (1_000_000, 0.20),
        (None, 0.30),
    ],
    "senior_60_80": [
        (300_000, 0.00),
        (500_000, 0.05),
        (1_000_000, 0.20),
        (None, 0.30),
    ],
    "super_senior_80_plus": [
        (500_000, 0.00),
        (1_000_000, 0.20),
        (None, 0.30),
    ],
}


def _non_negative_float(value: Any) -> float:
    """Parse a numeric input safely and clamp to >= 0."""
    if value is None or value == "":
        return 0.0
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid numeric value: {value}") from exc
    if parsed < 0:
        raise ValueError("Income and deduction values cannot be negative.")
    return parsed


def _compute_slabs(
    taxable_income: float, slabs: list[tuple[int | None, float]]
) -> tuple[float, list[dict[str, Any]]]:
    """Compute progressive slab tax and return total + per-slab breakdown."""
    total_tax = 0.0
    prev_limit = 0.0
    breakdown: list[dict[str, Any]] = []

    for upper, rate in slabs:
        if taxable_income <= prev_limit:
            break
        if upper is None:
            taxable_in_slab = taxable_income - prev_limit
            label = f"Above ₹{prev_limit:,.0f}"
        else:
            taxable_in_slab = min(taxable_income, upper) - prev_limit
            label = f"₹{prev_limit:,.0f} – ₹{upper:,.0f}"

        tax_in_slab = round(taxable_in_slab * rate, 2)
        total_tax += tax_in_slab
        breakdown.append(
            {
                "slab": label,
                "rate_percent": int(rate * 100),
                "taxable_amount": round(taxable_in_slab, 2),
                "tax_amount": tax_in_slab,
            }
        )
        if upper is not None:
            prev_limit = float(upper)

    return round(total_tax, 2), breakdown


def _compute_surcharge(
    taxable_income: float, tax_after_rebate: float, regime: str
) -> float:
    """Compute applicable surcharge based on taxable income and regime."""
    if taxable_income <= 5_000_000 or tax_after_rebate <= 0:
        return 0.0
    if taxable_income <= 10_000_000:
        rate = 0.10
    elif taxable_income <= 20_000_000:
        rate = 0.15
    elif taxable_income <= 50_000_000:
        rate = 0.25
    else:
        rate = 0.25 if regime == "new" else 0.37
    return round(tax_after_rebate * rate, 2)


def normalize_tax_input(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize raw income and deduction inputs."""
    age_group = payload.get("age_group", "below_60")
    if age_group not in OLD_REGIME_SLABS_BY_AGE:
        age_group = "below_60"

    parents_senior = bool(payload.get("parents_senior", False))

    income = {
        "salary_income": _non_negative_float(payload.get("salary_income")),
        "business_income": _non_negative_float(payload.get("business_income")),
        "rental_income": _non_negative_float(payload.get("rental_income")),
        "capital_gains": _non_negative_float(payload.get("capital_gains")),
        "other_income": _non_negative_float(payload.get("other_income")),
    }

    deductions = {
        "sec_80c": _non_negative_float(payload.get("sec_80c")),
        "sec_80ccd_1b": _non_negative_float(payload.get("sec_80ccd_1b")),
        "sec_80ccd_2": _non_negative_float(payload.get("sec_80ccd_2")),
        "sec_80d_self": _non_negative_float(payload.get("sec_80d_self")),
        "sec_80d_parents": _non_negative_float(payload.get("sec_80d_parents")),
        "sec_24b": _non_negative_float(payload.get("sec_24b")),
        "sec_80e": _non_negative_float(payload.get("sec_80e")),
        "sec_80g": _non_negative_float(payload.get("sec_80g")),
        "sec_80tta_ttb": _non_negative_float(payload.get("sec_80tta_ttb")),
        "hra_exemption": _non_negative_float(payload.get("hra_exemption")),
    }

    return {
        "age_group": age_group,
        "parents_senior": parents_senior,
        "income": income,
        "deductions": deductions,
    }


def calculate_old_regime(normalized: dict[str, Any]) -> dict[str, Any]:
    """Calculate tax liability under the Old Tax Regime (FY 2025-26)."""
    income = normalized["income"]
    ded = normalized["deductions"]
    age_group = normalized["age_group"]
    parents_senior = normalized["parents_senior"]

    gross_income = round(sum(income.values()), 2)
    salary = income["salary_income"]

    # Statutory deduction caps under Old Regime
    std_deduction = min(50_000.0, salary)
    hra_exempt = min(ded["hra_exemption"], salary)
    cap_80c = min(ded["sec_80c"], 150_000.0)
    cap_80ccd_1b = min(ded["sec_80ccd_1b"], 50_000.0)
    cap_80ccd_2 = min(ded["sec_80ccd_2"], salary * 0.10)
    self_80d_limit = 50_000.0 if age_group != "below_60" else 25_000.0
    parents_80d_limit = 50_000.0 if parents_senior else 25_000.0
    cap_80d_self = min(ded["sec_80d_self"], self_80d_limit)
    cap_80d_parents = min(ded["sec_80d_parents"], parents_80d_limit)
    cap_24b = min(ded["sec_24b"], 200_000.0)
    cap_80e = ded["sec_80e"]
    cap_80g = ded["sec_80g"]
    tta_ttb_limit = 50_000.0 if age_group != "below_60" else 10_000.0
    cap_80tta_ttb = min(ded["sec_80tta_ttb"], tta_ttb_limit)

    applied_deductions = {
        "standard_deduction": round(std_deduction, 2),
        "hra_exemption": round(hra_exempt, 2),
        "sec_80c": round(cap_80c, 2),
        "sec_80ccd_1b": round(cap_80ccd_1b, 2),
        "sec_80ccd_2": round(cap_80ccd_2, 2),
        "sec_80d_self": round(cap_80d_self, 2),
        "sec_80d_parents": round(cap_80d_parents, 2),
        "sec_24b": round(cap_24b, 2),
        "sec_80e": round(cap_80e, 2),
        "sec_80g": round(cap_80g, 2),
        "sec_80tta_ttb": round(cap_80tta_ttb, 2),
    }

    total_deductions = round(sum(applied_deductions.values()), 2)
    taxable_income = round(max(0.0, gross_income - total_deductions), 2)

    slabs = OLD_REGIME_SLABS_BY_AGE[age_group]
    slab_tax, slab_breakdown = _compute_slabs(taxable_income, slabs)

    rebate_87a = 0.0
    if taxable_income <= 500_000:
        rebate_87a = min(slab_tax, 12_500.0)

    tax_after_rebate = round(max(0.0, slab_tax - rebate_87a), 2)
    surcharge = _compute_surcharge(taxable_income, tax_after_rebate, "old")
    cess = round((tax_after_rebate + surcharge) * CESS_RATE, 2)
    total_tax = round(tax_after_rebate + surcharge + cess, 2)
    effective_rate = round((total_tax / gross_income) * 100, 2) if gross_income > 0 else 0.0

    return {
        "regime": "Old Regime",
        "gross_income": gross_income,
        "total_deductions": total_deductions,
        "applied_deductions": applied_deductions,
        "taxable_income": taxable_income,
        "slab_tax": slab_tax,
        "slab_breakdown": slab_breakdown,
        "rebate_87a": round(rebate_87a, 2),
        "surcharge": surcharge,
        "cess": cess,
        "total_tax": total_tax,
        "effective_tax_rate": effective_rate,
    }


def calculate_new_regime(normalized: dict[str, Any]) -> dict[str, Any]:
    """Calculate tax liability under the New Tax Regime (FY 2025-26)."""
    income = normalized["income"]
    ded = normalized["deductions"]

    gross_income = round(sum(income.values()), 2)
    salary = income["salary_income"]

    # Budget 2025 New Regime: ₹75,000 standard deduction + Employer NPS u/s 80CCD(2) up to 14%
    std_deduction = min(75_000.0, salary)
    cap_80ccd_2 = min(ded["sec_80ccd_2"], salary * 0.14)

    applied_deductions = {
        "standard_deduction": round(std_deduction, 2),
        "sec_80ccd_2": round(cap_80ccd_2, 2),
    }

    total_deductions = round(sum(applied_deductions.values()), 2)
    taxable_income = round(max(0.0, gross_income - total_deductions), 2)

    slab_tax, slab_breakdown = _compute_slabs(taxable_income, NEW_REGIME_SLABS)

    # Section 87A Rebate (FY 2025-26): full rebate up to ₹12,00,000 taxable income (max ₹60,000)
    rebate_87a = 0.0
    tax_after_rebate = slab_tax
    if taxable_income <= 1_200_000:
        rebate_87a = min(slab_tax, 60_000.0)
        tax_after_rebate = round(max(0.0, slab_tax - rebate_87a), 2)
    elif taxable_income > 1_200_000:
        # Marginal relief: tax above ₹12L cannot exceed income exceeding ₹12L
        excess_income = taxable_income - 1_200_000
        if slab_tax > excess_income:
            rebate_87a = round(slab_tax - excess_income, 2)
            tax_after_rebate = round(excess_income, 2)

    surcharge = _compute_surcharge(taxable_income, tax_after_rebate, "new")
    cess = round((tax_after_rebate + surcharge) * CESS_RATE, 2)
    total_tax = round(tax_after_rebate + surcharge + cess, 2)
    effective_rate = round((total_tax / gross_income) * 100, 2) if gross_income > 0 else 0.0

    return {
        "regime": "New Regime",
        "gross_income": gross_income,
        "total_deductions": total_deductions,
        "applied_deductions": applied_deductions,
        "taxable_income": taxable_income,
        "slab_tax": slab_tax,
        "slab_breakdown": slab_breakdown,
        "rebate_87a": round(rebate_87a, 2),
        "surcharge": surcharge,
        "cess": cess,
        "total_tax": total_tax,
        "effective_tax_rate": effective_rate,
    }


def calculate_and_compare(payload: dict[str, Any]) -> dict[str, Any]:
    """Run both Old and New Regime calculations and return a full comparison."""
    normalized = normalize_tax_input(payload)
    old_res = calculate_old_regime(normalized)
    new_res = calculate_new_regime(normalized)

    old_tax = old_res["total_tax"]
    new_tax = new_res["total_tax"]

    if new_tax <= old_tax:
        recommended = "New Regime"
        savings = round(old_tax - new_tax, 2)
    else:
        recommended = "Old Regime"
        savings = round(new_tax - old_tax, 2)

    return {
        "financial_year": FINANCIAL_YEAR,
        "age_group": normalized["age_group"],
        "parents_senior": normalized["parents_senior"],
        "income_summary": {
            **normalized["income"],
            "gross_total_income": old_res["gross_income"],
        },
        "claimed_deductions": normalized["deductions"],
        "old_regime": old_res,
        "new_regime": new_res,
        "comparison": {
            "recommended_regime": recommended,
            "savings": savings,
            "old_regime_tax": old_tax,
            "new_regime_tax": new_tax,
            "difference": round(abs(old_tax - new_tax), 2),
        },
    }
