/**
 * settings.js - Handles Holiday Settings form inputs, custom holidays, and API submission.
 */

const WEEKDAYS = [
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
];

let additionalHolidays = [];

function showSettingsAlert(message, type = "info") {
  const alertBox = document.getElementById("settingsAlert");
  if (!alertBox) return;
  alertBox.className = `alert alert-${type}`;
  alertBox.innerHTML = message;
  alertBox.classList.remove("d-none");
}

function renderWeekdayCheckboxes(selectedDays) {
  const container = document.getElementById("weeklyHolidaysGroup");
  if (!container) return;
  const selectedSet = new Set(selectedDays || []);

  container.innerHTML = "";
  WEEKDAYS.forEach((day) => {
    const id = `weekday_${day}`;
    const wrapper = document.createElement("div");
    wrapper.className = "form-check form-check-inline me-2";
    wrapper.innerHTML = `
      <input
        class="form-check-input weekly-day-cb"
        type="checkbox"
        id="${id}"
        value="${day}"
        ${selectedSet.has(day) ? "checked" : ""}
      />
      <label class="form-check-label" for="${id}">${day.slice(0, 3)}</label>
    `;
    container.appendChild(wrapper);
  });
}

function toggleCustomSaturdaysVisibility() {
  const rule = document.getElementById("inputSaturdayRule").value;
  const box = document.getElementById("customSaturdaysBox");
  if (rule === "custom") {
    box.classList.remove("d-none");
  } else {
    box.classList.add("d-none");
  }
}

function renderCustomHolidaysList() {
  const list = document.getElementById("customHolidaysList");
  if (!list) return;
  list.innerHTML = "";

  if (additionalHolidays.length === 0) {
    list.innerHTML = `<li class="list-group-item text-muted px-0">No custom holidays added.</li>`;
    return;
  }

  additionalHolidays.forEach((item, index) => {
    const li = document.createElement("li");
    li.className =
      "list-group-item d-flex justify-content-between align-items-center px-0 py-2";
    li.innerHTML = `
      <span><strong>${item.name}</strong> &mdash; ${item.date}</span>
      <button type="button" class="btn btn-sm btn-outline-danger remove-custom-btn" data-index="${index}">
        Remove
      </button>
    `;
    list.appendChild(li);
  });

  list.querySelectorAll(".remove-custom-btn").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      const idx = Number(e.currentTarget.dataset.index);
      additionalHolidays.splice(idx, 1);
      renderCustomHolidaysList();
    });
  });
}

async function populateStatesDropdown(selectedState) {
  const select = document.getElementById("inputState");
  if (!select) return;

  try {
    const data = await HolidayAPI.getFestivals();
    const states = data.states && data.states.length > 0 ? data.states : ["Karnataka"];
    select.innerHTML = "";
    states.forEach((stateName) => {
      const option = document.createElement("option");
      option.value = stateName;
      option.textContent = stateName;
      if (stateName === selectedState) option.selected = true;
      select.appendChild(option);
    });
  } catch {
    select.innerHTML = `<option value="Karnataka">Karnataka</option>`;
  }
}

function applySettingsToForm(settings) {
  document.getElementById("inputYear").value = settings.year;
  document.getElementById("inputSaturdayRule").value = settings.saturday_rule;
  document.getElementById("inputMaxLeave").value = settings.max_leave_days;
  document.getElementById("inputMinBreak").value = settings.min_break_days;
  document.getElementById("inputLeaveBalance").value = settings.available_leave_balance;
  document.getElementById("inputIncludeRestricted").checked = Boolean(
    settings.include_all_restricted
  );
  document.getElementById("inputIncludeLocal").checked = Boolean(
    settings.include_local_holidays
  );

  renderWeekdayCheckboxes(settings.weekly_holidays);

  const customSet = new Set((settings.custom_saturdays || []).map(Number));
  document.querySelectorAll(".custom-sat-cb").forEach((cb) => {
    cb.checked = customSet.has(Number(cb.value));
  });

  additionalHolidays = [...(settings.additional_holidays || [])];
  renderCustomHolidaysList();
  toggleCustomSaturdaysVisibility();
}

function collectPayloadFromForm() {
  const weeklyHolidays = Array.from(document.querySelectorAll(".weekly-day-cb:checked")).map(
    (cb) => cb.value
  );
  const saturdayRule = document.getElementById("inputSaturdayRule").value;
  const customSaturdays =
    saturdayRule === "custom"
      ? Array.from(document.querySelectorAll(".custom-sat-cb:checked")).map((cb) =>
          Number(cb.value)
        )
      : [];

  return {
    year: Number(document.getElementById("inputYear").value),
    state: document.getElementById("inputState").value,
    weekly_holidays: weeklyHolidays,
    saturday_rule: saturdayRule,
    custom_saturdays: customSaturdays,
    max_leave_days: Number(document.getElementById("inputMaxLeave").value),
    min_break_days: Number(document.getElementById("inputMinBreak").value),
    available_leave_balance: Number(document.getElementById("inputLeaveBalance").value),
    include_all_restricted: document.getElementById("inputIncludeRestricted").checked,
    include_local_holidays: document.getElementById("inputIncludeLocal").checked,
    additional_holidays: [...additionalHolidays],
  };
}

document.addEventListener("DOMContentLoaded", async () => {
  const saved = getSavedSettings();
  applySettingsToForm(saved);
  await populateStatesDropdown(saved.state);

  document
    .getElementById("inputSaturdayRule")
    .addEventListener("change", toggleCustomSaturdaysVisibility);

  document.getElementById("addCustomHolidayBtn").addEventListener("click", () => {
    const nameInput = document.getElementById("customHolidayName");
    const dateInput = document.getElementById("customHolidayDate");
    const name = nameInput.value.trim();
    const dateVal = dateInput.value;

    if (!name || !dateVal) {
      showSettingsAlert("Please enter both a custom holiday name and date.", "warning");
      return;
    }

    additionalHolidays.push({ name, date: dateVal });
    nameInput.value = "";
    dateInput.value = "";
    renderCustomHolidaysList();
  });

  document.getElementById("resetDefaultsBtn").addEventListener("click", async () => {
    applySettingsToForm(DEFAULT_SETTINGS);
    await populateStatesDropdown(DEFAULT_SETTINGS.state);
    showSettingsAlert("Form reset to default Karnataka 2027 settings.", "secondary");
  });

  document.getElementById("settingsForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const submitBtn = document.getElementById("submitPlanBtn");
    submitBtn.disabled = true;
    submitBtn.textContent = "Calculating...";

    try {
      const payload = collectPayloadFromForm();
      if (payload.saturday_rule === "custom" && payload.custom_saturdays.length === 0) {
        throw new Error("Please select at least one Saturday (1st–5th) for Custom mode.");
      }

      const plan = await HolidayAPI.generatePlan(payload);
      saveSettings(payload);
      saveCachedPlan(plan);

      const noticeHtml = plan.festival_notice
        ? `<div class="mt-2 small text-dark">${plan.festival_notice}</div>`
        : "";

      showSettingsAlert(
        `Plan generated for <strong>${payload.state} (${payload.year})</strong>! ` +
          `Found <strong>${plan.recommendation_summary.total_opportunities}</strong> opportunities. ` +
          `<a href="recommendations.html" class="alert-link ms-2">View Recommendations &rarr;</a> ` +
          `<a href="calendar.html" class="alert-link ms-2">View Calendar &rarr;</a>` +
          noticeHtml,
        plan._isMockFallback ? "warning" : plan.festival_notice ? "info" : "success"
      );
    } catch (error) {
      showSettingsAlert(error.message, "danger");
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = `<i class="bi bi-magic me-1"></i>Generate Long Weekend Plan`;
    }
  });
});
