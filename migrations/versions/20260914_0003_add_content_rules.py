"""add initial section content rules

Revision ID: 20260914_0003
Revises: 20260914_0002
Create Date: 2026-09-14
"""

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "20260914_0003"
down_revision: str | None = "20260914_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_VERSION = "abnt-nbr-14725-2023-mvp.1"
NEW_VERSION = "abnt-nbr-14725-2023-mvp.2"
NORMATIVE_REFERENCE = "ABNT NBR 14725:2023, item 7.3, Tabela 53 e Anexo A"


def upgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        sa.text("UPDATE rule_sets SET active = false WHERE version = :version"),
        {"version": OLD_VERSION},
    )
    rule_sets = sa.table(
        "rule_sets",
        sa.column("version", sa.String),
        sa.column("description", sa.String),
        sa.column("active", sa.Boolean),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        rule_sets,
        [
            {
                "version": NEW_VERSION,
                "description": "Regras estruturais e de presença de conteúdo da FDS",
                "active": True,
                "created_at": datetime(2026, 9, 14, tzinfo=UTC),
            }
        ],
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
    rule_definitions = sa.table(
        "rule_definitions",
        sa.column("rule_set_version", sa.String),
        sa.column("rule_id", sa.String),
        sa.column("normative_reference", sa.String),
        sa.column("section_number", sa.Integer),
        sa.column("description", sa.String),
        sa.column("validation_type", sa.String),
        sa.column("objective_criterion", sa.Text),
        sa.column("possible_statuses", sa.JSON),
        sa.column("expected_justification", sa.Text),
        sa.column("required_evidence", sa.Text),
        sa.column("requires_human_review", sa.Boolean),
        sa.column("position", sa.Integer),
    )
    op.bulk_insert(rule_definitions, _content_rules())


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


def _content_rules() -> list[dict[str, object]]:
    return [
        {
            "rule_set_version": NEW_VERSION,
            "rule_id": f"FDS-CON-{section:03}",
            "normative_reference": NORMATIVE_REFERENCE,
            "section_number": section,
            "description": f"A seção {section} deve declarar os tópicos mínimos identificáveis.",
            "validation_type": "deterministica_com_revisao",
            "objective_criterion": (
                "Identificar declarações correspondentes aos campos mínimos da Tabela 53 e do "
                "Anexo A, aceitando equivalências lexicais controladas."
            ),
            "possible_statuses": ["conforme", "atencao", "nao_avaliavel"],
            "expected_justification": (
                "Informar campos presentes, vazios, não aplicáveis, ausentes ou não identificados."
            ),
            "required_evidence": "Trecho identificado e página de cada declaração.",
            "requires_human_review": True,
            "position": section + 7,
        }
        for section in range(1, 17)
    ]
