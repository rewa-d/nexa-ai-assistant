from datetime import date, time, datetime, timezone, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

TIMEZONE_OFFSETS = {
    "UTC": 0,
    "GMT": 0,
    "AEDT": 660,
    "AEST": 600,
    "ACDT": 630,
    "ACST": 570,
    "AWST": 480,
    "IST": 330,
    "GST": 240,
    "NZDT": 780,
    "NZST": 720
}

def resolve_timezone(timezone_name: str):
    """Resolve supported timezone labels deterministically."""
    timezone_name = timezone_name.strip()

    if timezone_name.upper() in TIMEZONE_OFFSETS:
        return timezone(
            timedelta(
                minutes=TIMEZONE_OFFSETS[timezone_name.upper()]
            )
        )

    try:
        return ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        raise ValueError(
            f"Unsupported timezone: {timezone_name}"
        ) from None

def normalize_event_datetime(
    event_date: str,
    event_time: str | None,
    event_timezone: str | None
) -> str | None:
    """Construct an ISO 8601 datetime from extracted fields."""
    parsed_date = date.fromisoformat(event_date)

    if not event_time:
        return None

    parsed_time = time.fromisoformat(event_time)

    if parsed_time.tzinfo is not None:
        raise ValueError(
            "Event time must not contain a timezone offset."
        )

    event = datetime.combine(parsed_date, parsed_time)

    if event_timezone:
        event = event.replace(
            tzinfo=resolve_timezone(event_timezone)
        )

    return event.isoformat()