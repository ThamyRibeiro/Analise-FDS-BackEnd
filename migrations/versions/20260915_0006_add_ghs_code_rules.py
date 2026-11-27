"""add GHS code consistency rules

Revision ID: 20260915_0006
Revises: 20260915_0005
Create Date: 2026-09-15
"""

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "20260915_0006"
down_revision: str | None = "20260915_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_VERSION = "abnt-nbr-14725-2023-mvp.4"
NEW_VERSION = "abnt-nbr-14725-2023-mvp.5"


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
                "description": "Regras estruturais, de conteúdo e consistência objetiva GHS",
                "active": True,
                "created_at": datetime(2026, 9, 15, tzinfo=UTC),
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
    op.bulk_insert(rule_definitions, _ghs_rules())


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


def _ghs_rules() -> list[dict[str, object]]:
    common = {
        "rule_set_version": NEW_VERSION,
        "section_number": 2,
        "validation_type": "deterministica",
        "possible_statuses": ["conforme", "nao_conforme", "nao_avaliavel"],
        "requires_human_review": False,
    }
    return [
        {
            **common,
            "rule_id": "FDS-CRZ-002",
            "normative_reference": "ABNT NBR 14725:2023, Anexo A, 2.2, e Anexo D",
            "description": "Códigos de frases de perigo utilizados devem existir no Anexo D.",
            "objective_criterion": (
                "Quando a Seção 2 utilizar códigos H opcionais, cada código deve constar no "
                "catálogo normativo de frases de perigo."
            ),
            "expected_justification": "Informar os códigos H válidos ou inválidos identificados.",
            "required_evidence": "Código H, trecho da Seção 2 e respectiva página.",
            "position": 30,
        },
        {
            **common,
            "rule_id": "FDS-CRZ-003",
            "normative_reference": "ABNT NBR 14725:2023, Anexo A, 2.2, e Anexo E",
            "description": ("Códigos de frases de precaução utilizados devem existir no Anexo E."),
            "objective_criterion": (
                "Quando a Seção 2 utilizar códigos P opcionais, cada código deve constar no "
                "catálogo normativo de frases de precaução."
            ),
            "expected_justification": "Informar os códigos P válidos ou inválidos identificados.",
            "required_evidence": "Código P, trecho da Seção 2 e respectiva página.",
            "position": 31,
        },
        {
            **common,
            "rule_id": "FDS-CRZ-004",
            "normative_reference": "ABNT NBR 14725:2023, Anexo A, 2.2",
            "description": "O código do pictograma não pode aparecer na FDS.",
            "objective_criterion": (
                "A Seção 2 não pode apresentar códigos de pictograma GHS01 a GHS09; deve usar "
                "a representação gráfica ou o nome do símbolo."
            ),
            "expected_justification": "Informar os códigos de pictograma proibidos identificados.",
            "required_evidence": ("Código de pictograma, trecho da Seção 2 e respectiva página."),
            "position": 32,
        },
    ]
