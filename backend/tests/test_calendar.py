"""Unit and integration tests for calendar logic, holiday rules, ML service, and Flask API."""

import sys
from pathlib import Path

# Ensure backend/ is importable when pytest runs from project root or backend/.
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app
from services.calendar_service import (
    generate_annual_calendar,
    get_saturday_occurrence,
    is_saturday_holiday,
)
from services.holiday_service import (
    apply_holidays_to_calendar,
    calculate_annual_statistics,
    load_festivals,
)
from services.ml_service import classify_opportunities
from services.recommendation_service import (
    detect_consecutive_holidays,
    find_long_weekend_opportunities,
)


def test_annual_calendar_day_counts():
    cal_2027 = generate_annual_calendar(2027, weekly_holidays=["Sunday"], saturday_rule="even")
    cal_2028 = generate_annual_calendar(2028, weekly_holidays=["Sunday"], saturday_rule="even")
    assert len(cal_2027) == 365
    assert len(cal_2028) == 366


def test_saturday_rules():
    assert is_saturday_holiday(1, "all") is True
    assert is_saturday_holiday(2, "odd") is False
    assert is_saturday_holiday(3, "odd") is True
    assert is_saturday_holiday(2, "even") is True
    assert is_saturday_holiday(5, "even") is False
    assert is_saturday_holiday(1, "none") is False
    assert is_saturday_holiday(4, "custom", [1, 4]) is True
    assert is_saturday_holiday(2, "custom", [1, 4]) is False


def test_custom_weekly_holidays_friday_sunday():
    cal = generate_annual_calendar(
        2027, weekly_holidays=["Friday", "Sunday"], saturday_rule="odd"
    )
    jan_1 = next(d for d in cal if d.date.isoformat() == "2027-01-01")
    jan_2 = next(d for d in cal if d.date.isoformat() == "2027-01-02")
    assert jan_1.day_name == "Friday"
    assert jan_1.is_weekly_off is True
    assert get_saturday_occurrence(jan_2.date) == 1
    assert jan_2.is_weekly_off is True


def test_restricted_holidays_excluded_by_default_and_no_double_counting():
    cal = generate_annual_calendar(2027, weekly_holidays=["Sunday"], saturday_rule="even")
    fests = load_festivals(year=2027, state="Karnataka")
    apply_holidays_to_calendar(cal, fests)

    # 2027-01-01 is New Year Day (restricted) -> must NOT automatically be a holiday.
    jan_1 = next(d for d in cal if d.date.isoformat() == "2027-01-01")
    assert jan_1.is_restricted_holiday is True
    assert jan_1.is_holiday is False

    # 2027-08-15 is Sunday + Independence Day + Eid-Milad -> counted once.
    aug_15 = next(d for d in cal if d.date.isoformat() == "2027-08-15")
    assert aug_15.is_weekly_off is True
    assert aug_15.is_festival is True
    assert aug_15.is_holiday is True

    stats = calculate_annual_statistics(cal)
    assert stats["total_days"] == 365
    assert stats["total_holidays"] == (
        stats["weekly_off_days"] + stats["festival_holiday_days"] - stats["overlapping_holiday_days"]
    )


def test_long_weekend_detection_and_ml_classification():
    cal = generate_annual_calendar(2027, weekly_holidays=["Sunday"], saturday_rule="even")
    fests = load_festivals(year=2027, state="Karnataka")
    apply_holidays_to_calendar(cal, fests)

    natural = detect_consecutive_holidays(cal, min_break_days=3)
    assert len(natural) >= 2

    opps = find_long_weekend_opportunities(cal, max_leave_days=2, min_break_days=3)
    deepavali_break = next(
        (o for o in opps if o["start_date"] == "2027-10-28" and o["end_date"] == "2027-11-01"),
        None,
    )
    assert deepavali_break is not None
    assert deepavali_break["total_days"] == 5
    assert deepavali_break["leave_days_required"] == 1
    assert deepavali_break["leave_dates"] == ["2027-10-29"]

    classified = classify_opportunities(opps, min_desired_break=3, available_leave_balance=10)
    assert len(classified) == len(opps)
    assert classified[0]["ml_recommendation"] in (
        "Highly Recommended",
        "Moderately Recommended",
        "Less Recommended",
    )


def test_flask_api_endpoints():
    app = create_app()
    client = app.test_client()

    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.get_json()["status"] == "ok"

    plan_res = client.post(
        "/api/plan",
        json={
            "year": 2027,
            "state": "Karnataka",
            "weekly_holidays": ["Sunday"],
            "saturday_rule": "even",
            "max_leave_days": 2,
            "min_break_days": 3,
            "available_leave_balance": 10,
        },
    )
    assert plan_res.status_code == 200
    payload = plan_res.get_json()
    assert payload["statistics"]["total_days"] == 365
    assert len(payload["calendar"]) == 365
    assert len(payload["recommendations"]) > 0

    fest_res = client.get("/api/festivals?year=2027")
    assert fest_res.status_code == 200
    fest_data = fest_res.get_json()
    assert fest_data["states"] == ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"]
    assert fest_data["count"] == 158


def test_unnotified_year_2028_shows_only_weekends_and_notice():
    app = create_app()
    client = app.test_client()

    plan_res = client.post(
        "/api/plan",
        json={
            "year": 2028,
            "state": "Karnataka",
            "weekly_holidays": ["Sunday"],
            "saturday_rule": "even",
            "max_leave_days": 2,
            "min_break_days": 3,
            "available_leave_balance": 10,
        },
    )
    assert plan_res.status_code == 200
    payload = plan_res.get_json()
    assert payload["statistics"]["total_days"] == 366
    assert payload["statistics"]["festival_holiday_days"] == 0
    assert payload["statistics"]["total_holidays"] == payload["statistics"]["weekly_off_days"]
    assert payload["has_official_festivals"] is False
    assert "not yet been received from the concerned government" in payload["festival_notice"]
