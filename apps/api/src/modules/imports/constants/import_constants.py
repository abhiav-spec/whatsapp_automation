"""Limits and column names."""

from datetime import timedelta

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_UNPACKED_BYTES = 150 * 1024 * 1024  # an .xlsx is a ZIP file, and a tiny one can unpack to gigabytes
MAX_ROWS = 50_000
MAX_DIFFERENT_TAGS = 100  # more usually means that the wrong column was named "tags"

NEEDED_COLUMNS = ("name", "phone", "consent", "consent source", "consent date")
TAGS_COLUMN = "tags"

KEEP_REJECTIONS = timedelta(days=30)  # they hold names and numbers
STOPPED_AFTER = timedelta(minutes=2)
