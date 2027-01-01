"""Limits and times."""

from datetime import timedelta

MAX_BODY = 3 * 1024 * 1024  # Meta's own limit

PUBLISH_EVERY = timedelta(seconds=1)
PUBLISH_AT_ONCE = 200
PUBLISH_AGAIN_AFTER = timedelta(minutes=10)  # the task was probably lost
MAX_FAULTS = 30
EVENTS_AT_ONCE = 10

KEEP_FOR = timedelta(days=30)
DELETE_EVERY = timedelta(days=1)

SILENCE_CHECK_EVERY = timedelta(minutes=10)
SILENT_FOR = timedelta(minutes=30)
LOOK_BACK = timedelta(hours=6)
