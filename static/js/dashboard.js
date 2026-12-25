document.addEventListener("DOMContentLoaded", () => {
  const userGreeting = document.getElementById("userGreeting");
  const logoutBtn = document.getElementById("logoutBtn");
  const taxForm = document.getElementById("taxForm");
  const fillSampleBtn = document.getElementById("fillSampleBtn");
  const calcAlert = document.getElementById("calcAlert");
  const resultsSection = document.getElementById("resultsSection");
  const recommendationBanner = document.getElementById("recommendationBanner");
  const oldRegimeCard = document.getElementById("oldRegimeCard");
  const newRegimeCard = document.getElementById("newRegimeCard");
  const optimizationContainer = document.getElementById("optimizationContainer");
  const slabBreakdownContainer = document.getElementById("slabBreakdownContainer");
  const reportActions = document.getElementById("reportActions");
  const aiInsightsContainer = document.getElementById("aiInsightsContainer");
  const aiSourceBadge = document.getElementById("aiSourceBadge");
  const chatMessages = document.getElementById("chatMessages");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const historyContainer = document.getElementById("historyContainer");

  const inr = (num) =>
    "₹" + Number(num || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 });

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function showCalcError(msg) {
    calcAlert.textContent = msg;
    calcAlert.className = "alert alert-error";
  }

  function clearCalcAlert() {
    calcAlert.className = "alert hidden";
  }

  async function loadProfile() {
    const res = await fetch("/api/auth/me");
    const data = await res.json();
    if (!data.authenticated) {
      window.location.href = "/auth";
      return;
    }
    userGreeting.textContent = `${data.user.full_name}`;
    if (data.user.age_group) {
      document.getElementById("age_group").value = data.user.age_group;
    }
  }

  logoutBtn.addEventListener("click", async () => {
    await fetch("/api/auth/logout", { method: "POST" });
    window.location.href = "/auth";
  });

  fillSampleBtn.addEventListener("click", () => {
    const sample = {
      salary_income: 1650000,
      business_income: 0,
      rental_income: 120000,
      capital_gains: 0,
      other_income: 35000,
      sec_80c: 90000,
      sec_80ccd_1b: 20000,
      sec_80ccd_2: 0,
      sec_80d_self: 18000,
      sec_80d_parents: 0,
      sec_24b: 150000,
      sec_80e: 0,
      sec_80g: 0,
      sec_80tta_ttb: 10000,
      hra_exemption: 180000,
    };
    Object.entries(sample).forEach(([key, val]) => {
      const el = document.getElementById(key);
      if (el) el.value = val;
    });
  });

  function renderRegimeCard(el, regimeData, isRecommended) {
    el.className = `card regime-card ${isRecommended ? "recommended" : ""}`;
    el.innerHTML = `
      <div class="card-header">
        <h3>${escapeHtml(regimeData.regime)}</h3>
        ${isRecommended ? '<span class="badge">Recommended</span>' : ""}
      </div>
      <div class="regime-tax">${inr(regimeData.total_tax)}</div>
      <div class="kv-row"><span>Gross Income</span><strong>${inr(regimeData.gross_income)}</strong></div>
      <div class="kv-row"><span>Total Deductions</span><strong>${inr(regimeData.total_deductions)}</strong></div>
      <div class="kv-row"><span>Net Taxable Income</span><strong>${inr(regimeData.taxable_income)}</strong></div>
      <div class="kv-row"><span>Slab Tax</span><strong>${inr(regimeData.slab_tax)}</strong></div>
      <div class="kv-row"><span>87A Rebate / Relief</span><strong>-${inr(regimeData.rebate_87a)}</strong></div>
      <div class="kv-row"><span>4% Health &amp; Edu Cess</span><strong>${inr(regimeData.cess)}</strong></div>
      <div class="kv-row"><span>Effective Tax Rate</span><strong>${regimeData.effective_tax_rate}%</strong></div>
    `;
  }

  function renderSlabTable(regimeData) {
    const rows = (regimeData.slab_breakdown || [])
      .map(
        (s) => `
        <tr>
          <td>${escapeHtml(s.slab)}</td>
          <td>${s.rate_percent}%</td>
          <td>${inr(s.taxable_amount)}</td>
          <td>${inr(s.tax_amount)}</td>
        </tr>`
      )
      .join("");
    return `
      <div>
        <h4>${escapeHtml(regimeData.regime)} Slabs</h4>
        <table class="slab-table">
          <thead><tr><th>Slab</th><th>Rate</th><th>Taxable</th><th>Tax</th></tr></thead>
          <tbody>${rows || '<tr><td colspan="4">Zero taxable income</td></tr>'}</tbody>
        </table>
      </div>
    `;
  }

  function renderCalculationResult(data) {
    resultsSection.classList.remove("hidden");
    const comp = data.comparison;

    recommendationBanner.innerHTML = `
      <strong>Recommended: ${escapeHtml(comp.recommended_regime)}</strong> —
      You save <strong>${inr(comp.savings)}</strong> compared to the
      ${comp.recommended_regime === "New Regime" ? "Old Regime" : "New Regime"} for ${escapeHtml(data.financial_year)}.
    `;

    renderRegimeCard(oldRegimeCard, data.old_regime, comp.recommended_regime === "Old Regime");
    renderRegimeCard(newRegimeCard, data.new_regime, comp.recommended_regime === "New Regime");

    const opt = data.optimization || { opportunities: [] };
    if (opt.opportunities.length === 0) {
      optimizationContainer.innerHTML =
        '<p class="muted">Great job! All major statutory deduction limits are already maximised.</p>';
    } else {
      optimizationContainer.innerHTML = `
        <p class="muted">
          Total unused deduction capacity: <strong>${inr(opt.total_unused_deduction_capacity)}</strong> |
          Max potential additional tax saving: <strong class="text-success">${inr(opt.max_potential_additional_tax_saving)}</strong>
        </p>
        ${opt.opportunities
          .map(
            (o) => `
            <div class="opp-item">
              <div class="opp-top">
                <span>${escapeHtml(o.section)} — ${escapeHtml(o.title)}</span>
                <span class="badge">Save up to ${inr(o.potential_tax_saving)}</span>
              </div>
              <div class="opp-meta">
                Regime: ${escapeHtml(o.regime_applicability)} |
                Unused Limit: <strong>${inr(o.unused_limit)}</strong> (of ${inr(o.statutory_limit)})
              </div>
              <div class="opp-meta">Options: ${escapeHtml(o.instruments)}</div>
            </div>`
          )
          .join("")}
      `;
    }

    slabBreakdownContainer.innerHTML =
      renderSlabTable(data.old_regime) + renderSlabTable(data.new_regime);

    if (data.calculation_id) {
      reportActions.innerHTML = `
        <a href="/api/tax/report/${data.calculation_id}?format=html" class="btn btn-outline btn-sm">Download HTML/PDF Report</a>
        <a href="/api/tax/report/${data.calculation_id}?format=txt" class="btn btn-outline btn-sm">Download TXT</a>
      `;
    }

    const ai = data.ai_insights;
    if (ai) {
      aiSourceBadge.textContent = ai.source === "groq" ? "Groq Llama 3.3" : "Smart Engine";
      aiInsightsContainer.innerHTML = `
        <p><strong>${escapeHtml(ai.summary)}</strong></p>
        <ul>${(ai.insights || []).map((i) => `<li>${escapeHtml(i)}</li>`).join("")}</ul>
      `;
    }
  }

  taxForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearCalcAlert();

    const payload = {
      age_group: document.getElementById("age_group").value,
      parents_senior: document.getElementById("parents_senior").checked,
    };
    const numericFields = [
      "salary_income",
      "business_income",
      "rental_income",
      "capital_gains",
      "other_income",
      "sec_80c",
      "sec_80ccd_1b",
      "sec_80ccd_2",
      "sec_80d_self",
      "sec_80d_parents",
      "sec_24b",
      "sec_80e",
      "sec_80g",
      "sec_80tta_ttb",
      "hra_exemption",
    ];
    numericFields.forEach((f) => {
      payload[f] = Number(document.getElementById(f).value || 0);
    });

    const btn = document.getElementById("calculateBtn");
    btn.disabled = true;
    btn.textContent = "Calculating...";

    try {
      const res = await fetch("/api/tax/calculate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        showCalcError(data.error || "Calculation failed.");
        return;
      }
      renderCalculationResult(data);
      loadHistory();
    } catch {
      showCalcError("Network error while calculating tax.");
    } finally {
      btn.disabled = false;
      btn.textContent = "Calculate & Optimise Tax";
    }
  });

  function appendChatMessage(role, text) {
    const div = document.createElement("div");
    div.className = `chat-msg ${role}`;
    div.textContent = text;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  async function loadChatHistory() {
    const res = await fetch("/api/ai/history");
    if (!res.ok) return;
    const data = await res.json();
    chatMessages.innerHTML = "";
    if (!data.messages || data.messages.length === 0) {
      appendChatMessage(
        "assistant",
        "Hi! I am your FY 2025-26 AI Tax Advisor. Calculate your taxes on the left or ask me anything about Old vs New Regime and deductions."
      );
      return;
    }
    data.messages.forEach((m) => appendChatMessage(m.role, m.message));
  }

  async function sendChatQuestion(question) {
    appendChatMessage("user", question);
    try {
      const res = await fetch("/api/ai/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: question }),
      });
      const data = await res.json();
      if (!res.ok) {
        appendChatMessage("assistant", data.error || "Unable to respond right now.");
        return;
      }
      appendChatMessage("assistant", data.reply);
    } catch {
      appendChatMessage("assistant", "Network error reaching AI advisor.");
    }
  }

  chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const q = chatInput.value.trim();
    if (!q) return;
    chatInput.value = "";
    await sendChatQuestion(q);
  });

  document.querySelectorAll(".chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const q = btn.getAttribute("data-q");
      if (q) sendChatQuestion(q);
    });
  });

  async function loadHistory() {
    const res = await fetch("/api/tax/history");
    if (!res.ok) return;
    const data = await res.json();
    const items = data.history || [];
    if (items.length === 0) {
      historyContainer.textContent = "No saved calculations yet.";
      return;
    }
    historyContainer.innerHTML = items
      .map(
        (h) => `
        <div class="history-item">
          <div><strong>${escapeHtml(h.recommended_regime)}</strong> (Saves ${inr(h.tax_savings)})</div>
          <div class="muted">Income: ${inr(h.gross_income)} | Old: ${inr(h.old_regime_tax)} | New: ${inr(h.new_regime_tax)}</div>
          <div style="margin-top:6px;">
            <a href="/api/tax/report/${h.id}?format=html" class="btn btn-outline btn-sm">Report</a>
          </div>
        </div>`
      )
      .join("");
  }

  loadProfile().then(() => {
    loadChatHistory();
    loadHistory();
  });
});
