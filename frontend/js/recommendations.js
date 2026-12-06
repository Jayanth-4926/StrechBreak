/**
 * recommendations.js - Displays and filters ML-classified long weekend recommendation cards.
 */

let allRecommendations = [];

function renderRecommendationCards() {
  const tierFilter = document.getElementById("filterTier").value;
  const durationFilter = document.getElementById("filterDuration").value;
  const searchQuery = document.getElementById("filterSearch").value.trim().toLowerCase();
  const zeroLeaveOnly = document.getElementById("filterZeroLeave").checked;

  const filtered = allRecommendations.filter((rec) => {
    if (tierFilter !== "all" && rec.ml_recommendation !== tierFilter) return false;
    if (durationFilter === "3" && rec.total_days !== 3) return false;
    if (durationFilter === "4" && rec.total_days !== 4) return false;
    if (durationFilter === "5+" && rec.total_days < 5) return false;
    if (zeroLeaveOnly && rec.leave_days_required !== 0) return false;

    if (searchQuery) {
      const haystack = [
        rec.month_name || "",
        rec.start_date || "",
        ...(rec.festival_names || []),
      ]
        .join(" ")
        .toLowerCase();
      if (!haystack.includes(searchQuery)) return false;
    }

    return true;
  });

  document.getElementById("recCountText").textContent =
    `Showing ${filtered.length} of ${allRecommendations.length} opportunities`;

  const grid = document.getElementById("recommendationsGrid");
  grid.innerHTML = "";

  if (filtered.length === 0) {
    grid.innerHTML = `
      <div class="col-12">
        <div class="card p-4 text-center text-muted">
          No long weekend opportunities match your selected filters.
        </div>
      </div>
    `;
    return;
  }

  filtered.forEach((rec) => {
    const festivalsText =
      rec.festival_names && rec.festival_names.length > 0
        ? rec.festival_names.join(", ")
        : "Weekend + Leave Combination";

    const leaveDatesText =
      rec.leave_days_required === 0
        ? "None (Natural consecutive break)"
        : rec.leave_dates.map(formatDateReadable).join(", ");

    const confidencePct =
      rec.ml_confidence != null ? `${Math.round(rec.ml_confidence * 100)}%` : "-";

    const col = document.createElement("div");
    col.className = "col-md-6 col-lg-4";
    col.innerHTML = `
      <div class="card p-3 h-100 d-flex flex-column justify-content-between">
        <div>
          <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
            <span class="badge text-bg-primary">${rec.total_days} Consecutive Days</span>
            <span class="badge ${getTierBadgeClass(rec.ml_recommendation)}">
              ${rec.ml_recommendation}
            </span>
          </div>

          <h2 class="h6 fw-bold mb-1">
            ${formatDateReadable(rec.start_date)} &ndash; ${formatDateReadable(rec.end_date)}
          </h2>
          <div class="small text-muted mb-3">
            Starts ${rec.start_day_of_week} (${rec.month_name})
          </div>

          <div class="small mb-2">
            <strong>Festival:</strong> ${festivalsText}
          </div>
          <div class="small mb-2">
            <strong>Additional Leave Required:</strong>
            <span class="fw-semibold ${rec.leave_days_required === 0 ? "text-success" : "text-danger"}">
              ${rec.leave_days_required} day(s)
            </span>
          </div>
          <div class="small text-muted">
            <strong>Leave Date(s):</strong> ${leaveDatesText}
          </div>
        </div>

        <div class="border-top pt-2 mt-3 d-flex justify-content-between small text-secondary">
          <span>Efficiency: <strong>${rec.efficiency_score}</strong></span>
          <span>ML Confidence: <strong>${confidencePct}</strong></span>
        </div>
      </div>
    `;
    grid.appendChild(col);
  });
}

async function loadMlSummaryStrip() {
  try {
    const info = await HolidayAPI.getModelInfo();
    const metrics = info.metrics || {};
    const importances = metrics.feature_importances || {};
    const topFeatures = Object.entries(importances)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 3)
      .map(([name, val]) => `${name} (${Math.round(val * 100)}%)`)
      .join(", ");

    document.getElementById("mlAlgoName").textContent = info.algorithm || "RandomForestClassifier";
    document.getElementById("mlAccuracyText").textContent =
      metrics.accuracy != null ? `${(metrics.accuracy * 100).toFixed(1)}%` : "-";
    document.getElementById("mlTopFeatures").textContent = topFeatures
      ? `Top features: ${topFeatures}`
      : "";
    document.getElementById("mlInfoCard").classList.remove("d-none");
  } catch {
    // Optional strip stays hidden if backend is offline.
  }
}

async function initRecommendationsPage() {
  const alertBox = document.getElementById("recAlert");
  try {
    const plan = await ensurePlanLoaded();
    const req = plan.request_summary || {};
    allRecommendations = plan.recommendations || [];

    document.getElementById("recSubtitle").textContent =
      `${req.state || "-"} (${req.year || "-"}) | Max extra leaves: ${req.max_leave_days ?? "-"} | Leave balance: ${req.available_leave_balance ?? "-"}`;

    if (plan._isMockFallback) {
      alertBox.className = "alert alert-warning";
      alertBox.textContent =
        "Flask backend is offline. Showing temporary mock recommendation cards.";
      alertBox.classList.remove("d-none");
    } else if (plan.festival_notice) {
      alertBox.className = "alert alert-info";
      alertBox.textContent = plan.festival_notice;
      alertBox.classList.remove("d-none");
    }

    renderRecommendationCards();
    loadMlSummaryStrip();
  } catch (error) {
    alertBox.className = "alert alert-danger";
    alertBox.textContent = `Could not load recommendations: ${error.message}`;
    alertBox.classList.remove("d-none");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  initRecommendationsPage();

  ["filterTier", "filterDuration", "filterZeroLeave"].forEach((id) => {
    document.getElementById(id).addEventListener("change", renderRecommendationCards);
  });
  document.getElementById("filterSearch").addEventListener("input", renderRecommendationCards);
});
