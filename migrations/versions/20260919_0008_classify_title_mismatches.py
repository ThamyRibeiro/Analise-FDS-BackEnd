"""classify confirmed title mismatches as non-compliant

Revision ID: 20260919_0008
Revises: 20260915_0007
"""

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "20260919_0008"
down_revision: str | None = "20260915_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_VERSION = "abnt-nbr-14725-2023-mvp.6"
NEW_VERSION = "abnt-nbr-14725-2023-mvp.7"


def upgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        sa.text("UPDATE rule_sets SET active = false WHERE version = :version"),
        {"version": OLD_VERSION},
    )
    connection.execute(
        sa.text(
            "INSERT INTO rule_sets (version, description, active, created_at) "
            "VALUES (:version, :description, true, :created_at)"
        ),
        {
            "version": NEW_VERSION,
            "description": "Títulos divergentes classificados com evidência individual",
            "created_at": datetime(2026, 9, 19, tzinfo=UTC),
        },
    )
    connection.execute(
        sa.text(
            """
            INSERT INTO rule_definitions (
                rule_set_version, rule_id, normative_reference, section_number,
                description, validation_type, objective_criterion, possible_statuses,
                expected_justification, required_evidence, requires_human_review, position
            )
            SELECT
                :new_version, rule_id, normative_reference, section_number,
                description, validation_type, objective_criterion, possible_statuses,
                expected_justification, required_evidence, requires_human_review, position
            FROM rule_definitions
            WHERE rule_set_version = :old_version
            """
        ),
        {"new_version": NEW_VERSION, "old_version": OLD_VERSION},
    )
    connection.execute(
        sa.text(
            """
            UPDATE rule_definitions
            SET validation_type = 'deterministica',
                possible_statuses = :possible_statuses,
                requires_human_review = false
            WHERE rule_set_version = :version AND rule_id = 'FDS-EST-005'
            """
        ).bindparams(sa.bindparam("possible_statuses", type_=sa.JSON())),
        {
            "version": NEW_VERSION,
            "possible_statuses": ["conforme", "nao_conforme", "nao_avaliavel"],
        },
    )


def downgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        sa.text("DELETE FROM rule_definitions WHERE rule_set_version = :version"),
        {"version": NEW_VERSION},
    )
    connection.execute(
        sa.text("DELETE FROM rule_sets WHERE version = :version"),
        {"version": NEW_VERSION},
    )
    connection.execute(
        sa.text("UPDATE rule_sets SET active = true WHERE version = :version"),
        {"version": OLD_VERSION},
    )
