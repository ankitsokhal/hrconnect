"""Indian Standard Time (IST / Asia/Kolkata) date and time utilities."""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    IST = ZoneInfo("Asia/Kolkata")
except ZoneInfoNotFoundError:
    IST = timezone(timedelta(hours=5, minutes=30))


def now_ist_aware() -> datetime:
    """Return the current Indian Standard Time as a timezone-aware datetime."""
    return datetime.now(IST)


def now_ist() -> datetime:
    """Return the current Indian Standard Time as a naive wall-clock datetime."""
    return now_ist_aware().replace(tzinfo=None)


def today_ist() -> date:
    """Return today's calendar date in Indian Standard Time."""
    return now_ist_aware().date()


def to_ist_naive(value, fallback_date: date | None = None) -> datetime | None:
    """Normalize a datetime (naive or aware), time, or ISO string to naive IST datetime."""
    if value is None:
        return None
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        try:
            value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            try:
                value = time.fromisoformat(raw)
            except ValueError:
                return None
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            return value.astimezone(IST).replace(tzinfo=None)
        return value
    if isinstance(value, time):
        base_date = fallback_date or today_ist()
        if value.tzinfo is not None:
            return datetime.combine(base_date, value).astimezone(IST).replace(tzinfo=None)
        return datetime.combine(base_date, value)
    return None
