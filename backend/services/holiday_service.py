"""Holiday dataset loading, custom holiday management, and annual statistics service."""

import csv
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

from config import FESTIVALS_CSV_PATH
from models.holiday import CalendarDay, Festival

VALID_HOLIDAY_TYPES = (
    "general",
    "restricted",
    "local",
    "coinciding_observance",
    "custom",
)
VALID_VERIFICATION_STATUSES = ("verified", "provisional", "user_added")
CSV_FIELDNAMES = [
    "festival_name",
    "date",
    "year",
    "state",
    "holiday_type",
    "source",
    "verification_status",
    "notes",
]


def load_festivals(
    year: Optional[int] = None,
    state: Optional[str] = None,
    csv_path: Path = FESTIVALS_CSV_PATH,
) -> List[Festival]:
    """Load festivals from CSV, optionally filtered by year and state/region."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Festival dataset not found at {path}")

    festivals: List[Festival] = []
    target_state = state.strip().lower() if state else None

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required_cols = {"festival_name", "date", "state", "holiday_type"}
        if not reader.fieldnames or not required_cols.issubset(set(reader.fieldnames)):
            raise ValueError(
                f"Festival CSV {path} is missing required header columns: {sorted(required_cols)}"
            )
        for row_num, row in enumerate(reader, start=2):
            raw_date = (row.get("date") or "").strip()
            name = (row.get("festival_name") or "").strip()
            if not raw_date or not name:
                continue

            try:
                parsed_date = date.fromisoformat(raw_date)
                row_year = int(row.get("year") or parsed_date.year)
            except ValueError as exc:
                raise ValueError(
                    f"Invalid date or year in {path} at row {row_num}: {row}"
                ) from exc

            row_state = (row.get("state") or "").strip()
            if year is not None and row_year != int(year):
                continue
            if target_state and row_state.lower() != target_state:
                continue

            festivals.append(
                Festival(
                    festival_name=name,
                    date=parsed_date,
                    year=row_year,
                    state=row_state,
                    holiday_type=(row.get("holiday_type") or "general").strip().lower(),
                    source=(row.get("source") or "").strip(),
                    verification_status=(row.get("verification_status") or "verified")
                    .strip()
                    .lower(),
                    notes=(row.get("notes") or "").strip(),
                )
            )

    festivals.sort(key=lambda item: (item.date, item.festival_name))
    return festivals


def get_available_states(csv_path: Path = FESTIVALS_CSV_PATH) -> List[str]:
    """Return a sorted list of distinct states/regions in the festival CSV."""
    festivals = load_festivals(csv_path=csv_path)
    return sorted({fest.state for fest in festivals if fest.state})


def add_or_update_festival(
    festival_name: str,
    date_str: str,
    state: str,
    holiday_type: str = "general",
    source: str = "User Manual Entry",
    verification_status: str = "user_added",
    notes: str = "",
    csv_path: Path = FESTIVALS_CSV_PATH,
) -> Festival:
    """
    Add a new festival or update an existing one (matching name, year, and state) in the CSV.
    """
    clean_name = (festival_name or "").strip()
    clean_state = (state or "").strip()
    clean_type = (holiday_type or "general").strip().lower()
    clean_status = (verification_status or "user_added").strip().lower()

    if not clean_name:
        raise ValueError("Festival name cannot be empty.")
    if not clean_state:
        raise ValueError("State/region cannot be empty.")
    if clean_type not in VALID_HOLIDAY_TYPES:
        raise ValueError(
            f"Invalid holiday_type: {holiday_type!r}. Must be one of {VALID_HOLIDAY_TYPES}."
        )
    if clean_status not in VALID_VERIFICATION_STATUSES:
        raise ValueError(
            f"Invalid verification_status: {verification_status!r}. "
            f"Must be one of {VALID_VERIFICATION_STATUSES}."
        )

    try:
        parsed_date = date.fromisoformat(date_str.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid date format {date_str!r}. Expected YYYY-MM-DD.") from exc

    all_festivals = load_festivals(csv_path=csv_path) if Path(csv_path).exists() else []

    new_entry = Festival(
        festival_name=clean_name,
        date=parsed_date,
        year=parsed_date.year,
        state=clean_state,
        holiday_type=clean_type,
        source=source.strip() or "User Manual Entry",
        verification_status=clean_status,
        notes=notes.strip(),
    )

    updated = False
    for index, existing in enumerate(all_festivals):
        same_key = (
            existing.festival_name.lower() == new_entry.festival_name.lower()
            and existing.year == new_entry.year
            and existing.state.lower() == new_entry.state.lower()
        )
        if same_key:
            all_festivals[index] = new_entry
            updated = True
            break

    if not updated:
        all_festivals.append(new_entry)

    all_festivals.sort(key=lambda item: (item.date, item.state, item.festival_name))

    with Path(csv_path).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDNAMES)
        writer.writeheader()
        for fest in all_festivals:
            writer.writerow(fest.to_dict())

    return new_entry


def _build_additional_festivals(
    year: int,
    state: str,
    additional_holidays: Optional[List[dict]],
) -> List[Festival]:
    """Convert user-provided ad-hoc additional holidays into Festival objects."""
    if not additional_holidays:
        return []

    extras: List[Festival] = []
    for item in additional_holidays:
        raw_date = str(item.get("date", "")).strip()
        name = str(item.get("name") or item.get("festival_name") or "").strip()
        if not raw_date or not name:
            raise ValueError(
                "Each additional holiday must include both 'name' and 'date' (YYYY-MM-DD)."
            )
        parsed_date = date.fromisoformat(raw_date)
        if parsed_date.year != year:
            continue
        extras.append(
            Festival(
                festival_name=name,
                date=parsed_date,
                year=parsed_date.year,
                state=state,
                holiday_type="custom",
                source="User Additional Holiday",
                verification_status="user_added",
                notes=str(item.get("notes", "")).strip(),
            )
        )
    return extras


def apply_holidays_to_calendar(
    calendar_days: List[CalendarDay],
    festivals: List[Festival],
    additional_holidays: Optional[List[dict]] = None,
    include_restricted_dates: Optional[List[str]] = None,
    include_all_restricted: bool = False,
    include_local_holidays: bool = False,
) -> List[CalendarDay]:
    """
    Merge public festivals and user additional holidays onto the annual calendar.

    Important rules:
    1. Restricted and local holidays are NOT treated as public holidays by default.
       They are only counted as holidays if explicitly opted in.
    2. Duplicate holiday counting is avoided: if a festival falls on a weekly off,
       the date remains a single holiday (is_holiday=True), while preserving both labels.
    """
    if not calendar_days:
        return calendar_days

    year = calendar_days[0].date.year
    state = festivals[0].state if festivals else "Custom"
    opted_restricted_dates = {str(d).strip() for d in (include_restricted_dates or [])}

    day_by_date: Dict[date, CalendarDay] = {day.date: day for day in calendar_days}
    combined_festivals = list(festivals) + _build_additional_festivals(
        year=year, state=state, additional_holidays=additional_holidays
    )

    for fest in combined_festivals:
        day = day_by_date.get(fest.date)
        if day is None:
            continue

        # Restricted holidays are tracked separately unless explicitly opted in.
        if fest.holiday_type == "restricted":
            if fest.festival_name not in day.restricted_holiday_names:
                day.restricted_holiday_names.append(fest.festival_name)
            day.is_restricted_holiday = True

            is_opted_in = (
                include_all_restricted or fest.date.isoformat() in opted_restricted_dates
            )
            if not is_opted_in:
                continue

        # Local district holidays (e.g., Kodagu) apply only when explicitly enabled.
        if fest.holiday_type == "local" and not include_local_holidays:
            continue

        # Public holiday (general, coinciding_observance, custom, or opted-in restricted/local)
        day.is_festival = True
        if fest.festival_name not in day.holiday_names:
            day.holiday_names.append(fest.festival_name)

        # Single boolean flag ensures a day is never counted twice even on Sundays/Saturdays.
        day.is_holiday = True

    # Rebuild readable holiday_reason cleanly after merging all festivals.
    for day in calendar_days:
        reasons = []
        if day.holiday_reason:
            reasons.append(day.holiday_reason)
        if day.holiday_names:
            reasons.append(", ".join(day.holiday_names))
        day.holiday_reason = " | ".join(reasons)

    return calendar_days


def calculate_annual_statistics(calendar_days: List[CalendarDay]) -> dict:
    """Compute annual holiday statistics without double-counting overlapping holidays."""
    total_days = len(calendar_days)
    total_holidays = sum(1 for day in calendar_days if day.is_holiday)
    working_days = total_days - total_holidays
    weekly_off_days = sum(1 for day in calendar_days if day.is_weekly_off)
    festival_holiday_days = sum(1 for day in calendar_days if day.is_festival)
    overlapping_holiday_days = sum(
        1 for day in calendar_days if day.is_weekly_off and day.is_festival
    )
    net_extra_festival_days = festival_holiday_days - overlapping_holiday_days
    restricted_holiday_days = sum(
        1 for day in calendar_days if day.is_restricted_holiday
    )

    return {
        "year": calendar_days[0].date.year if calendar_days else None,
        "total_days": total_days,
        "working_days": working_days,
        "total_holidays": total_holidays,
        "weekly_off_days": weekly_off_days,
        "festival_holiday_days": festival_holiday_days,
        "overlapping_holiday_days": overlapping_holiday_days,
        "net_extra_festival_days": net_extra_festival_days,
        "restricted_holiday_days": restricted_holiday_days,
    }
