"""Long weekend detection, leave optimization, and rule-based ranking service."""

from typing import Dict, List, Tuple

from config import DEFAULT_MAX_LEAVE_DAYS, DEFAULT_MIN_BREAK_DAYS
from models.holiday import CalendarDay


def _categorize_break(total_days: int) -> str:
    """Group break lengths into 3-day, 4-day, or 5+ day categories."""
    if total_days >= 5:
        return "5+ day"
    if total_days == 4:
        return "4-day"
    if total_days == 3:
        return "3-day"
    return f"{total_days}-day"


def detect_consecutive_holidays(
    calendar_days: List[CalendarDay],
    min_break_days: int = 2,
) -> List[dict]:
    """
    Detect natural consecutive holiday stretches requiring zero leave days.

    Args:
        calendar_days: Complete annual list of CalendarDay objects.
        min_break_days: Minimum length of consecutive holidays to include.

    Returns:
        List of natural holiday block dictionaries.
    """
    if min_break_days < 1:
        raise ValueError("min_break_days must be at least 1.")

    blocks: List[dict] = []
    n = len(calendar_days)
    i = 0

    while i < n:
        if not calendar_days[i].is_holiday:
            i += 1
            continue

        start_idx = i
        while i + 1 < n and calendar_days[i + 1].is_holiday:
            i += 1
        end_idx = i

        length = end_idx - start_idx + 1
        if length >= min_break_days:
            window = calendar_days[start_idx : end_idx + 1]
            festivals = []
            for day in window:
                for name in day.holiday_names:
                    if name not in festivals:
                        festivals.append(name)

            blocks.append(
                {
                    "start_date": window[0].date.isoformat(),
                    "end_date": window[-1].date.isoformat(),
                    "total_days": length,
                    "leave_days_required": 0,
                    "leave_dates": [],
                    "holiday_dates": [d.date.isoformat() for d in window],
                    "festival_names": festivals,
                    "has_festival": len(festivals) > 0,
                    "start_day_of_week": window[0].day_name,
                    "start_weekday_index": window[0].weekday_index,
                    "month_name": window[0].date.strftime("%B"),
                    "break_category": _categorize_break(length),
                }
            )
        i += 1

    return blocks


def find_long_weekend_opportunities(
    calendar_days: List[CalendarDay],
    max_leave_days: int = DEFAULT_MAX_LEAVE_DAYS,
    min_break_days: int = DEFAULT_MIN_BREAK_DAYS,
) -> List[dict]:
    """
    Find and rank long weekend opportunities using pure date/sliding-window logic.

    Rules used to keep recommendations practical and non-redundant:
    1. Windows must be maximally expanded across adjacent holidays
       (neither day before start nor day after end is already a holiday).
    2. Zero-leave blocks (leave_days == 0) are always included if total_days >= min_break_days.
    3. Leave-taking windows must either:
       - Bridge two holiday anchors (both start and end dates are holidays), OR
       - Extend a festival holiday block by 1+ leave days when needed to reach min_break_days.
    """
    if max_leave_days < 0:
        raise ValueError("max_leave_days cannot be negative.")
    if min_break_days < 2:
        raise ValueError("min_break_days must be at least 2.")

    n = len(calendar_days)
    candidates_by_span: Dict[Tuple[int, int], dict] = {}

    for start_idx in range(n):
        # Must not cut off a preceding holiday (keep holiday blocks maximal).
        if start_idx > 0 and calendar_days[start_idx - 1].is_holiday:
            continue

        leave_count = 0
        for end_idx in range(start_idx, n):
            if not calendar_days[end_idx].is_holiday:
                leave_count += 1

            if leave_count > max_leave_days:
                break

            # Must not cut off a trailing holiday (keep holiday blocks maximal).
            if end_idx + 1 < n and calendar_days[end_idx + 1].is_holiday:
                continue

            total_days = end_idx - start_idx + 1
            if total_days < min_break_days:
                continue

            window = calendar_days[start_idx : end_idx + 1]
            holiday_count = sum(1 for d in window if d.is_holiday)
            if holiday_count == 0:
                continue

            festivals: List[str] = []
            for day in window:
                for name in day.holiday_names:
                    if name not in festivals:
                        festivals.append(name)
            has_festival = len(festivals) > 0

            starts_with_holiday = window[0].is_holiday
            ends_with_holiday = window[-1].is_holiday

            if leave_count > 0:
                is_bridge = starts_with_holiday and ends_with_holiday
                is_festival_extension = has_festival and (
                    starts_with_holiday or ends_with_holiday
                )
                if not (is_bridge or is_festival_extension):
                    continue

            leave_dates = [d.date.isoformat() for d in window if not d.is_holiday]
            holiday_dates = [d.date.isoformat() for d in window if d.is_holiday]

            # Efficiency = total break days gained per (leave + 1) effort unit.
            efficiency_score = round(total_days / (leave_count + 1), 3)

            candidates_by_span[(start_idx, end_idx)] = {
                "start_date": window[0].date.isoformat(),
                "end_date": window[-1].date.isoformat(),
                "total_days": total_days,
                "leave_days_required": leave_count,
                "leave_dates": leave_dates,
                "holiday_dates": holiday_dates,
                "festival_names": festivals,
                "has_festival": has_festival,
                "start_day_of_week": window[0].day_name,
                "start_weekday_index": window[0].weekday_index,
                "month_name": window[0].date.strftime("%B"),
                "break_category": _categorize_break(total_days),
                "efficiency_score": efficiency_score,
            }

    opportunities = list(candidates_by_span.values())

    # Sort best-first: higher efficiency, longer break, fewer leaves, festival bonus, earlier date.
    opportunities.sort(
        key=lambda opp: (
            -opp["efficiency_score"],
            -opp["total_days"],
            opp["leave_days_required"],
            not opp["has_festival"],
            opp["start_date"],
        )
    )

    for rank_idx, opp in enumerate(opportunities, start=1):
        opp["rank"] = rank_idx
        opp["opportunity_id"] = f"{opp['start_date']}_{opp['end_date']}"

    return opportunities
