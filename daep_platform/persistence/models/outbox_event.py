from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from daep_platform.persistence.models.base import Base
from daep_platform.persistence.models.enums import OutboxPublicationStatus


class OutboxEvent(Base):
    __tablename__ = "outbox_events"

    __table_args__ = (
        CheckConstraint(
            "attempts >= 0",
            name="ck_outbox_events_attempts",
        ),
        Index(
            "idx_outbox_pending",
            "created_at",
            postgresql_where=text("publication_status = 'PENDING'"),
        ),
    )

    event_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
    )

    workflow_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("workflow_requests.workflow_id"),
        nullable=False,
    )

    event_type: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    payload: Mapped[Any] = mapped_column(
        JSONB,
        nullable=False,
    )

    publication_status: Mapped[OutboxPublicationStatus] = mapped_column(
        SAEnum(
            OutboxPublicationStatus,
            native_enum=False,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
            length=30,
            create_constraint=False,
        ),
        nullable=False,
        default=OutboxPublicationStatus.PENDING,
        server_default=text("'PENDING'"),
    )

    attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    locked_by: Mapped[str | None] = mapped_column(String(150))
    locked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    last_error: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )