from dataclasses import replace

import pytest
from app.modules.analyses.domain import (
    DetectedSection,
    ExtractedPage,
    ExtractedPdf,
    PageExtractionStatus,
    SectionTextLine,
    StructuralAnalysis,
    TextBlock,
    TextExtractionQuality,
    TextPosition,
)
from app.modules.rules.catalog import initial_rule_set
from app.modules.rules.domain import (
    RuleConfigurationError,
    RuleEvidence,
    RuleFieldStatus,
    RuleResult,
    RuleSet,
    RuleStatus,
)
from app.modules.rules.ghs import (
    HAZARD_STATEMENT_PHRASES,
    PRECAUTIONARY_STATEMENT_PHRASES,
    VALID_HAZARD_STATEMENT_CODES,
    VALID_PRECAUTIONARY_STATEMENT_CODES,
)
from app.modules.rules.service import (
    RuleContext,
    RuleEngine,
    RuleService,
    _canonical_statement_code,
    _hazard_class_key,
)


def section(
    number: int,
    *,
    displayed_number: str | None = None,
    title: str | None = None,
    start_page: int | None = None,
    end_page: int | None = None,
    content: str = "Conteúdo identificável",
) -> DetectedSection:
    page = start_page if start_page is not None else number
    return DetectedSection(
        number=number,
        displayed_number=displayed_number or str(number),
        title=title or EXPECTED_TITLES[number],
        heading="Cabeçalho preservado",
        start_page=page,
        end_page=end_page if end_page is not None else page,
        content=content,
    )


EXPECTED_TITLES = {
    1: "IDENTIFICAÇÃO.",
    2: "IDENTIFICAÇÃO DE PERIGOS",
    3: "COMPOSIÇÃO E INFORMAÇÕES SOBRE OS INGREDIENTES",
    4: "MEDIDAS DE PRIMEIROS SOCORROS",
    5: "MEDIDAS DE COMBATE A INCÊNDIO",
    6: "MEDIDAS DE CONTROLE PARA DERRAMAMENTO OU VAZAMENTO",
    7: "MANUSEIO E ARMAZENAMENTO",
    8: "CONTROLE DE EXPOSIÇÃO E PROTEÇÃO INDIVIDUAL",
    9: "PROPRIEDADES FÍSICAS E QUÍMICAS",
    10: "ESTABILIDADE E REATIVIDADE",
    11: "INFORMAÇÕES TOXICOLÓGICAS",
    12: "INFORMAÇÕES ECOLÓGICAS",
    13: "CONSIDERAÇÕES SOBRE DESTINAÇÃO FINAL",
    14: "INFORMAÇÕES SOBRE TRANSPORTE",
    15: "INFORMAÇÕES SOBRE REGULAMENTAÇÕES",
    16: "OUTRAS INFORMAÇÕES",
}


def context(
    sections: tuple[DetectedSection, ...],
    *,
    quality: TextExtractionQuality = TextExtractionQuality.GOOD,
    missing: tuple[int, ...] = (),
    duplicated: tuple[int, ...] = (),
    in_order: bool = True,
    pages: tuple[ExtractedPage, ...] | None = None,
) -> RuleContext:
    document = ExtractedPdf(
        size_bytes=1,
        pages=pages
        or (
            ExtractedPage(
                number=1,
                text="Texto",
                blocks=(),
                status=PageExtractionStatus.EXTRACTED,
            ),
        ),
        text_extraction_quality=quality,
        warnings=(),
    )
    structure = StructuralAnalysis(
        sections=sections,
        missing_sections=missing,
        duplicate_sections=duplicated,
        sections_in_order=in_order,
    )
    return RuleContext(document=document, structure=structure)


def test_all_rules_are_compliant_for_complete_standard_structure() -> None:
    rule_set = initial_rule_set()
    rule_context = context(tuple(section(number) for number in range(1, 17)))

    first = RuleEngine().evaluate(rule_set, rule_context)
    second = RuleEngine().evaluate(rule_set, rule_context)

    assert first == second
    assert first.rule_set_version == "abnt-nbr-14725-2023-mvp.7"
    assert first.definitions == rule_set.definitions
    assert [result.rule_id for result in first.results[:7]] == [
        f"FDS-EST-{number:03}" for number in range(1, 8)
    ]
    assert [result.rule_id for result in first.results[7:23]] == [
        f"FDS-CON-{number:03}" for number in range(1, 17)
    ]
    assert [result.rule_id for result in first.results[23:28]] == [
        f"FDS-DET-{number:03}" for number in range(1, 6)
    ]
    assert [result.rule_id for result in first.results[28:]] == [
        f"FDS-CRZ-{number:03}" for number in range(1, 12)
    ]
    assert {result.status for result in first.results[:7]} == {RuleStatus.COMPLIANT}
    assert {result.status for result in first.results[7:28]} == {RuleStatus.ATTENTION}
    assert {result.status for result in first.results[28:]} == {RuleStatus.COMPLIANT}
    assert first.results[0].pages == tuple(range(1, 17))


def test_all_rules_are_not_evaluable_when_extraction_is_insufficient() -> None:
    evaluation = RuleEngine().evaluate(
        initial_rule_set(),
        context((), quality=TextExtractionQuality.INSUFFICIENT, missing=tuple(range(1, 17))),
    )

    assert {result.status for result in evaluation.results} == {RuleStatus.NOT_EVALUABLE}
    assert all(result.pages == () for result in evaluation.results)


def test_reports_missing_duplicate_and_incomplete_order() -> None:
    sections = (section(1), section(1), section(3, content=""))
    evaluation = RuleEngine().evaluate(
        initial_rule_set(),
        context(
            sections,
            missing=tuple(range(2, 17)),
            duplicated=(1,),
            in_order=False,
        ),
    )
    results = {result.rule_id: result for result in evaluation.results}

    assert results["FDS-EST-001"].status is RuleStatus.NON_COMPLIANT
    assert "2" in results["FDS-EST-001"].justification
    assert results["FDS-EST-002"].status is RuleStatus.NON_COMPLIANT
    assert "duplicadas: 1" in results["FDS-EST-002"].justification
    assert results["FDS-EST-003"].status is RuleStatus.NON_COMPLIANT
    assert "1, 1, 3" in results["FDS-EST-003"].justification
    assert all(
        results[f"FDS-EST-{number:03}"].status is RuleStatus.NOT_EVALUABLE for number in range(4, 8)
    )


def test_reports_variants_empty_content_and_invalid_traceability() -> None:
    sections = tuple(
        section(
            number,
            displayed_number="1.0" if number == 1 else None,
            title="Identificações do produto e da empresa" if number == 1 else None,
            content="" if number == 6 else "Conteúdo",
            start_page=0 if number == 7 else 1,
        )
        for number in range(1, 17)
    )
    results = {
        result.rule_id: result
        for result in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }

    assert results["FDS-EST-004"].status is RuleStatus.ATTENTION
    assert results["FDS-EST-004"].pages == (1,)
    assert results["FDS-EST-004"].justification == (
        "O que está diferente: a numeração impressa não corresponde ao número inteiro esperado. "
        'Quantidade de seções afetadas: 1. Exemplo: foi encontrado "1.0", mas o padrão esperado '
        'é "1". '
        "O que revisar: somente o número antes do título; o texto do título não é o motivo "
        "deste alerta."
    )
    assert results["FDS-EST-004"].evidence == (
        RuleEvidence(
            page=1,
            text=(
                'Numeração encontrada: "1.0". Numeração esperada: "1". '
                'Seção: "Identificações do produto e da empresa". '
                "O que revisar: o número antes do título. "
                "O título da seção não é o motivo deste alerta."
            ),
            source_text="1.0",
            found="1.0",
            expected="1",
            correction='Substitua a numeração "1.0" por "1" antes do título da seção.',
        ),
    )
    assert results["FDS-EST-005"].status is RuleStatus.NON_COMPLIANT
    assert results["FDS-EST-006"].status is RuleStatus.ATTENTION
    assert results["FDS-EST-007"].status is RuleStatus.NOT_EVALUABLE


def test_numbering_finding_explains_every_affected_section() -> None:
    sections = tuple(section(number, displayed_number=f"{number}.0") for number in range(1, 17))

    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-EST-004"]

    assert result.pages == tuple(range(1, 17))
    assert "Quantidade de seções afetadas: 16." in result.justification
    assert len(result.evidence) == 16
    assert result.evidence[0].text.startswith(
        'Numeração encontrada: "1.0". Numeração esperada: "1".'
    )
    assert result.evidence[-1].text.startswith(
        'Numeração encontrada: "16.0". Numeração esperada: "16".'
    )
    assert all(
        "O título da seção não é o motivo deste alerta." in item.text for item in result.evidence
    )


def test_title_finding_identifies_each_mismatch_and_expected_title() -> None:
    sections = tuple(
        section(
            number,
            title={1: "Identificação do produto e da empresa", 15: "Regulamentações"}.get(number),
            start_page={1: 1, 15: 10}.get(number, number),
        )
        for number in range(1, 17)
    )
    result = next(
        item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
        if item.rule_id == "FDS-EST-005"
    )

    assert result.status is RuleStatus.NON_COMPLIANT
    assert result.pages == (1, 10)
    assert "seção 1 (p. 1), seção 15 (p. 10)" in result.justification
    assert [(item.page, item.found, item.expected) for item in result.evidence] == [
        (1, "Identificação do produto e da empresa", "Identificação"),
        (10, "Regulamentações", "Informações sobre regulamentações"),
    ]
    assert all(item.correction for item in result.evidence)


@pytest.mark.parametrize(
    ("number", "title", "expected_status"),
    [
        (1, " IDENTIFICAÇÃO. ", RuleStatus.COMPLIANT),
        (5, "Medidas de combate a incêndio", RuleStatus.COMPLIANT),
        (15, "INFORMAÇÕES SOBRE REGULAMENTAÇÕES", RuleStatus.COMPLIANT),
        (1, "Identificação do produto e da empresa", RuleStatus.NON_COMPLIANT),
        (5, "Medidas de combate a incêndios", RuleStatus.NON_COMPLIANT),
        (9, "Propriedades físico-químicas", RuleStatus.NON_COMPLIANT),
        (15, "Regulamentações", RuleStatus.NON_COMPLIANT),
    ],
)
def test_title_rule_distinguishes_typography_from_content(
    number: int, title: str, expected_status: RuleStatus
) -> None:
    sections = tuple(
        section(item, title=title if item == number else None) for item in range(1, 17)
    )
    result = next(
        item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
        if item.rule_id == "FDS-EST-005"
    )

    assert result.status is expected_status
    if expected_status is RuleStatus.NON_COMPLIANT:
        assert len(result.evidence) == 1
        assert result.evidence[0].found == title
        assert result.evidence[0].expected is not None
    else:
        assert result.evidence == ()


def test_title_finding_keeps_distinct_sections_on_the_same_page() -> None:
    alternative_titles = {
        6: "Medidas a tomar em caso de fugas acidentais",
        7: "Manuseamento e armazenagem",
    }
    sections = tuple(
        section(
            number,
            title=alternative_titles.get(number),
            start_page=5 if number in {6, 7} else number,
        )
        for number in range(1, 17)
    )
    result = next(
        item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
        if item.rule_id == "FDS-EST-005"
    )

    assert result.pages == (5,)
    assert len(result.evidence) == 2
    assert {item.expected for item in result.evidence} == {
        "Medidas de controle para derramamento ou vazamento",
        "Manuseio e armazenamento",
    }


def test_reports_complete_but_disordered_structure() -> None:
    sections = tuple(section(number) for number in (1, 3, 2, *range(4, 17)))
    results = RuleEngine().evaluate(initial_rule_set(), context(sections, in_order=False)).results

    assert results[2].status is RuleStatus.NON_COMPLIANT


@pytest.mark.parametrize(
    "rule_set",
    [
        RuleSet(version="test", definitions=()),
        replace(
            initial_rule_set(),
            definitions=tuple(reversed(initial_rule_set().definitions)),
        ),
        RuleSet(
            version="test",
            definitions=(
                replace(initial_rule_set().definitions[0], rule_set_version="test"),
                replace(initial_rule_set().definitions[0], rule_set_version="test"),
            ),
        ),
    ],
)
def test_rejects_incompatible_rule_definitions(rule_set: RuleSet) -> None:
    with pytest.raises(RuleConfigurationError):
        RuleEngine().evaluate(rule_set, context(()))


def test_rejects_definition_from_another_version() -> None:
    rule_set = initial_rule_set()
    definitions = (
        replace(rule_set.definitions[0], rule_set_version="other"),
        *rule_set.definitions[1:],
    )

    with pytest.raises(RuleConfigurationError):
        RuleEngine().evaluate(replace(rule_set, definitions=definitions), context(()))


def test_rejects_status_not_allowed_by_persisted_definition() -> None:
    rule_set = initial_rule_set()
    restricted = replace(rule_set.definitions[0], possible_statuses=(RuleStatus.ATTENTION,))
    definitions = (restricted, *rule_set.definitions[1:])

    with pytest.raises(RuleConfigurationError):
        RuleEngine().evaluate(
            replace(rule_set, definitions=definitions),
            context(tuple(section(number) for number in range(1, 17))),
        )


class FakeRepository:
    async def get_active(self) -> RuleSet:
        return initial_rule_set()


@pytest.mark.asyncio
async def test_rule_service_loads_active_set_before_evaluation() -> None:
    rule_context = context(tuple(section(number) for number in range(1, 17)))

    result = await RuleService(FakeRepository()).evaluate(
        rule_context.document, rule_context.structure
    )

    assert result.rule_set_version == "abnt-nbr-14725-2023-mvp.7"
    assert len(result.definitions) == 39


class NonCompliantRule:
    @property
    def rule_id(self) -> str:
        return "custom"

    def evaluate(self, _context: RuleContext) -> RuleResult:
        return RuleResult("custom", RuleStatus.NON_COMPLIANT, None, (), "Falha")


def test_engine_accepts_the_common_rule_interface() -> None:
    definition = replace(
        initial_rule_set().definitions[0],
        rule_id="custom",
        possible_statuses=(RuleStatus.NON_COMPLIANT,),
    )
    evaluation = RuleEngine((NonCompliantRule(),)).evaluate(
        RuleSet(version=definition.rule_set_version, definitions=(definition,)),
        context(()),
    )

    assert evaluation.results[0].status is RuleStatus.NON_COMPLIANT


def test_content_rule_identifies_all_minimum_fields_with_page_evidence() -> None:
    first = replace(
        section(1, start_page=2),
        content="Conteúdo estruturado",
        lines=(
            SectionTextLine(2, "Identificação do produto: Produto A"),
            SectionTextLine(2, "Outras maneiras de identificação: Código A"),
            SectionTextLine(2, "Usos recomendados e restrições de uso: limpeza"),
            SectionTextLine(3, "Detalhes do fornecedor: Empresa A"),
            SectionTextLine(3, "Telefone de emergência: 0800 000 000"),
        ),
    )
    sections = (first, *(section(number) for number in range(2, 17)))

    result = RuleEngine().evaluate(initial_rule_set(), context(sections)).results[7]

    assert result.rule_id == "FDS-CON-001"
    assert result.status is RuleStatus.COMPLIANT
    assert result.pages == (2, 3)
    assert {field.status for field in result.fields} == {RuleFieldStatus.PRESENT}
    assert result.evidence[0].text == "Identificação do produto: Produto A"


def test_content_rule_distinguishes_empty_not_applicable_and_unidentified_fields() -> None:
    first = replace(
        section(1),
        lines=(
            SectionTextLine(1, "Identificação do produto:"),
            SectionTextLine(1, "Outras maneiras de identificação: não aplicável"),
            SectionTextLine(1, "Usos recomendados e restrições de uso: limpeza"),
            SectionTextLine(1, "Detalhes do fornecedor: Empresa A"),
        ),
    )
    sections = (first, *(section(number) for number in range(2, 17)))

    result = RuleEngine().evaluate(initial_rule_set(), context(sections)).results[7]
    field_statuses = {field.field_id: field.status for field in result.fields}

    assert result.status is RuleStatus.ATTENTION
    assert field_statuses == {
        "1.1": RuleFieldStatus.EMPTY,
        "1.2": RuleFieldStatus.NOT_APPLICABLE,
        "1.3": RuleFieldStatus.PRESENT,
        "1.4": RuleFieldStatus.PRESENT,
        "1.5": RuleFieldStatus.NOT_IDENTIFIED,
    }


def test_content_rule_reports_absent_section_and_insufficient_extraction() -> None:
    missing = (
        RuleEngine()
        .evaluate(
            initial_rule_set(),
            context(tuple(section(number) for number in range(2, 17)), missing=(1,)),
        )
        .results[7]
    )
    insufficient = (
        RuleEngine()
        .evaluate(
            initial_rule_set(),
            context((), quality=TextExtractionQuality.INSUFFICIENT, missing=tuple(range(1, 17))),
        )
        .results[7]
    )

    assert missing.status is RuleStatus.NOT_EVALUABLE
    assert {field.status for field in missing.fields} == {RuleFieldStatus.ABSENT}
    assert insufficient.status is RuleStatus.NOT_EVALUABLE
    assert {field.status for field in insufficient.fields} == {RuleFieldStatus.NOT_IDENTIFIED}


def test_content_rule_marks_duplicate_section_for_attention() -> None:
    first = replace(
        section(1),
        lines=tuple(
            SectionTextLine(1, text)
            for text in (
                "Identificação do produto Produto A",
                "Sinônimo Produto",
                "Uso recomendado limpeza",
                "Fornecedor Empresa A",
                "Número do telefone de emergência 0800",
            )
        ),
    )
    sections = (first, first, *(section(number) for number in range(2, 17)))

    result = (
        RuleEngine().evaluate(initial_rule_set(), context(sections, duplicated=(1,))).results[7]
    )

    assert result.status is RuleStatus.ATTENTION


def test_content_rule_distinguishes_unavailable_and_multiline_applicability() -> None:
    first = replace(
        section(1),
        lines=(
            SectionTextLine(1, "Telefone de emergência:"),
            SectionTextLine(1, "0800 000 000"),
        ),
    )
    ninth = replace(
        section(9),
        lines=(SectionTextLine(8, "Ponto de fulgor: Não disponível"),),
    )
    third = replace(
        section(3),
        lines=(
            SectionTextLine(2, "Substâncias."),
            SectionTextLine(2, "Não aplicável."),
            SectionTextLine(2, "Misturas."),
            SectionTextLine(2, "Ingredientes que contribuem para o perigo"),
        ),
    )
    replacements = {1: first, 3: third, 9: ninth}
    sections = tuple(replacements.get(number, section(number)) for number in range(1, 17))
    results = {
        result.rule_id: result
        for result in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }

    section_one = {field.field_id: field for field in results["FDS-CON-001"].fields}
    section_three = {field.field_id: field for field in results["FDS-CON-003"].fields}
    section_nine = {field.field_id: field for field in results["FDS-CON-009"].fields}
    assert section_one["1.5"].status is RuleFieldStatus.PRESENT
    assert section_one["1.5"].evidence == "Telefone de emergência: 0800 000 000"
    assert section_three["3.1"].status is RuleFieldStatus.PRESENT
    assert section_nine["9.8"].status is RuleFieldStatus.NOT_AVAILABLE


def test_cross_reference_rule_accepts_existing_targets_with_evidence() -> None:
    fourth = replace(
        section(4),
        lines=(
            SectionTextLine(4, "Para proteção individual, ver seção 8."),
            SectionTextLine(4, "Consultar a seção 5 desta Norma."),
        ),
    )
    sections = tuple(fourth if number == 4 else section(number) for number in range(1, 17))

    result = RuleEngine().evaluate(initial_rule_set(), context(sections)).results[28]

    assert result.status is RuleStatus.COMPLIANT
    assert result.pages == (4,)
    assert result.evidence[0].text == "Para proteção individual, ver seção 8."


def test_cross_reference_rule_reports_invalid_or_missing_targets() -> None:
    fourth = replace(
        section(4),
        lines=(
            SectionTextLine(4, "Vide seção 17."),
            SectionTextLine(4, "Consulte a seção 8."),
        ),
    )
    sections = tuple(
        fourth if number == 4 else section(number) for number in range(1, 17) if number != 8
    )

    result = RuleEngine().evaluate(initial_rule_set(), context(sections, missing=(8,))).results[28]

    assert result.status is RuleStatus.ATTENTION
    assert result.pages == (4,)
    assert "17, 8" in result.justification
    assert len(result.evidence) == 2


def test_detailed_first_aid_rule_requires_each_exposure_route() -> None:
    fourth = replace(
        section(4),
        lines=(
            SectionTextLine(4, "Inalação: remover para local ventilado"),
            SectionTextLine(4, "Contato com a pele: lavar com água"),
            SectionTextLine(4, "Contato com os olhos: enxaguar cuidadosamente"),
            SectionTextLine(4, "Ingestão: procurar atendimento médico"),
        ),
    )
    sections = tuple(fourth if number == 4 else section(number) for number in range(1, 17))
    results = {
        result.rule_id: result
        for result in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }

    assert results["FDS-DET-002"].status is RuleStatus.COMPLIANT
    assert {field.status for field in results["FDS-DET-002"].fields} == {RuleFieldStatus.PRESENT}


def test_detailed_conditional_rules_accept_explicit_non_applicability() -> None:
    second = replace(
        section(2),
        lines=(
            SectionTextLine(
                2,
                "Não classificado como perigoso de acordo com a ABNT NBR 14725.",
            ),
        ),
    )
    fourteenth = replace(
        section(14),
        lines=(SectionTextLine(14, "Produto não classificado como perigoso para o transporte."),),
    )
    replacements = {2: second, 14: fourteenth}
    sections = tuple(replacements.get(number, section(number)) for number in range(1, 17))
    results = {
        result.rule_id: result
        for result in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }

    for rule_id in ("FDS-DET-001", "FDS-DET-005"):
        assert results[rule_id].status is RuleStatus.COMPLIANT
        assert {field.status for field in results[rule_id].fields} == {
            RuleFieldStatus.NOT_APPLICABLE
        }
        assert all(field.evidence is not None for field in results[rule_id].fields)


def test_ghs_statement_code_rules_accept_valid_optional_codes() -> None:
    second = replace(
        section(2),
        lines=(
            SectionTextLine(2, "Frases de perigo: H315 Provoca irritação à pele."),
            SectionTextLine(3, "Frases de precaução: P264 + P280."),
        ),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))
    results = {
        result.rule_id: result
        for result in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }

    assert results["FDS-CRZ-002"].status is RuleStatus.COMPLIANT
    assert results["FDS-CRZ-002"].pages == (2,)
    assert results["FDS-CRZ-002"].evidence[0].text.startswith("Frases de perigo")
    assert results["FDS-CRZ-003"].status is RuleStatus.COMPLIANT
    assert results["FDS-CRZ-003"].pages == (3,)
    assert results["FDS-CRZ-004"].status is RuleStatus.COMPLIANT


def test_every_valid_ghs_code_has_its_normative_phrase() -> None:
    assert set(HAZARD_STATEMENT_PHRASES) >= VALID_HAZARD_STATEMENT_CODES
    assert set(PRECAUTIONARY_STATEMENT_PHRASES) == VALID_PRECAUTIONARY_STATEMENT_CODES


@pytest.mark.parametrize(
    "code",
    ("H360FD", "H360Fd", "H360Df", "H361f", "H361d", "H361fd"),
)
def test_reproductive_hazard_code_suffix_preserves_normative_case(code: str) -> None:
    assert _canonical_statement_code(code) == code
    assert code in VALID_HAZARD_STATEMENT_CODES


def test_ambiguous_reproductive_hazard_suffix_is_not_silently_changed() -> None:
    assert _canonical_statement_code("H361D") == "H361D"
    assert _canonical_statement_code("h315") == "H315"


def test_ghs_statement_code_rules_reject_unknown_codes() -> None:
    second = replace(
        section(2),
        lines=(
            SectionTextLine(2, "Frase de perigo: H999 texto incorreto."),
            SectionTextLine(2, "Frase de perigo: H361D sufixo com caixa incorreta."),
            SectionTextLine(2, "Frase de precaução: P999 texto incorreto."),
        ),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))
    results = {
        result.rule_id: result
        for result in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }

    assert results["FDS-CRZ-002"].status is RuleStatus.NON_COMPLIANT
    assert "H999" in results["FDS-CRZ-002"].justification
    assert "H361D" in results["FDS-CRZ-002"].justification
    assert results["FDS-CRZ-003"].status is RuleStatus.NON_COMPLIANT
    assert "P999" in results["FDS-CRZ-003"].justification


def test_ghs_code_rules_accept_omitted_optional_codes() -> None:
    evaluation = RuleEngine().evaluate(
        initial_rule_set(),
        context(tuple(section(number) for number in range(1, 17))),
    )
    results = {result.rule_id: result for result in evaluation.results}

    for rule_id in ("FDS-CRZ-002", "FDS-CRZ-003", "FDS-CRZ-004"):
        assert results[rule_id].status is RuleStatus.COMPLIANT
        assert results[rule_id].pages == ()
        assert results[rule_id].evidence == ()


def test_pictogram_code_rule_rejects_code_in_section_two() -> None:
    second = replace(
        section(2),
        lines=(SectionTextLine(4, "Pictograma: GHS 05 - corrosão"),),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))
    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-004"]

    assert result.rule_id == "FDS-CRZ-004"
    assert result.status is RuleStatus.NON_COMPLIANT
    assert result.pages == (4,)
    assert "GHS05" in result.justification


def test_hazard_phrase_and_classification_rules_accept_normative_text() -> None:
    second = replace(
        section(2),
        lines=(
            SectionTextLine(2, "2.1 Classificação da substância ou mistura"),
            SectionTextLine(2, "Corrosão/irritação da pele - Categoria 2"),
            SectionTextLine(2, "2.2 Elementos de rotulagem do GHS"),
            SectionTextLine(2, "H315 Provoca irritação à pele."),
        ),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))
    results = {
        result.rule_id: result
        for result in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }

    assert results["FDS-CRZ-005"].status is RuleStatus.COMPLIANT
    assert results["FDS-CRZ-005"].evidence[0].page == 2
    assert results["FDS-CRZ-007"].status is RuleStatus.COMPLIANT


def test_hazard_phrase_rule_flags_changed_and_accepts_combined_text() -> None:
    second = replace(
        section(2),
        lines=(
            SectionTextLine(2, "H315 Texto que não corresponde à frase normativa."),
            SectionTextLine(3, "H300 + H310 Fatal se ingerido ou em contato com a pele."),
        ),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))
    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-005"]

    assert result.status is RuleStatus.ATTENTION
    assert "H315" in result.justification
    assert "H300 + H310" not in result.justification


def test_precautionary_text_rule_flags_codes_used_without_text() -> None:
    second = replace(
        section(2),
        lines=(
            SectionTextLine(2, "Frases de precaução:"),
            SectionTextLine(2, "P280 + P302"),
        ),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))
    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-006"]

    assert result.status is RuleStatus.ATTENTION
    assert "P280" in result.justification


def test_precautionary_text_rule_accepts_normative_text() -> None:
    second = replace(
        section(2),
        lines=(
            SectionTextLine(2, "Frases de precaução:"),
            SectionTextLine(2, "P280 Use luvas de proteção e proteção ocular."),
        ),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))
    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-006"]

    assert result.status is RuleStatus.COMPLIANT
    assert result.pages == (2,)


def test_precautionary_text_rule_flags_changed_text() -> None:
    second = replace(
        section(2),
        lines=(SectionTextLine(2, "P280 Utilize qualquer equipamento disponível."),),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))
    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-006"]

    assert result.status is RuleStatus.ATTENTION
    assert "P280" in result.justification


def test_classification_rule_routes_unconfirmed_class_to_human_review() -> None:
    second = replace(
        section(2),
        lines=(
            SectionTextLine(2, "Classificação da substância ou mistura: informação genérica"),
            SectionTextLine(2, "Elementos de rotulagem do GHS"),
            SectionTextLine(2, "H315 Provoca irritação à pele."),
        ),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))
    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-007"]

    assert result.status is RuleStatus.HUMAN_REVIEW
    assert "H315" in result.justification
    assert result.evidence
    assert any("Classificação" in item.text for item in result.evidence)
    assert any("H315" in item.text for item in result.evidence)


def test_classification_review_prioritizes_the_unmatched_hazard_code() -> None:
    classification_lines = tuple(
        SectionTextLine(2, f"Classificação complementar {index}") for index in range(10)
    )
    second = replace(
        section(2),
        lines=(
            SectionTextLine(2, "Classificação da substância ou mistura"),
            *classification_lines,
            SectionTextLine(2, "Elementos de rotulagem do GHS"),
            SectionTextLine(2, "H332 Nocivo se inalado."),
        ),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))

    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-007"]

    assert result.status is RuleStatus.HUMAN_REVIEW
    assert len(result.evidence) <= 8
    assert result.evidence[0].text == "H332 Nocivo se inalado."


def test_classification_rule_recovers_rows_from_visual_pdf_layout() -> None:
    second = replace(
        section(2, start_page=1, end_page=2),
        lines=(
            SectionTextLine(2, "H290 Pode ser corrosivo para os metais"),
            SectionTextLine(2, "H302 Nocivo se ingerido"),
            SectionTextLine(2, "H315 Provoca irritação à pele"),
            SectionTextLine(2, "H319 Provoca irritação ocular grave"),
            SectionTextLine(2, "H333 Pode ser nocivo se inalado"),
            SectionTextLine(2, "H401 Tóxico para organismos aquáticos"),
        ),
    )
    page = ExtractedPage(
        number=1,
        text="A ordem textual não preservou a tabela visual.",
        blocks=(
            TextBlock(
                "2.1 Sistema de Classificação adotado",
                TextPosition(x=70, y=370, font_size=10),
            ),
            TextBlock("H290", TextPosition(x=80, y=230, font_size=10)),
            TextBlock("Corrosivo para os metais 1", TextPosition(x=150, y=230, font_size=10)),
            TextBlock("H302", TextPosition(x=80, y=218, font_size=10)),
            TextBlock("Toxicidade aguda oral 4", TextPosition(x=150, y=218, font_size=10)),
            TextBlock("H315", TextPosition(x=80, y=201, font_size=10)),
            TextBlock("Corrosão e irritação a pele 2", TextPosition(x=150, y=201, font_size=10)),
            TextBlock("H319", TextPosition(x=80, y=189, font_size=10)),
            TextBlock(
                "Lesões oculares/Irritação ocular graves 2A",
                TextPosition(x=150, y=189, font_size=10),
            ),
            TextBlock("H333", TextPosition(x=80, y=173, font_size=10)),
            TextBlock("Toxicidade aguda, inalação 5", TextPosition(x=150, y=173, font_size=10)),
            TextBlock("H401", TextPosition(x=80, y=161, font_size=10)),
            TextBlock(
                "Perigoso para ambiente aquático, perigo agudo 2",
                TextPosition(x=150, y=161, font_size=10),
            ),
        ),
        status=PageExtractionStatus.EXTRACTED,
    )
    composition_page = ExtractedPage(
        number=2,
        text="Tabela de composição fora da classificação da Seção 2.",
        blocks=(
            TextBlock("Classificação", TextPosition(x=200, y=250, font_size=10)),
            TextBlock("H412", TextPosition(x=80, y=230, font_size=10)),
            TextBlock("Perigoso ao ambiente aquático 3", TextPosition(x=150, y=230, font_size=10)),
        ),
        status=PageExtractionStatus.EXTRACTED,
    )
    replacements = {2: second}
    sections = tuple(replacements.get(number, section(number)) for number in range(1, 17))

    result = {
        item.rule_id: item
        for item in RuleEngine()
        .evaluate(initial_rule_set(), context(sections, pages=(page, composition_page)))
        .results
    }["FDS-CRZ-007"]

    assert result.status is RuleStatus.COMPLIANT
    assert any("H333 Toxicidade aguda, inalação 5" in item.text for item in result.evidence)


@pytest.mark.parametrize(
    "section_lines",
    (
        (SectionTextLine(2, "H290 Pode ser corrosivo para os metais."),),
        (
            SectionTextLine(2, "Classificação GHS: consultar dados disponíveis"),
            SectionTextLine(2, "H302 Nocivo se ingerido."),
        ),
        (
            SectionTextLine(3, "Perigos identificados para a mistura"),
            SectionTextLine(3, "H401 Tóxico para os organismos aquáticos."),
        ),
    ),
)
def test_classification_review_always_has_ai_evidence_across_layouts(
    section_lines: tuple[SectionTextLine, ...],
) -> None:
    second = replace(section(2), lines=section_lines)
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))

    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-007"]

    assert result.status is RuleStatus.HUMAN_REVIEW
    assert 1 <= len(result.evidence) <= 8
    assert result.pages


@pytest.mark.parametrize(
    ("code", "expected"),
    (
        ("H200", "explosives"),
        ("H220", "flammable_gas"),
        ("H222", "aerosol"),
        ("H224", "flammable_liquid"),
        ("H228", "flammable_solid"),
        ("H240", "self_reactive"),
        ("H232", "pyrophoric"),
        ("H251", "self_heating"),
        ("H260", "water_reactive"),
        ("H270", "oxidizing_gas"),
        ("H271", "oxidizing_liquid_solid"),
        ("H280", "gas_under_pressure"),
        ("H290", "corrosive_to_metals"),
        ("H300", "acute_oral"),
        ("H304", "aspiration"),
        ("H310", "acute_dermal"),
        ("H314", "skin_corrosion"),
        ("H317", "skin_sensitization"),
        ("H318", "eye_damage"),
        ("H330", "acute_inhalation"),
        ("H334", "respiratory_sensitization"),
        ("H335", "stot_single"),
        ("H340", "mutagenicity"),
        ("H350", "carcinogenicity"),
        ("H360", "reproductive"),
        ("H372", "stot_repeated"),
        ("H400", "aquatic_acute"),
        ("H410", "aquatic_chronic"),
        ("H420", "ozone"),
        ("H999", None),
    ),
)
def test_hazard_codes_map_to_their_normative_classes(code: str, expected: str | None) -> None:
    assert _hazard_class_key(code) == expected


def test_non_hazardous_declaration_is_consistent_without_label_elements() -> None:
    second = replace(
        section(2),
        lines=(
            SectionTextLine(2, "Não classificado como perigoso de acordo com a ABNT NBR 14725."),
        ),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))
    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-008"]

    assert result.status is RuleStatus.COMPLIANT
    assert result.pages == (2,)


def test_non_hazardous_declaration_rejects_hazard_elements() -> None:
    second = replace(
        section(2),
        lines=(
            SectionTextLine(2, "Não classificado como perigoso conforme GHS da ONU."),
            SectionTextLine(2, "Frases de perigo: H315 Provoca irritação à pele."),
        ),
    )
    sections = tuple(second if number == 2 else section(number) for number in range(1, 17))
    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-008"]

    assert result.status is RuleStatus.NON_COMPLIANT
    assert len(result.evidence) == 2


def test_first_aid_rule_correlates_hazard_routes() -> None:
    second = replace(
        section(2),
        lines=(
            SectionTextLine(2, "H315 Provoca irritação à pele."),
            SectionTextLine(2, "H319 Provoca irritação ocular grave."),
        ),
    )
    fourth = replace(
        section(4),
        lines=(
            SectionTextLine(4, "Contato com a pele: lavar com água."),
            SectionTextLine(4, "Contato com os olhos: enxaguar cuidadosamente."),
        ),
    )
    replacements = {2: second, 4: fourth}
    sections = tuple(replacements.get(number, section(number)) for number in range(1, 17))
    compliant = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-009"]

    missing_eye = replace(
        fourth,
        lines=(SectionTextLine(4, "Contato com a pele: lavar com água."),),
    )
    replacements[4] = missing_eye
    incomplete_sections = tuple(
        replacements.get(number, section(number)) for number in range(1, 17)
    )
    attention = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(incomplete_sections)).results
    }["FDS-CRZ-009"]

    assert compliant.status is RuleStatus.COMPLIANT
    assert {field.field_id for field in compliant.fields} == {"4.1.b", "4.1.c"}
    assert attention.status is RuleStatus.ATTENTION


def test_composition_rule_routes_incomplete_hazard_traceability_to_review() -> None:
    second = replace(
        section(2),
        lines=(SectionTextLine(2, "H315 Provoca irritação à pele."),),
    )
    complete_third = replace(
        section(3),
        lines=(
            SectionTextLine(3, "Identidade química: Componente A"),
            SectionTextLine(3, "Número CAS: 123-45-6"),
            SectionTextLine(3, "Concentração: 10 %"),
        ),
    )
    replacements = {2: second, 3: complete_third}
    sections = tuple(replacements.get(number, section(number)) for number in range(1, 17))
    compliant = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-010"]

    replacements[3] = replace(
        complete_third,
        lines=(SectionTextLine(3, "Identidade química: Componente A"),),
    )
    incomplete_sections = tuple(
        replacements.get(number, section(number)) for number in range(1, 17)
    )
    review = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(incomplete_sections)).results
    }["FDS-CRZ-010"]

    assert compliant.status is RuleStatus.COMPLIANT
    assert review.status is RuleStatus.HUMAN_REVIEW
    assert {field.field_id for field in review.fields} == {"3.2", "3.3", "3.4"}
    assert any("H315" in item.text for item in review.evidence)
    assert any("Componente A" in item.text for item in review.evidence)


@pytest.mark.parametrize(
    "composition_lines",
    (
        (SectionTextLine(3, "Identidade química: Componente B"),),
        (SectionTextLine(4, "CAS: 111-22-3"),),
        (SectionTextLine(5, "Faixa de concentração: 5 a 10 %"),),
    ),
)
def test_composition_review_always_has_ai_evidence_across_layouts(
    composition_lines: tuple[SectionTextLine, ...],
) -> None:
    replacements = {
        2: replace(
            section(2),
            lines=(SectionTextLine(2, "H315 Provoca irritação à pele."),),
        ),
        3: replace(section(3), lines=composition_lines),
    }
    sections = tuple(replacements.get(number, section(number)) for number in range(1, 17))

    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-010"]

    assert result.status is RuleStatus.HUMAN_REVIEW
    assert 2 <= len(result.evidence) <= 8
    assert any("H315" in item.text for item in result.evidence)
    assert any(item.text == composition_lines[0].text for item in result.evidence)


def test_composition_review_prioritizes_complete_ingredient_rows() -> None:
    second = replace(
        section(2),
        lines=(SectionTextLine(2, "H302 Nocivo se ingerido."),),
    )
    third = replace(
        section(3),
        lines=(
            SectionTextLine(3, "Substância / Mistura"),
            SectionTextLine(3, "Mistura"),
            SectionTextLine(3, "Natureza química"),
            SectionTextLine(3, "Poliaminas"),
            SectionTextLine(3, "Componentes perigosos"),
            SectionTextLine(3, "Nome químico Nº CAS Classificação Concentração (% w/w)"),
            SectionTextLine(3, "Álcool benzílico 100-51-6 Tóx. Agudo 4; H302"),
            SectionTextLine(3, "30 - 50"),
            SectionTextLine(3, "Ingrediente com nome dividido"),
            SectionTextLine(3, "em duas linhas"),
            SectionTextLine(3, "2855-13-2 Corr. Pele 1B; H314"),
            SectionTextLine(3, "25 - 30"),
        ),
    )
    replacements = {2: second, 3: third}
    sections = tuple(replacements.get(number, section(number)) for number in range(1, 17))

    result = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-010"]

    assert result.status is RuleStatus.HUMAN_REVIEW
    assert len(result.evidence) <= 8
    assert result.evidence[0].text == "H302 Nocivo se ingerido."
    assert any(
        "Álcool benzílico 100-51-6" in item.text and "30 - 50" in item.text
        for item in result.evidence
    )
    assert any(
        "Ingrediente com nome dividido em duas linhas 2855-13-2" in item.text
        and "25 - 30" in item.text
        for item in result.evidence
    )


def test_transport_rule_detects_contradiction_and_incomplete_core_data() -> None:
    contradictory = replace(
        section(14),
        lines=(
            SectionTextLine(14, "Produto não classificado como perigoso para o transporte."),
            SectionTextLine(14, "Número ONU: 1234"),
        ),
    )
    replacements = {14: contradictory}
    sections = tuple(replacements.get(number, section(number)) for number in range(1, 17))
    non_compliant = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(sections)).results
    }["FDS-CRZ-011"]

    replacements[14] = replace(
        contradictory,
        lines=(SectionTextLine(14, "Número ONU: 1234"),),
    )
    incomplete_sections = tuple(
        replacements.get(number, section(number)) for number in range(1, 17)
    )
    attention = {
        item.rule_id: item
        for item in RuleEngine().evaluate(initial_rule_set(), context(incomplete_sections)).results
    }["FDS-CRZ-011"]

    assert non_compliant.status is RuleStatus.NON_COMPLIANT
    assert attention.status is RuleStatus.ATTENTION
