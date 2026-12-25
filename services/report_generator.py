"""Downloadable Financial & Tax Summary Report Generator."""

import html
from datetime import datetime, timezone
from typing import Any


def generate_html_report(user: dict[str, Any], calc_record: dict[str, Any]) -> str:
    """Generate a self-contained, print/PDF-ready HTML tax summary report."""
    res = calc_record["result_payload"]
    inc = res["income_summary"]
    old_r = res["old_regime"]
    new_r = res["new_regime"]
    comp = res["comparison"]
    opt = res.get("optimization", {})
    generated_at = datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC")

    opp_rows = ""
    for opp in opt.get("opportunities", []):
        opp_rows += (
            f"<tr>"
            f"<td>{html.escape(opp['section'])}</td>"
            f"<td>{html.escape(opp['regime_applicability'])}</td>"
            f"<td>₹{opp['unused_limit']:,.0f}</td>"
            f"<td><strong>₹{opp['potential_tax_saving']:,.0f}</strong></td>"
            f"<td>{html.escape(opp['instruments'])}</td>"
            f"</tr>"
        )
    if not opp_rows:
        opp_rows = '<tr><td colspan="5">All major statutory deduction limits are utilised.</td></tr>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Tax Summary Report - {html.escape(user['full_name'])}</title>
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #1e293b; margin: 36px; line-height: 1.5; }}
    .header {{ display: flex; justify-content: space-between; border-bottom: 2px solid #2563eb; padding-bottom: 14px; margin-bottom: 24px; }}
    h1 {{ margin: 0; font-size: 22px; color: #0f172a; }}
    .meta {{ text-align: right; font-size: 12px; color: #475569; }}
    .banner {{ background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 8px; padding: 14px 18px; margin-bottom: 24px; }}
    .banner strong {{ color: #1d4ed8; font-size: 16px; }}
    h2 {{ font-size: 16px; color: #0f172a; margin-top: 24px; border-left: 4px solid #2563eb; padding-left: 10px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 8px 10px; text-align: left; }}
    th {{ background: #f8fafc; font-weight: 600; }}
    .footer {{ margin-top: 32px; font-size: 11px; color: #64748b; border-top: 1px solid #e2e8f0; padding-top: 10px; }}
    @media print {{ body {{ margin: 16px; }} }}
  </style>
</head>
<body>
  <div class="header">
    <div>
      <h1>Tax Saving Assistant — Summary Report</h1>
      <div>{html.escape(res.get('financial_year', 'FY 2025-26'))} | Taxpayer: {html.escape(user['full_name'])}</div>
    </div>
    <div class="meta">
      <div>Email: {html.escape(user['email'])}</div>
      <div>Generated: {generated_at}</div>
    </div>
  </div>

  <div class="banner">
    <strong>Recommended Regime: {html.escape(comp['recommended_regime'])}</strong><br/>
    Estimated Tax Savings: <strong>₹{comp['savings']:,.2f}</strong> |
    Old Regime Tax: ₹{old_r['total_tax']:,.2f} | New Regime Tax: ₹{new_r['total_tax']:,.2f}
  </div>

  <h2>1. Income Summary</h2>
  <table>
    <tr><th>Income Source</th><th>Amount (₹)</th></tr>
    <tr><td>Salary Income</td><td>₹{inc['salary_income']:,.2f}</td></tr>
    <tr><td>Business / Freelance Income</td><td>₹{inc['business_income']:,.2f}</td></tr>
    <tr><td>Rental / House Property Income</td><td>₹{inc['rental_income']:,.2f}</td></tr>
    <tr><td>Capital Gains</td><td>₹{inc['capital_gains']:,.2f}</td></tr>
    <tr><td>Other Income (Interest, Dividends)</td><td>₹{inc['other_income']:,.2f}</td></tr>
    <tr><th>Gross Total Income</th><th>₹{inc['gross_total_income']:,.2f}</th></tr>
  </table>

  <h2>2. Regime-Wise Tax Comparison</h2>
  <table>
    <tr><th>Component</th><th>Old Tax Regime</th><th>New Tax Regime</th></tr>
    <tr><td>Gross Total Income</td><td>₹{old_r['gross_income']:,.2f}</td><td>₹{new_r['gross_income']:,.2f}</td></tr>
    <tr><td>Total Eligible Deductions</td><td>₹{old_r['total_deductions']:,.2f}</td><td>₹{new_r['total_deductions']:,.2f}</td></tr>
    <tr><td>Net Taxable Income</td><td>₹{old_r['taxable_income']:,.2f}</td><td>₹{new_r['taxable_income']:,.2f}</td></tr>
    <tr><td>Income Tax on Slabs</td><td>₹{old_r['slab_tax']:,.2f}</td><td>₹{new_r['slab_tax']:,.2f}</td></tr>
    <tr><td>Section 87A Rebate / Marginal Relief</td><td>₹{old_r['rebate_87a']:,.2f}</td><td>₹{new_r['rebate_87a']:,.2f}</td></tr>
    <tr><td>Surcharge</td><td>₹{old_r['surcharge']:,.2f}</td><td>₹{new_r['surcharge']:,.2f}</td></tr>
    <tr><td>Health &amp; Education Cess (4%)</td><td>₹{old_r['cess']:,.2f}</td><td>₹{new_r['cess']:,.2f}</td></tr>
    <tr><th>Total Tax Payable</th><th>₹{old_r['total_tax']:,.2f}</th><th>₹{new_r['total_tax']:,.2f}</th></tr>
    <tr><td>Effective Tax Rate</td><td>{old_r['effective_tax_rate']}%</td><td>{new_r['effective_tax_rate']}%</td></tr>
  </table>

  <h2>3. Tax Deduction Optimisation Opportunities</h2>
  <table>
    <tr><th>Section</th><th>Regime</th><th>Unused Limit</th><th>Est. Tax Saving</th><th>Recommended Instruments</th></tr>
    {opp_rows}
  </table>

  <div class="footer">
    Generated by Tax Saving Assistant (AI-Powered Tax Planning &amp; Optimisation System).
    This report is for educational and tax planning purposes. Please verify final filings with a qualified Chartered Accountant.
  </div>
</body>
</html>"""


def generate_text_report(user: dict[str, Any], calc_record: dict[str, Any]) -> str:
    """Generate a plain-text downloadable tax summary report."""
    res = calc_record["result_payload"]
    inc = res["income_summary"]
    old_r = res["old_regime"]
    new_r = res["new_regime"]
    comp = res["comparison"]
    opt = res.get("optimization", {})

    lines = [
        "=" * 64,
        "TAX SAVING ASSISTANT — INCOME TAX SUMMARY REPORT",
        f"Financial Year : {res.get('financial_year', 'FY 2025-26')}",
        f"Taxpayer       : {user['full_name']} ({user['email']})",
        "=" * 64,
        f"Gross Total Income : INR {inc['gross_total_income']:,.2f}",
        f"Old Regime Tax     : INR {old_r['total_tax']:,.2f} (Taxable: INR {old_r['taxable_income']:,.2f})",
        f"New Regime Tax     : INR {new_r['total_tax']:,.2f} (Taxable: INR {new_r['taxable_income']:,.2f})",
        f"Recommended Regime : {comp['recommended_regime']} (Saves INR {comp['savings']:,.2f})",
        "-" * 64,
        "OPTIMISATION OPPORTUNITIES:",
    ]

    for opp in opt.get("opportunities", []):
        lines.append(
            f"- {opp['section']}: Unused INR {opp['unused_limit']:,.0f} | "
            f"Potential Saving INR {opp['potential_tax_saving']:,.0f}"
        )
    if not opt.get("opportunities"):
        lines.append("- All major statutory deduction limits are utilised.")

    lines.append("=" * 64)
    return "\n".join(lines)
