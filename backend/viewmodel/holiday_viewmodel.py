"""
ViewModel layer (MVVM) for the Smart Long Weekend & Holiday Planner.

Responsibilities:
1. Accept user inputs from the Flask API (or tests).
2. Coordinate calendar generation, holiday merging, break optimization, and ML scoring.
3. Format the combined results into clean, display-ready dictionaries for the frontend.
"""

from typing import Any, Dict, List, Optional

from config import (
    DEFAULT_AVAILABLE_LEAVE_BALANCE,
    DEFAULT_MAX_LEAVE_DAYS,
    DEFAULT_MIN_BREAK_DAYS,
    DEFAULT_SATURDAY_RULE,
    DEFAULT_STATE,
    DEFAULT_WEEKLY_HOLIDAYS,
    DEFAULT_YEAR,
)
from services.calendar_service import generate_annual_calendar
from services.holiday_service import (
    add_or_update_festival,
    apply_holidays_to_calendar,
    calculate_annual_statistics,
    get_available_states,
    load_festivals,
)
from services.ml_service import classify_opportunities, load_or_train_model
from services.recommendation_service import (
    detect_consecutive_holidays,
    find_long_weekend_opportunities,
)


def _to_int(value: Any, default: int, field_name: str, minimum: int = 0) -> int:
    """Parse an integer input safely with a clear error message."""
    if value is None or value == "":
        return default
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be an integer, got {value!r}.") from exc
    if parsed < minimum:
        raise ValueError(f"{field_name} must be at least {minimum}, got {parsed}.")
    return parsed


class HolidayViewModel:
    """Coordinates backend services and shapes output for the View layer."""

    def plan_holidays(self, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Run the full annual calendar, leave optimization, and ML recommendation pipeline."""
        data = payload or {}

        year = _to_int(data.get("year"), DEFAULT_YEAR, "year", minimum=2000)
        state = str(data.get("state") or DEFAULT_STATE).strip()
        weekly_holidays = data.get("weekly_holidays", DEFAULT_WEEKLY_HOLIDAYS)
        saturday_rule = str(data.get("saturday_rule") or DEFAULT_SATURDAY_RULE).strip().lower()
        custom_saturdays = data.get("custom_saturdays")

        max_leave_days = _to_int(
            data.get("max_leave_days"), DEFAULT_MAX_LEAVE_DAYS, "max_leave_days", minimum=0
        )
        min_break_days = _to_int(
            data.get("min_break_days"), DEFAULT_MIN_BREAK_DAYS, "min_break_days", minimum=2
        )
        available_leave_balance = _to_int(
            data.get("available_leave_balance"),
            DEFAULT_AVAILABLE_LEAVE_BALANCE,
            "available_leave_balance",
            minimum=0,
        )

        include_restricted_dates = data.get("include_restricted_dates") or []
        include_all_restricted = bool(data.get("include_all_restricted", False))
        include_local_holidays = bool(data.get("include_local_holidays", False))
        additional_holidays = data.get("additional_holidays") or []
        include_calendar = bool(data.get("include_calendar", True))

        # Step 1: Deterministic calendar generation with weekly + Saturday rules
        calendar_days = generate_annual_calendar(
            year=year,
            weekly_holidays=weekly_holidays,
            saturday_rule=saturday_rule,
            custom_saturdays=custom_saturdays,
        )

        # Step 2: Load state festivals & merge without duplicate holiday counting
        festivals = load_festivals(year=year, state=state)
        has_official_festivals = len(festivals) > 0
        festival_notice = None
        if not has_official_festivals:
            festival_notice = (
                f"Festival holidays for {state} ({year}) have not yet been received "
                "from the concerned government. Only weekly and Saturday holidays are shown."
            )

        apply_holidays_to_calendar(
            calendar_days=calendar_days,
            festivals=festivals,
            additional_holidays=additional_holidays,
            include_restricted_dates=include_restricted_dates,
            include_all_restricted=include_all_restricted,
            include_local_holidays=include_local_holidays,
        )

        # Step 3: Annual summary statistics
        statistics = calculate_annual_statistics(calendar_days)

        # Step 4: Consecutive breaks & leave optimization (pure Python date logic)
        natural_breaks = detect_consecutive_holidays(
            calendar_days=calendar_days,
            min_break_days=min_break_days,
        )
        opportunities = find_long_weekend_opportunities(
            calendar_days=calendar_days,
            max_leave_days=max_leave_days,
            min_break_days=min_break_days,
        )

        # Step 5: ML classification (Random Forest assigns recommendation tier)
        classified_recommendations = classify_opportunities(
            opportunities=opportunities,
            min_desired_break=min_break_days,
            available_leave_balance=available_leave_balance,
        )

        tier_counts = {
            "Highly Recommended": 0,
            "Moderately Recommended": 0,
            "Less Recommended": 0,
        }
        for rec in classified_recommendations:
            tier = rec["ml_recommendation"]
            if tier in tier_counts:
                tier_counts[tier] += 1

        response: Dict[str, Any] = {
            "request_summary": {
                "year": year,
                "state": state,
                "weekly_holidays": weekly_holidays,
                "saturday_rule": saturday_rule,
                "custom_saturdays": custom_saturdays or [],
                "max_leave_days": max_leave_days,
                "min_break_days": min_break_days,
                "available_leave_balance": available_leave_balance,
                "include_all_restricted": include_all_restricted,
                "include_local_holidays": include_local_holidays,
            },
            "has_official_festivals": has_official_festivals,
            "festival_notice": festival_notice,
            "statistics": statistics,
            "recommendation_summary": {
                "total_opportunities": len(classified_recommendations),
                "natural_long_weekends": len(natural_breaks),
                "tier_counts": tier_counts,
            },
            "natural_breaks": natural_breaks,
            "recommendations": classified_recommendations,
            "festivals": [f.to_dict() for f in festivals],
        }

        if include_calendar:
            response["calendar"] = [day.to_dict() for day in calendar_days]

        return response

    def get_festivals(
        self, year: Optional[int] = None, state: Optional[str] = None
    ) -> Dict[str, Any]:
        """Return available states and filtered festival records."""
        parsed_year = int(year) if year is not None and str(year).strip() != "" else None
        festivals = load_festivals(year=parsed_year, state=state)
        festival_notice = None
        if parsed_year is not None and len(festivals) == 0:
            region_label = state or "the selected region"
            festival_notice = (
                f"Festival holidays for {region_label} ({parsed_year}) have not yet been "
                "received from the concerned government."
            )
        return {
            "states": get_available_states(),
            "count": len(festivals),
            "festival_notice": festival_notice,
            "festivals": [f.to_dict() for f in festivals],
        }

    def save_festival(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Add or edit a festival entry in festivals.csv."""
        saved = add_or_update_festival(
            festival_name=payload.get("festival_name", ""),
            date_str=payload.get("date", ""),
            state=payload.get("state", DEFAULT_STATE),
            holiday_type=payload.get("holiday_type", "general"),
            source=payload.get("source", "User Manual Entry"),
            verification_status=payload.get("verification_status", "user_added"),
            notes=payload.get("notes", ""),
        )
        return {"festival": saved.to_dict()}

    def get_model_info(self) -> Dict[str, Any]:
        """Return evaluation metrics and feature importances for the Random Forest model."""
        bundle = load_or_train_model()
        return {
            "algorithm": "RandomForestClassifier",
            "features": bundle.feature_columns,
            "metrics": bundle.metrics,
        }
