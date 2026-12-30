"""Logs with phone numbers and database row values hidden."""

import logging
import re
from contextvars import ContextVar

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
PHONE = re.compile(r"(?<![\w-])\+?\d[\d ()-]{7,16}(\d{4})(?![\w-])")

# PostgreSQL adds the full row to some errors: "DETAIL:  Failing row contains (...)"
ROW_DETAIL = re.compile(r"^DETAIL:.*$", re.MULTILINE)


def hide_phones(text: str) -> str:
    return PHONE.sub(r"******\1", text)


class SafeFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        record.request_id = request_id_var.get() or "-"
        record.message = record.getMessage()
        line = f"{self.formatTime(record)} {record.levelname} [{record.request_id}] {record.name}: "
        line += hide_phones(record.message)
        if record.exc_info:
            line += "\n" + hide_phones(
                ROW_DETAIL.sub("DETAIL: hidden", self.formatException(record.exc_info))
            )
        return line


def set_up_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(SafeFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        logger.handlers.clear()  # use the safe handler above instead
        logger.propagate = True
