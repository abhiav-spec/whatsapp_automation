"""Totals, error texts and the start of a period."""

from datetime import UTC, datetime

import pytest

from modules.reports.services.get_dashboard_service import first_moment
from modules.reports.utils.error_text_util import error_text
from modules.reports.utils.totals_util import add_up
from shared.database.models.message import MessageStatus


def test_every_status_is_counted_once():
    counts = {status: 10**place for place, status in enumerate(MessageStatus)}
    totals = add_up(counts)
    assert totals.customers == 111111111
    parts = (totals.waiting, totals.sent, totals.failed, totals.skipped, totals.unknown)
    assert sum(parts) == totals.customers
    assert totals.read == counts[MessageStatus.READ]
    assert totals.delivered == counts[MessageStatus.DELIVERED] + totals.read
    assert totals.waiting == counts[MessageStatus.QUEUED] + counts[MessageStatus.SENDING]


def test_nothing_is_zero():
    assert set(add_up({}).model_dump().values()) == {0}


@pytest.mark.parametrize(
    ("code", "text"),
    [(None, "Meta gave no reason"), (131026, "It cannot be delivered to this number"), (7, "Meta error 7")],
)
def test_error_text(code, text):
    assert error_text(code) == text


@pytest.mark.parametrize(
    ("moment", "days", "expected"),
    [
        # 18:29 UTC is 23:59 in India, and one minute later the next day begins.
        (datetime(2027, 1, 5, 18, 29, tzinfo=UTC), 1, datetime(2027, 1, 4, 18, 30, tzinfo=UTC)),
        (datetime(2027, 1, 5, 18, 30, tzinfo=UTC), 1, datetime(2027, 1, 5, 18, 30, tzinfo=UTC)),
        (datetime(2027, 1, 5, 6, 0, tzinfo=UTC), 7, datetime(2026, 12, 29, 18, 30, tzinfo=UTC)),
    ],
)
def test_a_day_begins_at_midnight_in_india(moment, days, expected):
    assert first_moment(moment, days) == expected
