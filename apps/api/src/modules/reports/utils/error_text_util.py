"""Why a message failed, for people."""

from modules.reports.constants.report_constants import ERRORS


def error_text(code: int | None) -> str:
    if code is None:
        return "Meta gave no reason"
    return ERRORS.get(code, f"Meta error {code}")
