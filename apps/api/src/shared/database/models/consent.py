"""consent_events. Rows are only added, never changed."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, Enum, FetchedValue, ForeignKey, Identity
from sqlalchemy.orm import Mapped, mapped_column

from shared.constants.consent import ConsentAction
from shared.database.models.base import Base, CreatedAt

consent_action_type = Enum(
    ConsentAction, name="consent_action", values_callable=lambda values: [v.value for v in values]
)


class ConsentEvent(Base):
    __tablename__ = "consent_events"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    contact_id: Mapped[UUID] = mapped_column(ForeignKey("contacts.id"))
    action: Mapped[ConsentAction] = mapped_column(consent_action_type)
    source: Mapped[str]
    proof_note: Mapped[str | None]
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    import_id: Mapped[UUID | None] = mapped_column(ForeignKey("imports.id"))  # when it came from a file
    occurred_at: Mapped[datetime] = mapped_column(server_default=FetchedValue())
    created_at: Mapped[CreatedAt]
