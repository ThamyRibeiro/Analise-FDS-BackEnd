"""create versioned rule catalog

Revision ID: 20260914_0002
Revises: 20260910_0001
Create Date: 2026-09-14
"""

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "20260914_0002"
down_revision: str | None = "20260910_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RULE_SET_VERSION = "abnt-nbr-14725-2023-mvp.1"
NORMATIVE_REFERENCE = "ABNT NBR 14725:2023, item 7.3, Tabela 53 e Anexo A"


def upgrade() -> None:
    op.create_table(
        "rule_sets",
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("version"),
    )
    op.create_index(op.f("ix_rule_sets_active"), "rule_sets", ["active"], unique=False)
    op.create_table(
        "rule_definitions",
        sa.Column("rule_set_version", sa.String(length=64), nullable=False),
        sa.Column("rule_id", sa.String(length=32), nullable=False),
        sa.Column("normative_reference", sa.String(length=255), nullable=False),
        sa.Column("section_number", sa.Integer(), nullable=True),
        sa.Column("description", sa.String(length=512), nullable=False),
        sa.Column("validation_type", sa.String(length=48), nullable=False),
        sa.Column("objective_criterion", sa.Text(), nullable=False),
        sa.Column("possible_statuses", sa.JSON(), nullable=False),
        sa.Column("expected_justification", sa.Text(), nullable=False),
        sa.Column("required_evidence", sa.Text(), nullable=False),
        sa.Column("requires_human_review", sa.Boolean(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "section_number IS NULL OR section_number BETWEEN 1 AND 16",
            name="ck_rule_definitions_section_number",
        ),
        sa.CheckConstraint("position > 0", name="ck_rule_definitions_position"),
        sa.ForeignKeyConstraint(["rule_set_version"], ["rule_sets.version"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("rule_set_version", "rule_id"),
        sa.UniqueConstraint(
            "rule_set_version", "position", name="uq_rule_definitions_version_position"
        ),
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
                "version": RULE_SET_VERSION,
                "description": "Regras estruturais iniciais da FDS conforme ABNT NBR 14725:2023",
                "active": True,
                "created_at": datetime(2026, 9, 14, tzinfo=UTC),
            }
        ],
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
    op.bulk_insert(rule_definitions, _initial_rules())


def downgrade() -> None:
    op.drop_table("rule_definitions")
    op.drop_index(op.f("ix_rule_sets_active"), table_name="rule_sets")
    op.drop_table("rule_sets")


def _initial_rules() -> list[dict[str, object]]:
    common = {
        "rule_set_version": RULE_SET_VERSION,
        "normative_reference": NORMATIVE_REFERENCE,
        "section_number": None,
        "requires_human_review": False,
    }
    return [
        {
            **common,
            "rule_id": "FDS-EST-001",
            "description": "A FDS deve apresentar as 16 seções obrigatórias.",
            "validation_type": "deterministica",
            "objective_criterion": "Os números canônicos de 1 a 16 devem ser detectados.",
            "possible_statuses": ["conforme", "nao_conforme", "nao_avaliavel"],
            "expected_justification": "Informar as seções detectadas ou ausentes.",
            "required_evidence": "Títulos detectados e respectivas páginas.",
            "position": 1,
        },
        {
            **common,
            "rule_id": "FDS-EST-002",
            "description": "Cada seção principal deve aparecer uma única vez.",
            "validation_type": "deterministica",
            "objective_criterion": "Não pode haver seção ausente ou duplicada.",
            "possible_statuses": ["conforme", "nao_conforme", "nao_avaliavel"],
            "expected_justification": "Informar números ausentes ou duplicados.",
            "required_evidence": "Número, título e página de cada ocorrência.",
            "position": 2,
        },
        {
            **common,
            "rule_id": "FDS-EST-003",
            "description": "As seções devem aparecer na sequência de 1 a 16.",
            "validation_type": "deterministica",
            "objective_criterion": "A sequência canônica deve ser completa e crescente.",
            "possible_statuses": ["conforme", "nao_conforme", "nao_avaliavel"],
            "expected_justification": "Informar a sequência estrutural observada.",
            "required_evidence": "Números canônicos e páginas na ordem do documento.",
            "position": 3,
        },
        {
            **common,
            "rule_id": "FDS-EST-004",
            "description": "A numeração deve corresponder à numeração padronizada.",
            "validation_type": "deterministica_com_revisao",
            "objective_criterion": "O número impresso deve ser o inteiro canônico da seção.",
            "possible_statuses": ["conforme", "atencao", "nao_avaliavel"],
            "expected_justification": "Informar variações ou incompatibilidades de numeração.",
            "required_evidence": "Número impresso, número canônico e página.",
            "requires_human_review": True,
            "position": 4,
        },
        {
            **common,
            "rule_id": "FDS-EST-005",
            "description": "Os títulos devem corresponder aos títulos padronizados.",
            "validation_type": "deterministica_com_revisao",
            "objective_criterion": "O título deve diferir apenas na tipografia autorizada.",
            "possible_statuses": ["conforme", "atencao", "nao_avaliavel"],
            "expected_justification": "Informar títulos com variação de conteúdo.",
            "required_evidence": "Título original, título esperado e página.",
            "requires_human_review": True,
            "position": 5,
        },
        {
            **common,
            "rule_id": "FDS-EST-006",
            "description": "Cada seção deve possuir conteúdo identificável.",
            "validation_type": "deterministica",
            "objective_criterion": "Toda seção detectada deve possuir conteúdo delimitado.",
            "possible_statuses": ["conforme", "atencao", "nao_avaliavel"],
            "expected_justification": "Informar seções vazias ou não delimitáveis.",
            "required_evidence": "Limites por página e presença de conteúdo.",
            "position": 6,
        },
        {
            **common,
            "rule_id": "FDS-EST-007",
            "description": "O início e o fim de cada seção devem ser rastreáveis por página.",
            "validation_type": "tecnica",
            "objective_criterion": "Toda seção deve possuir páginas inicial e final válidas.",
            "possible_statuses": ["conforme", "nao_avaliavel"],
            "expected_justification": "Informar a disponibilidade dos limites por página.",
            "required_evidence": "Página inicial e final de cada seção.",
            "position": 7,
        },
    ]
