"""AI-Powered Tax Advisory and Context-Aware Chatbot using Groq Llama 3.3."""

import json
import logging
from typing import Any, Optional

from groq import Groq

logger = logging.getLogger(__name__)


def _is_valid_api_key(api_key: str) -> bool:
    return bool(api_key and api_key.strip() and api_key.strip() != "your_groq_api_key_here")


def _build_context_summary(
    calculation_result: Optional[dict[str, Any]],
    optimization_result: Optional[dict[str, Any]] = None,
) -> str:
    """Create a concise, structured summary of the user's tax context."""
    if not calculation_result:
        return "No tax calculation has been run yet by the user."

    inc = calculation_result["income_summary"]
    old_r = calculation_result["old_regime"]
    new_r = calculation_result["new_regime"]
    comp = calculation_result["comparison"]

    lines = [
        f"Financial Year: {calculation_result.get('financial_year', 'FY 2025-26')}",
        f"Age Group: {calculation_result.get('age_group', 'below_60')}",
        f"Gross Total Income: ₹{inc['gross_total_income']:,.2f}",
        f"  - Salary: ₹{inc['salary_income']:,.2f}",
        f"  - Business/Freelance: ₹{inc['business_income']:,.2f}",
        f"  - Rental Income: ₹{inc['rental_income']:,.2f}",
        f"  - Capital Gains: ₹{inc['capital_gains']:,.2f}",
        f"  - Other Income: ₹{inc['other_income']:,.2f}",
        f"Old Regime: Taxable Income ₹{old_r['taxable_income']:,.2f}, Total Tax ₹{old_r['total_tax']:,.2f} (Deductions ₹{old_r['total_deductions']:,.2f})",
        f"New Regime: Taxable Income ₹{new_r['taxable_income']:,.2f}, Total Tax ₹{new_r['total_tax']:,.2f} (Deductions ₹{new_r['total_deductions']:,.2f})",
        f"Recommended Regime: {comp['recommended_regime']} (Saves ₹{comp['savings']:,.2f})",
    ]

    if optimization_result and optimization_result.get("opportunities"):
        lines.append("Top Unused Deduction Opportunities:")
        for opp in optimization_result["opportunities"][:4]:
            lines.append(
                f"  - {opp['section']}: Unused ₹{opp['unused_limit']:,.0f}, Potential Tax Saving ₹{opp['potential_tax_saving']:,.0f}"
            )

    return "\n".join(lines)


def _deterministic_insights(
    calculation_result: dict[str, Any],
    optimization_result: dict[str, Any],
) -> dict[str, Any]:
    """Generate structured, personalized insights without external API calls."""
    comp = calculation_result["comparison"]
    old_r = calculation_result["old_regime"]
    new_r = calculation_result["new_regime"]
    inc = calculation_result["income_summary"]
    opps = optimization_result.get("opportunities", [])

    insights = []

    if comp["savings"] > 0:
        insights.append(
            f"{comp['recommended_regime']} is optimal for your profile, saving ₹{comp['savings']:,.0f} "
            f"compared to the {'Old Regime' if comp['recommended_regime'] == 'New Regime' else 'New Regime'}."
        )
    else:
        insights.append(
            "Both Old and New Tax Regimes result in the exact same tax liability for your current inputs."
        )

    if new_r["rebate_87a"] > 0 and new_r["total_tax"] == 0:
        insights.append(
            f"Under the New Regime (FY 2025-26), you qualify for Section 87A rebate of ₹{new_r['rebate_87a']:,.0f}, "
            "reducing your total tax liability to ₹0."
        )

    if opps:
        top = opps[0]
        insights.append(
            f"Biggest optimisation lever: {top['section']} has ₹{top['unused_limit']:,.0f} of unused limit "
            f"({top['instruments']}), which can save up to ₹{top['potential_tax_saving']:,.0f} in tax."
        )
    else:
        insights.append(
            "You have utilised all major statutory deduction limits applicable to your income profile."
        )

    if inc["salary_income"] > 0 and new_r["applied_deductions"]["sec_80ccd_2"] == 0:
        insights.append(
            "Consider routing up to 14% of your basic salary into Corporate NPS (Section 80CCD(2)) — "
            "it is one of the few deductions allowed under both New and Old Tax Regimes."
        )

    summary = (
        f"Based on a gross income of ₹{inc['gross_total_income']:,.0f}, "
        f"{comp['recommended_regime']} yields the lowest tax at "
        f"₹{min(old_r['total_tax'], new_r['total_tax']):,.0f} "
        f"(effective tax rate {min(old_r['effective_tax_rate'], new_r['effective_tax_rate'])}%)."
    )

    return {
        "source": "deterministic",
        "model": "Rule-Based Tax Engine (Configure GROQ_API_KEY for Llama 3.3 AI)",
        "summary": summary,
        "insights": insights,
    }


def generate_tax_insights(
    calculation_result: dict[str, Any],
    optimization_result: dict[str, Any],
    api_key: str,
    model: str = "llama-3.3-70b-versatile",
) -> dict[str, Any]:
    """Generate personalized tax insights using Groq Llama 3.3 with fallback."""
    if not _is_valid_api_key(api_key):
        return _deterministic_insights(calculation_result, optimization_result)

    context = _build_context_summary(calculation_result, optimization_result)
    prompt = (
        "You are an expert Indian Chartered Accountant and Tax Planner for FY 2025-26.\n"
        "Analyze the taxpayer's calculation below and return valid JSON with keys:\n"
        '- "summary": a concise 2-sentence executive summary.\n'
        '- "insights": an array of 4 actionable, specific bullet points citing exact ₹ figures from the data.\n\n'
        f"Taxpayer Data:\n{context}"
    )

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "Respond only with valid JSON."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=500,
        )
        raw = response.choices[0].message.content or ""
        # Strip markdown fences if present
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        parsed = json.loads(cleaned)
        if isinstance(parsed.get("insights"), list) and parsed.get("summary"):
            return {
                "source": "groq",
                "model": model,
                "summary": str(parsed["summary"]),
                "insights": [str(item) for item in parsed["insights"][:5]],
            }
    except Exception as exc:
        logger.warning("Groq insights generation failed, falling back to deterministic: %s", exc)

    return _deterministic_insights(calculation_result, optimization_result)


def _deterministic_chat_reply(
    user_message: str, latest_calculation: Optional[dict[str, Any]]
) -> str:
    """Provide a helpful context-aware reply when Groq API is unavailable."""
    msg = user_message.lower()

    if latest_calculation:
        comp = latest_calculation["comparison"]
        old_r = latest_calculation["old_regime"]
        new_r = latest_calculation["new_regime"]
        inc = latest_calculation["income_summary"]

        if any(k in msg for k in ("which regime", "old or new", "better", "recommend", "compare")):
            return (
                f"For your FY 2025-26 gross income of ₹{inc['gross_total_income']:,.0f}, the "
                f"**{comp['recommended_regime']}** is better. Old Regime tax is ₹{old_r['total_tax']:,.0f} "
                f"and New Regime tax is ₹{new_r['total_tax']:,.0f}, saving you **₹{comp['savings']:,.0f}**."
            )
        if any(k in msg for k in ("80c", "80d", "nps", "deduction", "save tax", "saving")):
            return (
                "Under the Old Regime, you can claim up to ₹1,50,000 u/s 80C (PPF, ELSS, EPF, LIC), "
                "₹50,000 u/s 80CCD(1B) for NPS, and ₹25,000–₹50,000 u/s 80D for health insurance. "
                "Under the New Regime (FY 2025-26), salaried taxpayers get a ₹75,000 standard deduction, "
                "full Section 87A rebate up to ₹12,00,000 taxable income, and Employer NPS u/s 80CCD(2) up to 14%."
            )
        if any(k in msg for k in ("slab", "rate", "cess", "87a", "rebate")):
            return (
                "For FY 2025-26 New Regime: 0–4L (0%), 4–8L (5%), 8–12L (10%), 12–16L (15%), "
                "16–20L (20%), 20–24L (25%), >24L (30%), plus 4% Health & Education Cess. "
                f"Your effective tax rate is {new_r['effective_tax_rate']}% (New) vs {old_r['effective_tax_rate']}% (Old)."
            )
        return (
            f"Based on your latest calculation (Gross Income ₹{inc['gross_total_income']:,.0f}), "
            f"**{comp['recommended_regime']}** saves you ₹{comp['savings']:,.0f}. "
            "Ask me about regime comparison, Section 80C/80D/NPS deductions, or FY 2025-26 tax slabs. "
            "(Tip: Set `GROQ_API_KEY` in `.env` to enable full Llama 3.3 conversational AI.)"
        )

    return (
        "Run a tax calculation on the dashboard first so I can give personalized advice based on your "
        "income and deductions! Meanwhile, feel free to ask about FY 2025-26 Old vs New Regime slabs, "
        "Section 80C, 80D, HRA, or NPS deductions."
    )


def chat_with_tax_advisor(
    user_message: str,
    chat_history: list[dict[str, Any]],
    latest_calculation: Optional[dict[str, Any]],
    optimization_result: Optional[dict[str, Any]],
    api_key: str,
    model: str = "llama-3.3-70b-versatile",
) -> dict[str, Any]:
    """Answer user tax questions using Groq Llama 3.3 with calculation context."""
    if not _is_valid_api_key(api_key):
        return {
            "source": "deterministic",
            "model": "Built-in Tax Assistant",
            "reply": _deterministic_chat_reply(user_message, latest_calculation),
        }

    context = _build_context_summary(latest_calculation, optimization_result)
    system_prompt = (
        "You are Tax Saving Assistant, a helpful, accurate Indian Income Tax advisor for FY 2025-26 (AY 2026-27). "
        "Use the taxpayer's calculation context below to give clear, practical, personalized answers in ₹. "
        "Keep answers concise, structured, and easy to understand. Add a brief note that this is educational guidance.\n\n"
        f"Taxpayer Calculation Context:\n{context}"
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for item in chat_history[-8:]:
        role = "assistant" if item["role"] == "assistant" else "user"
        messages.append({"role": role, "content": item["message"]})
    messages.append({"role": "user", "content": user_message})

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.4,
            max_tokens=600,
        )
        reply = (response.choices[0].message.content or "").strip()
        if reply:
            return {"source": "groq", "model": model, "reply": reply}
    except Exception as exc:
        logger.warning("Groq chat failed, falling back to deterministic reply: %s", exc)

    return {
        "source": "deterministic",
        "model": "Built-in Tax Assistant",
        "reply": _deterministic_chat_reply(user_message, latest_calculation),
    }
