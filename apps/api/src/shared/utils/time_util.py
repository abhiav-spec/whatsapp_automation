"""Time now, and UTC to Indian time."""

from datetime import UTC, datetime, timedelta, timezone

INDIA = timezone(timedelta(hours=5, minutes=30))  # India has no summer time


def now() -> datetime:
    return datetime.now(UTC)


def indian_time(moment: datetime | None) -> str:
    return moment.astimezone(INDIA).strftime("%Y-%m-%d %H:%M") if moment else ""
