from datetime import datetime
from zoneinfo import ZoneInfo

from app.config import get_settings


def to_local_iso(value: datetime) -> str:
    """ISO-8601 no fuso do produto, ex.: 2026-12-05T21:00:00-03:00."""
    return value.astimezone(ZoneInfo(get_settings().timezone)).isoformat(timespec="seconds")
