"""contacts, tags, contact_tags."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Enum, FetchedValue, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from shared.constants.consent import ConsentStatus
from shared.database.models.base import Base, CreatedAt, UuidKey

consent_status_type = Enum(
    ConsentStatus, name="consent_status", values_callable=lambda values: [v.value for v in values]
)


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[UuidKey]
    name: Mapped[str | None]
    phone: Mapped[str | None]  # empty after erasing
    phone_hash: Mapped[bytes | None]
    whatsapp_user_id: Mapped[str | None]  # from Meta, for customers with a username
    # The database sets these three. Change them only by adding a consent event.
    consent_status: Mapped[ConsentStatus] = mapped_column(consent_status_type, server_default=FetchedValue())
    consented_at: Mapped[datetime | None] = mapped_column(server_default=FetchedValue())
    opted_out_at: Mapped[datetime | None] = mapped_column(server_default=FetchedValue())
    last_interested_at: Mapped[datetime | None]
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    erased_at: Mapped[datetime | None]
    created_at: Mapped[CreatedAt]


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[UuidKey]
    name: Mapped[str]
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[CreatedAt]


class ContactTag(Base):
    __tablename__ = "contact_tags"

    contact_id: Mapped[UUID] = mapped_column(ForeignKey("contacts.id"), primary_key=True)
    tag_id: Mapped[UUID] = mapped_column(ForeignKey("tags.id"), primary_key=True)
