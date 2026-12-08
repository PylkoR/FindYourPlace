"""Polish calendar helpers (day types and public holidays)."""

from datetime import date

import holidays

_PL_HOLIDAYS = holidays.country_holidays("PL", language="en_US")


def holiday_name(day: date) -> str | None:
    return _PL_HOLIDAYS.get(day)


def day_kind(day: date) -> str:
    """'weekday', 'saturday' or 'sunday' (public holidays behave like Sundays)."""
    if day in _PL_HOLIDAYS or day.weekday() == 6:
        return "sunday"
    return "saturday" if day.weekday() == 5 else "weekday"
