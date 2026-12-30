"""ID and time columns."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from sqlalchemy import DateTime, FetchedValue
from sqlalchemy.orm import DeclarativeBase, mapped_column

# The database fills these in, so they are the same however a row is added.
UuidKey = Annotated[UUID, mapped_column(primary_key=True, server_default=FetchedValue())]
CreatedAt = Annotated[datetime, mapped_column(server_default=FetchedValue())]


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}
