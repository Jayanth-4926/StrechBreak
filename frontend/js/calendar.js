/**
 * calendar.js - Renders the 12-month or single-month annual calendar using backend data.
 */

const MONTH_NAMES = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

const SHORT_WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

let calendarState = {
  viewMode: "all", // "all" or "single"
  selectedMonth: 0, // 0..11
  daysByMonth: Array.from({ length: 12 }, () => []),
  recommendedLeaveDates: new Set(),
  streakDates: new Set(),
  dayLookup: new Map(),
};

function buildHighlightSets(recommendations) {
  const leaveDates = new Set();
  const streakDates = new Set();

  (recommendations || []).forEach((rec) => {
    if (rec.ml_recommendation === "Highly Recommended") {
      (rec.leave_dates || []).forEach((d) => leaveDates.add(d));
      (rec.holiday_dates || []).forEach((d) => streakDates.add(d));
      (rec.leave_dates || []).forEach((d) => streakDates.add(d));
    }
  });

  calendarState.recommendedLeaveDates = leaveDates;
  calendarState.streakDates = streakDates;
}

function getDayCssClass(day) {
  const classes = ["calendar-day"];
  const isRecLeave = calendarState.recommendedLeaveDates.has(day.date);
  const isStreak = calendarState.streakDates.has(day.date);

  if (isRecLeave && !day.is_holiday) {
    classes.push("day-leave");
  } else if (day.is_festival) {
    classes.push("day-festival");
  } else if (day.is_weekly_off) {
    classes.push("day-weekly");
  } else if (day.is_restricted_holiday) {
    classes.push("day-restricted");
  }

  if (isStreak) {
    classes.push("day-streak");
  }

  return classes.join(" ");
}

function inspectDay(isoDate) {
  const inspector = document.getElementById("dayInspector");
  const day = calendarState.dayLookup.get(isoDate);
  if (!inspector || !day) return;

  const isRecLeave = calendarState.recommendedLeaveDates.has(day.date) && !day.is_holiday;
  const isStreak = calendarState.streakDates.has(day.date);

  let statusBadge = `<span class="badge text-bg-light border">Working Day</span>`;
  if (isRecLeave) {
    statusBadge = `<span class="badge text-bg-warning">Suggested Leave Day</span>`;
  } else if (day.is_festival) {
    statusBadge = `<span class="badge text-bg-success">Festival / Public Holiday</span>`;
  } else if (day.is_weekly_off) {
    statusBadge = `<span class="badge text-bg-info">Weekly Off</span>`;
  } else if (day.is_restricted_holiday) {
    statusBadge = `<span class="badge text-bg-warning">Restricted Holiday</span>`;
  }

  const details = [];
  if (day.holiday_reason) details.push(day.holiday_reason);
  if (day.restricted_holiday_names && day.restricted_holiday_names.length > 0) {
    details.push(`Restricted: ${day.restricted_holiday_names.join(", ")}`);
  }
  if (isStreak) {
    details.push("Part of a Highly Recommended long weekend");
  }

  inspector.innerHTML = `
    <div>
      <strong>${formatDateReadable(day.date)} (${day.day_name})</strong>
      <span class="ms-2">${statusBadge}</span>
      <div class="small text-muted mt-1">${details.join(" &bull; ") || "Regular working day"}</div>
    </div>
    <span class="small text-secondary">${day.date}</span>
  `;
}

function buildMonthCard(monthIndex, days) {
  const col = document.createElement("div");
  col.className =
    calendarState.viewMode === "single" ? "col-12 col-lg-8 mx-auto" : "col-md-6 col-xl-4";

  const card = document.createElement("div");
  card.className = "card month-card p-3";

  const titleRow = document.createElement("div");
  titleRow.className = "d-flex justify-content-between align-items-center mb-2";
  const holidayCount = days.filter((d) => d.is_holiday).length;
  titleRow.innerHTML = `
    <h2 class="h6 fw-bold mb-0">${MONTH_NAMES[monthIndex]}</h2>
    <span class="badge text-bg-light border">${holidayCount} off days</span>
  `;
  card.appendChild(titleRow);

  const grid = document.createElement("div");
  grid.className = "calendar-grid";

  SHORT_WEEKDAYS.forEach((wd) => {
    const hdr = document.createElement("div");
    hdr.className = "calendar-weekday-hdr";
    hdr.textContent = wd;
    grid.appendChild(hdr);
  });

  if (days.length > 0) {
    // weekday_index from backend: 0 = Monday .. 6 = Sunday
    const leadingBlanks = days[0].weekday_index;
    for (let i = 0; i < leadingBlanks; i += 1) {
      const emptyCell = document.createElement("div");
      emptyCell.className = "calendar-day empty";
      grid.appendChild(emptyCell);
    }

    days.forEach((day) => {
      const dayNumber = Number(day.date.split("-")[2]);
      const cell = document.createElement("button");
      cell.type = "button";
      cell.className = getDayCssClass(day);
      cell.textContent = dayNumber;

      const tooltipParts = [];
      if (day.holiday_reason) tooltipParts.push(day.holiday_reason);
      if (day.restricted_holiday_names && day.restricted_holiday_names.length > 0) {
        tooltipParts.push(`Restricted: ${day.restricted_holiday_names.join(", ")}`);
      }
      if (calendarState.recommendedLeaveDates.has(day.date) && !day.is_holiday) {
        tooltipParts.push("Suggested Leave Day");
      }
      cell.title = tooltipParts.join(" | ") || `${day.date} (${day.day_name})`;

      cell.addEventListener("click", () => inspectDay(day.date));
      grid.appendChild(cell);
    });
  }

  card.appendChild(grid);
  col.appendChild(card);
  return col;
}

function renderCalendar() {
  const container = document.getElementById("calendarGridContainer");
  if (!container) return;
  container.innerHTML = "";

  if (calendarState.viewMode === "single") {
    const m = calendarState.selectedMonth;
    container.appendChild(buildMonthCard(m, calendarState.daysByMonth[m]));
  } else {
    for (let m = 0; m < 12; m += 1) {
      container.appendChild(buildMonthCard(m, calendarState.daysByMonth[m]));
    }
  }
}

function updateViewButtons() {
  const btnAll = document.getElementById("btnAllMonths");
  const btnSingle = document.getElementById("btnSingleMonth");

  if (calendarState.viewMode === "all") {
    btnAll.className = "btn btn-primary btn-sm";
    btnSingle.className = "btn btn-outline-primary btn-sm";
  } else {
    btnAll.className = "btn btn-outline-primary btn-sm";
    btnSingle.className = "btn btn-primary btn-sm";
  }
  document.getElementById("monthSelect").value = String(calendarState.selectedMonth);
}

async function initCalendarPage() {
  const alertBox = document.getElementById("calendarAlert");
  try {
    const plan = await ensurePlanLoaded();
    const req = plan.request_summary || {};
    const calendarDays = plan.calendar || [];

    document.getElementById("calYearTitle").textContent = req.year || "-";
    document.getElementById("calSubtitle").textContent =
      `${req.state || "-"} | Weekly offs: ${(req.weekly_holidays || []).join(", ") || "None"} | Saturday rule: ${req.saturday_rule || "-"}`;

    if (calendarDays.length === 0) {
      alertBox.className = "alert alert-warning";
      alertBox.textContent =
        "Full 365-day calendar requires the Flask backend running on http://127.0.0.1:5000. Start `python app.py` in backend/ and refresh.";
      alertBox.classList.remove("d-none");
      return;
    }

    if (plan.festival_notice) {
      alertBox.className = "alert alert-info";
      alertBox.textContent = plan.festival_notice;
      alertBox.classList.remove("d-none");
    }

    calendarState.daysByMonth = Array.from({ length: 12 }, () => []);
    calendarState.dayLookup = new Map();

    calendarDays.forEach((day) => {
      const monthIdx = Number(day.date.split("-")[1]) - 1;
      calendarState.daysByMonth[monthIdx].push(day);
      calendarState.dayLookup.set(day.date, day);
    });

    buildHighlightSets(plan.recommendations || []);
    updateViewButtons();
    renderCalendar();
  } catch (error) {
    alertBox.className = "alert alert-danger";
    alertBox.textContent = `Could not load calendar: ${error.message}`;
    alertBox.classList.remove("d-none");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  initCalendarPage();

  document.getElementById("btnAllMonths").addEventListener("click", () => {
    calendarState.viewMode = "all";
    updateViewButtons();
    renderCalendar();
  });

  document.getElementById("btnSingleMonth").addEventListener("click", () => {
    calendarState.viewMode = "single";
    updateViewButtons();
    renderCalendar();
  });

  document.getElementById("monthSelect").addEventListener("change", (e) => {
    calendarState.selectedMonth = Number(e.target.value);
    calendarState.viewMode = "single";
    updateViewButtons();
    renderCalendar();
  });

  document.getElementById("prevMonthBtn").addEventListener("click", () => {
    calendarState.selectedMonth = (calendarState.selectedMonth + 11) % 12;
    calendarState.viewMode = "single";
    updateViewButtons();
    renderCalendar();
  });

  document.getElementById("nextMonthBtn").addEventListener("click", () => {
    calendarState.selectedMonth = (calendarState.selectedMonth + 1) % 12;
    calendarState.viewMode = "single";
    updateViewButtons();
    renderCalendar();
  });
});
