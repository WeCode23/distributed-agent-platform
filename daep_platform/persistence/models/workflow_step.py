from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from daep_platform.persistence.models.base import Base
from daep_platform.persistence.models.enums import StepStatus


class WorkflowStep(Base):
    __tablename__ = "workflow_steps"

    __table_args__ = (
        CheckConstraint(
            "step_order > 0",
            name="ck_workflow_steps_step_order",
        ),
        CheckConstraint(
            "attempt_count >= 0",
            name="ck_workflow_steps_attempt_count",
        ),
        CheckConstraint(
            "fencing_token >= 0",
            name="ck_workflow_steps_fencing_token",
        ),
        UniqueConstraint(
            "workflow_id",
            "step_order",
            name="uq_workflow_step_order",
        ),
    )

    step_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
    )

    workflow_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("workflow_requests.workflow_id"),
        nullable=False,
    )

    step_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    step_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    step_status: Mapped[StepStatus] = mapped_column(
        SAEnum(
            StepStatus,
            native_enum=False,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
            length=30,
            create_constraint=False,
        ),
        nullable=False,
        default=StepStatus.PENDING,
        server_default=text("'PENDING'"),
    )

    step_input: Mapped[Any | None] = mapped_column(JSONB)
    step_output: Mapped[Any | None] = mapped_column(JSONB)

    attempt_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    lease_owner: Mapped[str | None] = mapped_column(String(150))
    lease_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    fencing_token: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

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