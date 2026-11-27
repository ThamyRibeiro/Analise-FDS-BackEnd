from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class RuleSetModel(Base):
    __tablename__ = "rule_sets"

    version: Mapped[str] = mapped_column(String(64), primary_key=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class RuleDefinitionModel(Base):
    __tablename__ = "rule_definitions"
    __table_args__ = (
        CheckConstraint(
            "section_number IS NULL OR section_number BETWEEN 1 AND 16",
            name="ck_rule_definitions_section_number",
        ),
        CheckConstraint("position > 0", name="ck_rule_definitions_position"),
        UniqueConstraint(
            "rule_set_version", "position", name="uq_rule_definitions_version_position"
        ),
    )

    rule_set_version: Mapped[str] = mapped_column(
        ForeignKey("rule_sets.version", ondelete="RESTRICT"), primary_key=True
    )
    rule_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    normative_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    section_number: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(String(512), nullable=False)
    validation_type: Mapped[str] = mapped_column(String(48), nullable=False)
    objective_criterion: Mapped[str] = mapped_column(Text, nullable=False)
    possible_statuses: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    expected_justification: Mapped[str] = mapped_column(Text, nullable=False)
    required_evidence: Mapped[str] = mapped_column(Text, nullable=False)
    requires_human_review: Mapped[bool] = mapped_column(Boolean, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
