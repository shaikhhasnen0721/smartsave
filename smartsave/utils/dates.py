import calendar
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
DATE_FORMAT = "%d-%m-%Y"


def today_ist() -> date:
    """Return today's date in Asia/Kolkata timezone."""
    return datetime.now(IST).date()


def format_date_ist(value) -> str:
    """Format a date/datetime as DD-MM-YYYY."""
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.strftime(DATE_FORMAT)
    if isinstance(value, date):
        return value.strftime(DATE_FORMAT)
    return str(value)


def parse_date_input(value: str | date | None) -> date | None:
    """Parse DD-MM-YYYY or YYYY-MM-DD date inputs cleanly."""
    if value is None or value == "":
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    text = str(value).strip()
    for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def month_bounds(year: int, month: int) -> tuple[date, date]:
    """Return (first_day, last_day) for the given year and month."""
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def get_date_range_preset(
    preset: str,
    custom_start: str | None = None,
    custom_end: str | None = None,
    ref_date: date | None = None,
) -> tuple[date, date, str]:
    """Resolve dashboard date range filter presets in Asia/Kolkata."""
    today = ref_date or today_ist()
    preset = (preset or "this_month").lower()

    if preset == "today":
        return today, today, "Today"
    if preset == "this_week":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        return start, end, "This Week"
    if preset == "previous_month":
        first_this_month = today.replace(day=1)
        last_prev = first_this_month - timedelta(days=1)
        first_prev = last_prev.replace(day=1)
        return first_prev, last_prev, "Previous Month"
    if preset == "custom":
        start = parse_date_input(custom_start)
        end = parse_date_input(custom_end)
        if start and end:
            if start > end:
                start, end = end, start
            return start, end, f"{format_date_ist(start)} to {format_date_ist(end)}"
        # Fallback to this month if custom dates invalid
        start, end = month_bounds(today.year, today.month)
        return start, end, "This Month"

    # Default: this_month
    start, end = month_bounds(today.year, today.month)
    return start, end, "This Month"
