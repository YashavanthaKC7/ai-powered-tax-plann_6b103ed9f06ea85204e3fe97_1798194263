"""Intelligent Tax Deduction Optimisation Module."""

from typing import Any

from services.tax_engine import calculate_and_compare


def generate_optimization_recommendations(
    payload: dict[str, Any], calculation_result: dict[str, Any]
) -> dict[str, Any]:
    """
    Identify unused statutory deduction limits and simulate potential tax savings
    for each actionable tax-saving opportunity.
    """
    income = calculation_result["income_summary"]
    ded = calculation_result["claimed_deductions"]
    age_group = calculation_result["age_group"]
    parents_senior = calculation_result["parents_senior"]
    salary = income["salary_income"]

    old_applied = calculation_result["old_regime"]["applied_deductions"]
    new_applied = calculation_result["new_regime"]["applied_deductions"]
    current_best_tax = min(
        calculation_result["old_regime"]["total_tax"],
        calculation_result["new_regime"]["total_tax"],
    )

    opportunities: list[dict[str, Any]] = []

    def _simulate_impact(field: str, target_value: float) -> float:
        sim_payload = {**payload, field: target_value}
        sim_result = calculate_and_compare(sim_payload)
        sim_best_tax = min(
            sim_result["old_regime"]["total_tax"],
            sim_result["new_regime"]["total_tax"],
        )
        return round(max(0.0, current_best_tax - sim_best_tax), 2)

    # 1. Section 80C (Old Regime)
    limit_80c = 150_000.0
    used_80c = old_applied["sec_80c"]
    unused_80c = max(0.0, limit_80c - used_80c)
    if unused_80c > 0:
        opportunities.append(
            {
                "section": "Section 80C",
                "title": "Maximise Section 80C Investments",
                "regime_applicability": "Old Regime",
                "current_claimed": used_80c,
                "statutory_limit": limit_80c,
                "unused_limit": round(unused_80c, 2),
                "potential_tax_saving": _simulate_impact("sec_80c", limit_80c),
                "instruments": "ELSS Mutual Funds, PPF, EPF, 5-Year Tax-Saving FD, LIC, Home Loan Principal",
                "priority": "High" if unused_80c >= 50_000 else "Medium",
            }
        )

    # 2. Section 80CCD(1B) - Additional NPS
    limit_80ccd_1b = 50_000.0
    used_80ccd_1b = old_applied["sec_80ccd_1b"]
    unused_80ccd_1b = max(0.0, limit_80ccd_1b - used_80ccd_1b)
    if unused_80ccd_1b > 0:
        opportunities.append(
            {
                "section": "Section 80CCD(1B)",
                "title": "Additional NPS Tier-1 Contribution",
                "regime_applicability": "Old Regime",
                "current_claimed": used_80ccd_1b,
                "statutory_limit": limit_80ccd_1b,
                "unused_limit": round(unused_80ccd_1b, 2),
                "potential_tax_saving": _simulate_impact("sec_80ccd_1b", limit_80ccd_1b),
                "instruments": "National Pension System (NPS) Tier-1 Account (exclusive ₹50,000 over 80C)",
                "priority": "High" if unused_80ccd_1b >= 25_000 else "Medium",
            }
        )

    # 3. Section 80CCD(2) - Employer NPS (Allowed in BOTH New & Old Regimes!)
    if salary > 0:
        limit_80ccd_2_new = round(salary * 0.14, 2)
        used_80ccd_2 = new_applied["sec_80ccd_2"]
        unused_80ccd_2 = max(0.0, limit_80ccd_2_new - used_80ccd_2)
        if unused_80ccd_2 > 0:
            opportunities.append(
                {
                    "section": "Section 80CCD(2)",
                    "title": "Employer NPS Contribution (Both Regimes)",
                    "regime_applicability": "Both Regimes (up to 14% in New, 10% in Old)",
                    "current_claimed": used_80ccd_2,
                    "statutory_limit": limit_80ccd_2_new,
                    "unused_limit": round(unused_80ccd_2, 2),
                    "potential_tax_saving": _simulate_impact("sec_80ccd_2", limit_80ccd_2_new),
                    "instruments": "Corporate NPS routed via employer payroll restructuring",
                    "priority": "High",
                }
            )

    # 4. Section 80D - Self & Family Health Insurance
    limit_80d_self = 50_000.0 if age_group != "below_60" else 25_000.0
    used_80d_self = old_applied["sec_80d_self"]
    unused_80d_self = max(0.0, limit_80d_self - used_80d_self)
    if unused_80d_self > 0:
        opportunities.append(
            {
                "section": "Section 80D (Self & Family)",
                "title": "Health Insurance & Preventive Check-up",
                "regime_applicability": "Old Regime",
                "current_claimed": used_80d_self,
                "statutory_limit": limit_80d_self,
                "unused_limit": round(unused_80d_self, 2),
                "potential_tax_saving": _simulate_impact("sec_80d_self", limit_80d_self),
                "instruments": "Medical insurance premium for self, spouse, children + ₹5,000 preventive check-up",
                "priority": "Medium",
            }
        )

    # 5. Section 80D - Parents Health Insurance
    limit_80d_parents = 50_000.0 if parents_senior else 25_000.0
    used_80d_parents = old_applied["sec_80d_parents"]
    unused_80d_parents = max(0.0, limit_80d_parents - used_80d_parents)
    if unused_80d_parents > 0:
        opportunities.append(
            {
                "section": "Section 80D (Parents)",
                "title": "Parents Health Insurance Cover",
                "regime_applicability": "Old Regime",
                "current_claimed": used_80d_parents,
                "statutory_limit": limit_80d_parents,
                "unused_limit": round(unused_80d_parents, 2),
                "potential_tax_saving": _simulate_impact("sec_80d_parents", limit_80d_parents),
                "instruments": "Health insurance policy for parents (higher ₹50,000 limit for senior citizens)",
                "priority": "Medium",
            }
        )

    # 6. Section 80TTA / 80TTB - Savings Interest
    limit_tta_ttb = 50_000.0 if age_group != "below_60" else 10_000.0
    used_tta_ttb = old_applied["sec_80tta_ttb"]
    unused_tta_ttb = max(0.0, limit_tta_ttb - used_tta_ttb)
    if unused_tta_ttb > 0 and income["other_income"] > 0:
        sec_label = "Section 80TTB" if age_group != "below_60" else "Section 80TTA"
        opportunities.append(
            {
                "section": sec_label,
                "title": f"Claim {sec_label} Interest Deduction",
                "regime_applicability": "Old Regime",
                "current_claimed": used_tta_ttb,
                "statutory_limit": limit_tta_ttb,
                "unused_limit": round(unused_tta_ttb, 2),
                "potential_tax_saving": _simulate_impact("sec_80tta_ttb", limit_tta_ttb),
                "instruments": "Savings bank account interest (and FD interest for senior citizens under 80TTB)",
                "priority": "Low",
            }
        )

    # Sort opportunities by potential tax saving descending, then unused limit descending
    opportunities.sort(
        key=lambda item: (item["potential_tax_saving"], item["unused_limit"]),
        reverse=True,
    )

    total_unused_deductions = round(sum(o["unused_limit"] for o in opportunities), 2)

    # Combined max-optimization simulation under Old Regime vs New Regime
    fully_optimized_payload = {
        **payload,
        "sec_80c": max(ded["sec_80c"], 150_000.0),
        "sec_80ccd_1b": max(ded["sec_80ccd_1b"], 50_000.0),
        "sec_80ccd_2": max(ded["sec_80ccd_2"], round(salary * 0.14, 2)) if salary > 0 else ded["sec_80ccd_2"],
        "sec_80d_self": max(ded["sec_80d_self"], limit_80d_self),
        "sec_80d_parents": max(ded["sec_80d_parents"], limit_80d_parents),
    }
    optimized_comparison = calculate_and_compare(fully_optimized_payload)
    optimized_best_tax = min(
        optimized_comparison["old_regime"]["total_tax"],
        optimized_comparison["new_regime"]["total_tax"],
    )
    max_additional_saving = round(max(0.0, current_best_tax - optimized_best_tax), 2)

    return {
        "total_unused_deduction_capacity": total_unused_deductions,
        "max_potential_additional_tax_saving": max_additional_saving,
        "optimized_recommended_regime": optimized_comparison["comparison"]["recommended_regime"],
        "opportunities": opportunities,
    }
