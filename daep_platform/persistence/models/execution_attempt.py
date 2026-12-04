from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from daep_platform.persistence.models.base import Base
from daep_platform.persistence.models.enums import AttemptStatus


class ExecutionAttempt(Base):
    __tablename__ = "execution_attempts"

    __table_args__ = (
        CheckConstraint(
            "attempt_number > 0",
            name="ck_execution_attempts_attempt_number",
        ),
        UniqueConstraint(
            "step_id",
            "attempt_number",
            name="uq_step_attempt",
        ),
        Index("idx_execution_attempts_step", "step_id", "attempt_number"),
    )

    execution_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
    )

    step_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("workflow_steps.step_id"),
        nullable=False,
    )

    attempt_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    worker_id: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    fencing_token: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    attempt_status: Mapped[AttemptStatus] = mapped_column(
        SAEnum(
            AttemptStatus,
            native_enum=False,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
            length=30,
            create_constraint=False,
        ),
        nullable=False,
        default=AttemptStatus.RUNNING,
        server_default=text("'RUNNING'"),
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )

    error_message: Mapped[str | None] = mapped_column(Text)