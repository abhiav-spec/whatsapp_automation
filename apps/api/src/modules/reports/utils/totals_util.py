"""Every read message was also delivered, and every delivered one was also sent."""

from collections.abc import Mapping

from modules.reports.dto.totals_dto import TotalsDto
from shared.database.models.message import MessageStatus as S


def add_up(counts: Mapping[S, int]) -> TotalsDto:
    def count(*statuses: S) -> int:
        return sum(counts.get(status, 0) for status in statuses)

    return TotalsDto(
        customers=sum(counts.values()),
        waiting=count(S.QUEUED, S.SENDING),
        sent=count(S.ACCEPTED, S.SENT, S.DELIVERED, S.READ),
        delivered=count(S.DELIVERED, S.READ),
        read=count(S.READ),
        failed=count(S.FAILED),
        skipped=count(S.SKIPPED),
        unknown=count(S.UNKNOWN),
    )
