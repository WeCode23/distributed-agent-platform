from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    DateTime,
    String,
    text,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from daep_platform.persistence.models.base import Base
from daep_platform.persistence.models.enums import WorkflowStatus


class WorkflowRequest(Base):
    __tablename__ = "workflow_requests"

    __table_args__ = (
        CheckConstraint(
            "wf_status IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED')",
            name="workflow_requests_wf_status_check",
        ),
        CheckConstraint(
        "request_fingerprint IS NULL OR request_fingerprint ~ '^[0-9a-f]{64}$'",
        name="ck_workflow_requests_fingerprint",
        ),
    )

    workflow_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
    )

    workflow_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    idempotency_key: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
    )
    
    request_fingerprint: Mapped[str | None] = mapped_column(
        CHAR(64),
        nullable=True,
    )

    wf_status: Mapped[WorkflowStatus] = mapped_column(
        SAEnum(
            WorkflowStatus,
            native_enum=False,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
            length=30,
            create_constraint=False,
        ),
        nullable=False,
        default=WorkflowStatus.PENDING,
        server_default=text("'PENDING'"),
    )

    input_payload: Mapped[Any] = mapped_column(
        JSONB,
        nullable=False,
    )

    output_payload: Mapped[Any | None] = mapped_column(JSONB)

    policy: Mapped[Any | None] = mapped_column(JSONB)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()"),
    )