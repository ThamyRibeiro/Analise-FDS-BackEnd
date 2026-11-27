"""add cross consistency rules

Revision ID: 20260915_0007
Revises: 20260915_0006
Create Date: 2026-09-15
"""

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "20260915_0007"
down_revision: str | None = "20260915_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_VERSION = "abnt-nbr-14725-2023-mvp.5"
NEW_VERSION = "abnt-nbr-14725-2023-mvp.6"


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
                "description": "Regras completas de conteúdo e consistência da Fase 8",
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
    op.bulk_insert(rule_definitions, _consistency_rules())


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


def _consistency_rules() -> list[dict[str, object]]:
    return [
        _rule(
            5,
            2,
            "Códigos H devem estar associados à redação normativa da frase de perigo.",
            "atencao",
            reference="ABNT NBR 14725:2023, Anexo A, 2.2, e Anexo D",
            criterion=(
                "Comparar a parte fixa da frase H usada na Seção 2 com a redação do Anexo D, "
                "preservando campos condicionais para revisão."
            ),
            justification="Informar códigos cujas frases divergem ou não são identificáveis.",
            evidence="Código H, frase identificada e página.",
        ),
        _rule(
            6,
            2,
            "O código P não pode substituir o texto da frase de precaução.",
            "atencao",
            reference="ABNT NBR 14725:2023, Anexo A, 2.2, e Anexo E",
            criterion=(
                "Comparar a parte fixa da frase P usada na Seção 2 com a redação do Anexo E, "
                "preservando campos condicionais e combinações para revisão."
            ),
            justification="Informar códigos P cuja redação requer conferência.",
            evidence="Código P, texto associado e página.",
        ),
        _rule(
            7,
            2,
            "As classes declaradas devem sustentar os códigos H utilizados.",
            "revisao_humana",
            reference="ABNT NBR 14725:2023, Anexos A, 2.1 e 2.2, e C",
            criterion=(
                "Correlacionar cada código H com a classe de perigo correspondente declarada "
                "em 2.1."
            ),
            justification="Informar códigos H sem classe correspondente confirmada.",
            evidence="Classificação declarada, códigos H e páginas.",
        ),
        _rule(
            8,
            2,
            "Produto declarado não classificado não pode apresentar elementos de perigo.",
            "nao_conforme",
            reference="ABNT NBR 14725:2023, Anexo A, 2.1 e 2.2",
            criterion=(
                "A declaração de não classificação deve ser coerente com a não aplicabilidade "
                "dos elementos de rotulagem."
            ),
            justification="Informar a declaração e os elementos contraditórios.",
            evidence="Declaração, elemento de perigo e página.",
            review=False,
        ),
        _rule(
            9,
            4,
            "Perigos por via de exposição devem possuir primeiros socorros correspondentes.",
            "atencao",
            reference="ABNT NBR 14725:2023, Anexo A, 2.2 e 4.1",
            criterion=(
                "Usar os códigos H de inalação, pele, olhos e ingestão para conferir as medidas "
                "da Seção 4."
            ),
            justification="Informar vias de exposição sem medida identificável.",
            evidence="Código H, medida de primeiros socorros e página.",
        ),
        _rule(
            10,
            3,
            "Perigos declarados devem ser rastreáveis às informações de composição.",
            "revisao_humana",
            reference="ABNT NBR 14725:2023, Tabela 53 e Anexo A, 2 e 3",
            criterion=(
                "Quando houver código H, conferir se identidade, CAS e concentração estão "
                "identificáveis para a revisão da composição."
            ),
            justification="Informar dados de composição que exigem revisão profissional.",
            evidence="Campos da composição e respectivas páginas.",
        ),
        _rule(
            11,
            14,
            "A aplicabilidade e os dados centrais de transporte devem ser coerentes.",
            "nao_conforme",
            reference="ABNT NBR 14725:2023, Tabela 53 e Anexo A, 14",
            criterion=(
                "Impedir dados preenchidos junto de declaração de transporte não perigoso e "
                "conferir os campos centrais quando houver número ONU."
            ),
            justification="Informar contradições ou campos de transporte não identificados.",
            evidence="Declaração e campos de transporte com página.",
            extra_status="atencao",
        ),
    ]


def _rule(
    number: int,
    section: int,
    description: str,
    exceptional_status: str,
    *,
    reference: str,
    criterion: str,
    justification: str,
    evidence: str,
    review: bool = True,
    extra_status: str | None = None,
) -> dict[str, object]:
    statuses = ["conforme", exceptional_status, "nao_avaliavel"]
    if extra_status is not None:
        statuses.insert(2, extra_status)
    return {
        "rule_set_version": NEW_VERSION,
        "rule_id": f"FDS-CRZ-{number:03}",
        "normative_reference": reference,
        "section_number": section,
        "description": description,
        "validation_type": "deterministica_com_revisao" if review else "deterministica",
        "objective_criterion": criterion,
        "possible_statuses": statuses,
        "expected_justification": justification,
        "required_evidence": evidence,
        "requires_human_review": review,
        "position": number + 28,
    }
