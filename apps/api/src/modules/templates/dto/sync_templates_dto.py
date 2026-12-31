"""What a sync changed."""

from pydantic import BaseModel


class SyncTemplatesDto(BaseModel):
    total: int  # templates at Meta now
    approved: int
    added: int
    changed: int
    removed: int  # no longer at Meta
