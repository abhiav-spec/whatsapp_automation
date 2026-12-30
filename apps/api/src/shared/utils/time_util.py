"""UTC to Indian time."""

from datetime import datetime, timedelta, timezone

INDIA = timezone(timedelta(hours=5, minutes=30))  # India has no summer time


def indian_time(moment: datetime | None) -> str:
    return moment.astimezone(INDIA).strftime("%Y-%m-%d %H:%M") if moment else ""
