/**
 * app.js - Shared state management, backend status badge, and Dashboard rendering.
 */

const STORAGE_PLAN_KEY = "smart_holiday_planner_latest_plan";
const STORAGE_SETTINGS_KEY = "smart_holiday_planner_settings";

const DEFAULT_SETTINGS = {
  year: 2027,
  state: "Karnataka",
  weekly_holidays: ["Sunday"],
  saturday_rule: "even",
  custom_saturdays: [],
  max_leave_days: 2,
  min_break_days: 3,
  available_leave_balance: 10,
  include_all_restricted: false,
  include_local_holidays: false,
  additional_holidays: [],
};

function getSavedSettings() {
  try {
    const raw = localStorage.getItem(STORAGE_SETTINGS_KEY);
    return raw ? { ...DEFAULT_SETTINGS, ...JSON.parse(raw) } : { ...DEFAULT_SETTINGS };
  } catch {
    return { ...DEFAULT_SETTINGS };
  }
}

function saveSettings(settings) {
  localStorage.setItem(STORAGE_SETTINGS_KEY, JSON.stringify(settings));
}

function getCachedPlan() {
  try {
    const raw = sessionStorage.getItem(STORAGE_PLAN_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function saveCachedPlan(plan) {
  sessionStorage.setItem(STORAGE_PLAN_KEY, JSON.stringify(plan));
}

function getTierBadgeClass(tier) {
  if (tier === "Highly Recommended") return "badge-highly";
  if (tier === "Moderately Recommended") return "badge-moderately";
  return "badge-less";
}

function formatDateReadable(isoDate) {
  if (!isoDate) return "";
  const [y, m, d] = isoDate.split("-").map(Number);
  const dt = new Date(y, m - 1, d);
  return dt.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

/** Update the navbar backend status pill on every page. */
async function updateBackendStatusBadge() {
  const badge = document.getElementById("backendStatusBadge");
  if (!badge) return;

  const health = await HolidayAPI.checkHealth();
  if (health.online) {
    badge.className = "badge rounded-pill text-bg-success";
    badge.textContent = "Backend Connected";
  } else {
    badge.className = "badge rounded-pill text-bg-warning";
    badge.textContent = "Backend Offline (Mock Mode)";
  }
}

/** Load an existing plan from sessionStorage or request the default plan from backend. */
async function ensurePlanLoaded() {
  const cached = getCachedPlan();
  if (cached) return cached;

  const settings = getSavedSettings();
  const plan = await HolidayAPI.generatePlan(settings);
  saveCachedPlan(plan);
  return plan;
}

/** Render Dashboard KPIs, break distribution, and top recommendations. */
async function initDashboard() {
  const alertBox = document.getElementById("dashboardAlert");
  const loadingEl = document.getElementById("dashboardLoading");
  const contentEl = document.getElementById("dashboardContent");

  try {
    const plan = await ensurePlanLoaded();
    const stats = plan.statistics || {};
    const req = plan.request_summary || {};
    const summary = plan.recommendation_summary || {};
    const recs = plan.recommendations || [];

    if (plan._isMockFallback && alertBox) {
      alertBox.className = "alert alert-warning";
      alertBox.textContent =
        "Flask backend is not running on http://127.0.0.1:5000. Showing temporary mock sample data.";
      alertBox.classList.remove("d-none");
    } else if (plan.festival_notice && alertBox) {
      alertBox.className = "alert alert-info";
      alertBox.textContent = plan.festival_notice;
      alertBox.classList.remove("d-none");
    }

    // Header context
    document.getElementById("dashSelectedYear").textContent = req.year || stats.year || "-";
    document.getElementById("dashSelectedState").textContent = req.state || "-";
    document.getElementById("dashRuleSummary").textContent =
      `Weekly offs: ${(req.weekly_holidays || []).join(", ") || "None"} | Saturday rule: ${req.saturday_rule || "-"}`;

    // KPI Cards
    document.getElementById("kpiTotalHolidays").textContent = stats.total_holidays ?? 0;
    document.getElementById("kpiTotalLongWeekends").textContent = summary.total_opportunities ?? 0;
    document.getElementById("kpiNaturalBreaks").textContent = summary.natural_long_weekends ?? 0;
    document.getElementById("kpiOverlapsPrevented").textContent =
      stats.overlapping_holiday_days ?? 0;

    // Group backend recommendations by break duration category (display-only grouping)
    const threeDayCount = recs.filter((r) => r.total_days === 3).length;
    const fourDayCount = recs.filter((r) => r.total_days === 4).length;
    const fivePlusCount = recs.filter((r) => r.total_days >= 5).length;

    document.getElementById("countThreeDay").textContent = threeDayCount;
    document.getElementById("countFourDay").textContent = fourDayCount;
    document.getElementById("countFivePlus").textContent = fivePlusCount;

    // ML Tier Distribution Bars
    const tiers = summary.tier_counts || {};
    const totalOpps = Math.max(recs.length, 1);
    const highCount = tiers["Highly Recommended"] || 0;
    const modCount = tiers["Moderately Recommended"] || 0;
    const lessCount = tiers["Less Recommended"] || 0;

    document.getElementById("mlHighCount").textContent = highCount;
    document.getElementById("mlModCount").textContent = modCount;
    document.getElementById("mlLessCount").textContent = lessCount;

    document.getElementById("mlHighBar").style.width = `${(highCount / totalOpps) * 100}%`;
    document.getElementById("mlModBar").style.width = `${(modCount / totalOpps) * 100}%`;
    document.getElementById("mlLessBar").style.width = `${(lessCount / totalOpps) * 100}%`;

    // Top 5 Recommended Breaks Preview
    const topContainer = document.getElementById("dashTopRecommendations");
    topContainer.innerHTML = "";
    recs.slice(0, 5).forEach((rec) => {
      const festivalsText =
        rec.festival_names && rec.festival_names.length > 0
          ? rec.festival_names.join(", ")
          : "Weekend + Leave Combination";
      const leaveText =
        rec.leave_days_required === 0
          ? "0 leaves needed"
          : `${rec.leave_days_required} leave(s): ${rec.leave_dates.map(formatDateReadable).join(", ")}`;

      const row = document.createElement("div");
      row.className = "list-group-item d-flex justify-content-between align-items-start gap-3 py-3";
      row.innerHTML = `
        <div>
          <div class="fw-semibold">
            ${formatDateReadable(rec.start_date)} – ${formatDateReadable(rec.end_date)}
            <span class="badge text-bg-primary ms-2">${rec.total_days} Days</span>
          </div>
          <div class="small text-muted mt-1">${festivalsText}</div>
          <div class="small text-secondary mt-1">Leave plan: ${leaveText}</div>
        </div>
        <span class="badge ${getTierBadgeClass(rec.ml_recommendation)} px-3 py-2">
          ${rec.ml_recommendation}
        </span>
      `;
      topContainer.appendChild(row);
    });

    if (loadingEl) loadingEl.classList.add("d-none");
    if (contentEl) contentEl.classList.remove("d-none");
  } catch (error) {
    if (loadingEl) loadingEl.classList.add("d-none");
    if (alertBox) {
      alertBox.className = "alert alert-danger";
      alertBox.textContent = `Could not load dashboard data: ${error.message}`;
      alertBox.classList.remove("d-none");
    }
  }
}

document.addEventListener("DOMContentLoaded", () => {
  updateBackendStatusBadge();
  if (document.body.dataset.page === "dashboard") {
    initDashboard();
  }
  if (document.body.dataset.page === "festivals") {
    initFestivalsPage();
  }
});

// ============================================================================
// FESTIVAL LIST PAGE HANDLER (pages/festivals.html)
// ============================================================================
let loadedFestivalsList = [];

function getFestivalTypeBadge(holidayType) {
  if (holidayType === "general") return `<span class="badge text-bg-success">general</span>`;
  if (holidayType === "restricted") {
    return `<span class="badge text-bg-warning">restricted</span>`;
  }
  if (holidayType === "local") return `<span class="badge text-bg-info">local</span>`;
  if (holidayType === "coinciding_observance") {
    return `<span class="badge text-bg-secondary">coinciding off</span>`;
  }
  return `<span class="badge text-bg-primary">${holidayType}</span>`;
}

function renderFestivalsTable() {
  const typeFilter = document.getElementById("festFilterType").value;
  const searchQuery = document.getElementById("festSearchInput").value.trim().toLowerCase();
  const tbody = document.getElementById("festivalsTableBody");
  if (!tbody) return;

  const filtered = loadedFestivalsList.filter((item) => {
    if (typeFilter && item.holiday_type !== typeFilter) return false;
    if (searchQuery && !item.festival_name.toLowerCase().includes(searchQuery)) return false;
    return true;
  });

  document.getElementById("festCountText").textContent = `${filtered.length} entries`;
  tbody.innerHTML = "";

  if (filtered.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="6" class="text-center text-muted py-4">
          No festivals match the selected filters.
        </td>
      </tr>
    `;
    return;
  }

  filtered.forEach((fest, index) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>
        <div class="fw-semibold">${fest.festival_name}</div>
        <div class="text-muted" style="font-size: 0.75rem">${fest.notes || fest.source || ""}</div>
      </td>
      <td class="text-nowrap">${formatDateReadable(fest.date)}</td>
      <td>${fest.state}</td>
      <td>${getFestivalTypeBadge(fest.holiday_type)}</td>
      <td><span class="badge text-bg-light border">${fest.verification_status}</span></td>
      <td class="text-end">
        <button type="button" class="btn btn-sm btn-outline-primary edit-fest-btn" data-index="${index}">
          Edit
        </button>
      </td>
    `;
    tbody.appendChild(tr);
  });

  tbody.querySelectorAll(".edit-fest-btn").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      const idx = Number(e.currentTarget.dataset.index);
      const fest = filtered[idx];
      if (!fest) return;
      document.getElementById("festFormTitle").textContent = "Edit Festival";
      document.getElementById("festFormName").value = fest.festival_name;
      document.getElementById("festFormDate").value = fest.date;
      document.getElementById("festFormState").value = fest.state;
      document.getElementById("festFormType").value =
        fest.holiday_type === "coinciding_observance" ? "general" : fest.holiday_type;
      document.getElementById("festFormStatus").value = fest.verification_status;
      document.getElementById("festFormNotes").value = fest.notes || "";
      document.getElementById("festFormName").focus();
    });
  });
}

async function fetchAndRenderFestivals(populateStates = false) {
  const alertBox = document.getElementById("festivalsAlert");
  const year = document.getElementById("festFilterYear").value;
  const state = document.getElementById("festFilterState").value;

  try {
    const data = await HolidayAPI.getFestivals(year, state);
    loadedFestivalsList = data.festivals || [];

    if (data._isMockFallback) {
      alertBox.className = "alert alert-warning";
      alertBox.textContent =
        "Flask backend is offline. Showing temporary mock festivals (saving is disabled offline).";
      alertBox.classList.remove("d-none");
    } else if (data.festival_notice) {
      alertBox.className = "alert alert-info";
      alertBox.textContent = data.festival_notice;
      alertBox.classList.remove("d-none");
    } else {
      alertBox.classList.add("d-none");
    }

    if (populateStates && data.states) {
      const stateSelect = document.getElementById("festFilterState");
      const current = stateSelect.value;
      stateSelect.innerHTML = `<option value="">All Regions</option>`;
      data.states.forEach((st) => {
        const opt = document.createElement("option");
        opt.value = st;
        opt.textContent = st;
        if (st === current) opt.selected = true;
        stateSelect.appendChild(opt);
      });
    }

    renderFestivalsTable();
  } catch (error) {
    alertBox.className = "alert alert-danger";
    alertBox.textContent = `Could not load festivals: ${error.message}`;
    alertBox.classList.remove("d-none");
  }
}

function initFestivalsPage() {
  fetchAndRenderFestivals(true);

  document.getElementById("festFilterYear").addEventListener("change", () => {
    fetchAndRenderFestivals(false);
  });
  document.getElementById("festFilterState").addEventListener("change", () => {
    fetchAndRenderFestivals(false);
  });
  document.getElementById("festFilterType").addEventListener("change", renderFestivalsTable);
  document.getElementById("festSearchInput").addEventListener("input", renderFestivalsTable);

  document.getElementById("festFormClearBtn").addEventListener("click", () => {
    document.getElementById("festFormTitle").textContent = "Add / Edit Festival";
    document.getElementById("festivalEditForm").reset();
    document.getElementById("festFormState").value = "Karnataka";
  });

  document.getElementById("festivalEditForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const alertBox = document.getElementById("festivalsAlert");
    const submitBtn = document.getElementById("festFormSubmitBtn");
    submitBtn.disabled = true;

    try {
      const payload = {
        festival_name: document.getElementById("festFormName").value.trim(),
        date: document.getElementById("festFormDate").value,
        state: document.getElementById("festFormState").value.trim(),
        holiday_type: document.getElementById("festFormType").value,
        verification_status: document.getElementById("festFormStatus").value,
        notes: document.getElementById("festFormNotes").value.trim(),
      };

      const res = await HolidayAPI.saveFestival(payload);
      // Clear cached plan so Dashboard/Calendar/Recommendations pick up the updated festival.
      sessionStorage.removeItem(STORAGE_PLAN_KEY);

      alertBox.className = "alert alert-success";
      alertBox.textContent = `Saved "${res.festival.festival_name}" (${res.festival.date}) for ${res.festival.state}.`;
      alertBox.classList.remove("d-none");

      document.getElementById("festFormTitle").textContent = "Add / Edit Festival";
      await fetchAndRenderFestivals(true);
    } catch (error) {
      alertBox.className = "alert alert-danger";
      alertBox.textContent = `Could not save festival: ${error.message}`;
      alertBox.classList.remove("d-none");
    } finally {
      submitBtn.disabled = false;
    }
  });
}
