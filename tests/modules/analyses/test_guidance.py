import pytest
from app.modules.analyses.guidance import RULE_CORRECTIONS, field_correction, finding_correction
from app.modules.rules.domain import RuleFieldResult, RuleFieldStatus, RuleResult, RuleStatus


def field(status: RuleFieldStatus) -> RuleFieldResult:
    return RuleFieldResult(
        field_id="campo",
        label="Campo obrigatório",
        status=status,
        page=1,
        evidence="Campo obrigatório",
    )


def result(
    rule_id: str,
    status: RuleStatus,
    *fields: RuleFieldResult,
) -> RuleResult:
    return RuleResult(
        rule_id=rule_id,
        status=status,
        section_number=1,
        pages=(1,),
        justification="Resultado",
        fields=fields,
    )


@pytest.mark.parametrize(
    ("status", "expected_start"),
    [
        (RuleFieldStatus.EMPTY, "Preencha"),
        (RuleFieldStatus.NOT_AVAILABLE, "Informe"),
        (RuleFieldStatus.ABSENT, "Inclua"),
        (RuleFieldStatus.NOT_IDENTIFIED, "Identifique"),
    ],
)
def test_explains_each_actionable_field(
    status: RuleFieldStatus,
    expected_start: str,
) -> None:
    correction = field_correction(field(status))

    assert correction is not None
    assert correction.startswith(expected_start)
    assert '"Campo obrigatório"' in correction


@pytest.mark.parametrize(
    "status",
    (RuleFieldStatus.PRESENT, RuleFieldStatus.NOT_APPLICABLE),
)
def test_does_not_prescribe_changes_for_a_field_without_action(
    status: RuleFieldStatus,
) -> None:
    assert field_correction(field(status)) is None


def test_compliant_finding_never_receives_a_correction() -> None:
    compliant = result(
        "FDS-EST-001",
        RuleStatus.COMPLIANT,
        field(RuleFieldStatus.ABSENT),
    )

    assert finding_correction(compliant) is None


def test_non_compliant_structural_finding_keeps_its_specific_correction() -> None:
    assert (
        finding_correction(result("FDS-EST-001", RuleStatus.NON_COMPLIANT))
        == (RULE_CORRECTIONS["FDS-EST-001"])
    )


def test_prefers_one_field_specific_correction() -> None:
    correction = finding_correction(
        result("FDS-CON-001", RuleStatus.NON_COMPLIANT, field(RuleFieldStatus.ABSENT))
    )

    assert correction == 'Inclua o campo "Campo obrigatório".'


def test_summarizes_multiple_fields_without_exceeding_the_api_limit() -> None:
    correction = finding_correction(
        result(
            "FDS-CON-001",
            RuleStatus.NON_COMPLIANT,
            *(field(RuleFieldStatus.ABSENT) for _ in range(100)),
        )
    )

    assert correction is not None
    assert correction.startswith("Corrija os 100 campos")
    assert len(correction) < 1000


@pytest.mark.parametrize("rule_id", tuple(RULE_CORRECTIONS))
def test_has_specific_correction_for_structural_and_cross_rules(rule_id: str) -> None:
    assert finding_correction(result(rule_id, RuleStatus.ATTENTION)) == RULE_CORRECTIONS[rule_id]


@pytest.mark.parametrize(
    ("rule_id", "status", "expected"),
    [
        ("FDS-CON-999", RuleStatus.NON_COMPLIANT, "Abra a seção indicada"),
        ("FDS-DET-999", RuleStatus.NON_COMPLIANT, "Confira os subtópicos"),
        ("CUSTOM", RuleStatus.NOT_EVALUABLE, "Confira a legibilidade"),
        ("CUSTOM", RuleStatus.HUMAN_REVIEW, "Compare o trecho indicado"),
        ("CUSTOM", RuleStatus.ATTENTION, "Confira o trecho indicado"),
        ("CUSTOM", RuleStatus.NON_COMPLIANT, "Ajuste o conteúdo indicado"),
    ],
)
def test_provides_a_safe_fallback(
    rule_id: str,
    status: RuleStatus,
    expected: str,
) -> None:
    correction = finding_correction(result(rule_id, status))

    assert correction is not None
    assert correction.startswith(expected)
