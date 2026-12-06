"""Calendar generation and weekly/Saturday holiday rules service."""

from datetime import date, timedelta
from typing import List, Optional

from config import (
    DEFAULT_SATURDAY_RULE,
    DEFAULT_WEEKLY_HOLIDAYS,
    MAX_SUPPORTED_YEAR,
    MIN_SUPPORTED_YEAR,
    SATURDAY_RULES,
    VALID_WEEKDAYS,
)
from models.holiday import CalendarDay


def validate_year(year: int) -> int:
    """Validate that the requested calendar year is an integer within supported bounds."""
    try:
        year_int = int(year)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid calendar year: {year!r}") from exc

    if year_int < MIN_SUPPORTED_YEAR or year_int > MAX_SUPPORTED_YEAR:
        raise ValueError(
            f"Year must be between {MIN_SUPPORTED_YEAR} and {MAX_SUPPORTED_YEAR}, got {year_int}."
        )
    return year_int


def normalize_weekly_holidays(weekly_holidays: Optional[List[str]]) -> List[str]:
    """Normalize and validate the list of weekly holiday weekday names."""
    if weekly_holidays is None:
        return list(DEFAULT_WEEKLY_HOLIDAYS)

    valid_lookup = {name.lower(): name for name in VALID_WEEKDAYS}
    normalized = []
    for day in weekly_holidays:
        cleaned = str(day).strip().lower()
        if cleaned not in valid_lookup:
            raise ValueError(
                f"Invalid weekday name: {day!r}. Expected one of {VALID_WEEKDAYS}."
            )
        proper_name = valid_lookup[cleaned]
        if proper_name not in normalized:
            normalized.append(proper_name)
    return normalized


def get_saturday_occurrence(day_date: date) -> Optional[int]:
    """Return 1..5 indicating which Saturday of the month this date is, or None if not Saturday."""
    if day_date.weekday() != 5:  # 5 represents Saturday in Python's weekday()
        return None
    return ((day_date.day - 1) // 7) + 1


def is_saturday_holiday(
    saturday_number: int,
    saturday_rule: str = DEFAULT_SATURDAY_RULE,
    custom_saturdays: Optional[List[int]] = None,
) -> bool:
    """Apply the selected Saturday rule (all, odd, even, none, custom)."""
    rule = str(saturday_rule).strip().lower()
    if rule not in SATURDAY_RULES:
        raise ValueError(
            f"Invalid saturday_rule: {saturday_rule!r}. Must be one of {SATURDAY_RULES}."
        )

    if rule == "all":
        return True
    if rule == "odd":
        return saturday_number in (1, 3, 5)
    if rule == "even":
        return saturday_number in (2, 4)
    if rule == "none":
        return False

    # rule == "custom"
    if not custom_saturdays:
        return False

    valid_custom = []
    for num in custom_saturdays:
        try:
            n_int = int(num)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Custom Saturday value must be 1..5, got {num!r}") from exc
        if n_int < 1 or n_int > 5:
            raise ValueError(f"Custom Saturday occurrence must be between 1 and 5, got {n_int}.")
        valid_custom.append(n_int)

    return saturday_number in valid_custom


def _ordinal_label(number: int) -> str:
    """Format 1..5 as 1st, 2nd, 3rd, 4th, 5th for readable holiday reasons."""
    suffixes = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 5: "5th"}
    return suffixes.get(number, f"{number}th")


def generate_annual_calendar(
    year: int,
    weekly_holidays: Optional[List[str]] = None,
    saturday_rule: str = DEFAULT_SATURDAY_RULE,
    custom_saturdays: Optional[List[int]] = None,
) -> List[CalendarDay]:
    """
    Generate a complete annual calendar (365 or 366 days) with weekly and Saturday rules applied.

    Args:
        year: Calendar year (e.g., 2027, 2028).
        weekly_holidays: List of weekday names treated as regular weekly offs (e.g., ["Sunday"]).
        saturday_rule: One of "all", "odd", "even", "none", "custom".
        custom_saturdays: List of Saturday occurrences (1..5) when saturday_rule == "custom".

    Returns:
        Ordered list of CalendarDay objects from Jan 1 to Dec 31.
    """
    valid_year = validate_year(year)
    weekly_offs = normalize_weekly_holidays(weekly_holidays)
    weekly_off_set = set(weekly_offs)

    # Validate Saturday rule upfront so invalid input fails immediately even before loop checks.
    is_saturday_holiday(1, saturday_rule=saturday_rule, custom_saturdays=custom_saturdays)

    current_date = date(valid_year, 1, 1)
    end_date = date(valid_year, 12, 31)
    calendar_days: List[CalendarDay] = []

    while current_date <= end_date:
        day_name = current_date.strftime("%A")
        weekday_index = current_date.weekday()
        sat_num = get_saturday_occurrence(current_date)

        is_regular_weekly = day_name in weekly_off_set
        is_sat_off = False
        if sat_num is not None:
            is_sat_off = is_saturday_holiday(
                sat_num,
                saturday_rule=saturday_rule,
                custom_saturdays=custom_saturdays,
            )

        is_weekly_off = is_regular_weekly or is_sat_off

        reasons = []
        if is_regular_weekly:
            reasons.append(f"{day_name} weekly off")
        if is_sat_off and sat_num is not None and "Saturday" not in weekly_off_set:
            reasons.append(f"{_ordinal_label(sat_num)} Saturday off")

        calendar_days.append(
            CalendarDay(
                date=current_date,
                day_name=day_name,
                weekday_index=weekday_index,
                saturday_number_in_month=sat_num,
                is_weekly_off=is_weekly_off,
                is_holiday=is_weekly_off,
                holiday_reason=" | ".join(reasons),
            )
        )
        current_date += timedelta(days=1)

    return calendar_days
