"""refine content detection and add cross-reference rule

Revision ID: 20260914_0004
Revises: 20260914_0003
Create Date: 2026-09-14
"""

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "20260914_0004"
down_revision: str | None = "20260914_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_VERSION = "abnt-nbr-14725-2023-mvp.2"
NEW_VERSION = "abnt-nbr-14725-2023-mvp.3"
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
                "description": "Regras estruturais, de conteúdo e de consistência cruzada",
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
    connection.execute(
        sa.text(
            """
            UPDATE rule_definitions
            SET expected_justification = :justification
            WHERE rule_set_version = :version AND rule_id LIKE 'FDS-CON-%'
            """
        ),
        {
            "version": NEW_VERSION,
            "justification": (
                "Informar campos presentes, vazios, não aplicáveis, não disponíveis, ausentes "
                "ou não identificados."
            ),
        },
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
    op.bulk_insert(
        rule_definitions,
        [
            {
                "rule_set_version": NEW_VERSION,
                "rule_id": "FDS-CRZ-001",
                "normative_reference": NORMATIVE_REFERENCE,
                "section_number": None,
                "description": (
                    "Referências explícitas a outras seções devem apontar para seções existentes."
                ),
                "validation_type": "deterministica",
                "objective_criterion": (
                    "Referências introduzidas por 'ver', 'vide' ou 'consultar' devem usar números "
                    "de 1 a 16 e apontar para uma seção identificada no documento."
                ),
                "possible_statuses": ["conforme", "atencao", "nao_avaliavel"],
                "expected_justification": (
                    "Informar referências válidas, inválidas ou não verificáveis."
                ),
                "required_evidence": "Trecho da referência e respectiva página.",
                "requires_human_review": False,
                "position": 24,
            }
        ],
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
