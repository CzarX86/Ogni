from datetime import datetime, timezone
from typing import Optional
from urllib.parse import quote_plus


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _fmt_google_utc(dt: datetime) -> str:
    normalized = _to_utc(dt)
    return normalized.strftime("%Y%m%dT%H%M%SZ")


def build_google_calendar_link(
    *,
    title: str,
    start_time: datetime,
    end_time: datetime,
    details: str,
    location: Optional[str] = None,
) -> str:
    base = "https://calendar.google.com/calendar/render?action=TEMPLATE"
    dates = f"{_fmt_google_utc(start_time)}/{_fmt_google_utc(end_time)}"

    params = [
        f"text={quote_plus((title or '').strip()[:180])}",
        f"dates={quote_plus(dates)}",
        f"details={quote_plus((details or '').strip()[:2000])}",
    ]

    if location and location.strip():
        params.append(f"location={quote_plus(location.strip()[:300])}")

    return f"{base}&{'&'.join(params)}"
