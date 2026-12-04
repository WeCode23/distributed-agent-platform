from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from daep_platform.persistence.models.base import Base
from daep_platform.persistence.models.enums import ArtifactStatus


class Artifact(Base):
    __tablename__ = "artifacts"

    __table_args__ = (
        CheckConstraint(
            "size_bytes >= 0",
            name="ck_artifacts_size_bytes",
        ),
        Index("idx_artifacts_workflow", "workflow_id"),
    )

    artifact_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
    )

    workflow_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("workflow_requests.workflow_id"),
        nullable=False,
    )

    step_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("workflow_steps.step_id"),
        nullable=False,
    )

    object_key: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        unique=True,
    )

    checksum: Mapped[str | None] = mapped_column(String(64))
    content_type: Mapped[str | None] = mapped_column(String(150))

    size_bytes: Mapped[int | None] = mapped_column(BigInteger)

    artifact_status: Mapped[ArtifactStatus] = mapped_column(
        SAEnum(
            ArtifactStatus,
            native_enum=False,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
            length=30,
            create_constraint=False,
        ),
        nullable=False,
        default=ArtifactStatus.PENDING,
        server_default=text("'PENDING'"),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
    )