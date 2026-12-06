"""Data models representing festivals and calendar days."""

from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional


@dataclass
class Festival:
    """Represents a single festival or holiday entry from CSV or user input."""

    festival_name: str
    date: date
    year: int
    state: str
    holiday_type: str  # general, restricted, local, coinciding_observance, custom
    source: str = "User Input"
    verification_status: str = "user_added"
    notes: str = ""

    def to_dict(self) -> dict:
        """Convert the Festival object into a JSON-friendly dictionary."""
        return {
            "festival_name": self.festival_name,
            "date": self.date.isoformat(),
            "year": self.year,
            "state": self.state,
            "holiday_type": self.holiday_type,
            "source": self.source,
            "verification_status": self.verification_status,
            "notes": self.notes,
        }


@dataclass
class CalendarDay:
    """Represents one calendar day with combined weekly-off and festival status."""

    date: date
    day_name: str
    weekday_index: int  # 0 = Monday, 6 = Sunday
    saturday_number_in_month: Optional[int] = None
    is_weekly_off: bool = False
    is_festival: bool = False
    is_restricted_holiday: bool = False
    holiday_names: List[str] = field(default_factory=list)
    restricted_holiday_names: List[str] = field(default_factory=list)
    is_holiday: bool = False
    holiday_reason: str = ""

    def to_dict(self) -> dict:
        """Convert the CalendarDay object into a JSON-friendly dictionary."""
        return {
            "date": self.date.isoformat(),
            "day_name": self.day_name,
            "weekday_index": self.weekday_index,
            "saturday_number_in_month": self.saturday_number_in_month,
            "is_weekly_off": self.is_weekly_off,
            "is_festival": self.is_festival,
            "is_restricted_holiday": self.is_restricted_holiday,
            "holiday_names": list(self.holiday_names),
            "restricted_holiday_names": list(self.restricted_holiday_names),
            "is_holiday": self.is_holiday,
            "holiday_reason": self.holiday_reason,
        }
