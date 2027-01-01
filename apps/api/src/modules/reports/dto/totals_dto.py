"""Messages, counted for people."""

from pydantic import BaseModel


class TotalsDto(BaseModel):
    """waiting + sent + failed + skipped + unknown = customers. Delivered and read are a part of sent."""

    customers: int
    waiting: int
    sent: int
    delivered: int
    read: int
    failed: int
    skipped: int
    unknown: int
