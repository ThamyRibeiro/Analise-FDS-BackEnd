from collections.abc import Callable

import pytest
from app.modules.ai.domain import (
    AiAssessment,
    AiAssessmentRequest,
    AiAssistanceResult,
    AiEvidence,
    AiRejectionCode,
)
from app.modules.ai.provider import AiProviderEvidence, AiProviderOutput, AiProviderResult
from app.modules.ai.service import AiAssistanceService, evaluate_against_human_review
from app.modules.analyses.domain import TextExtractionQuality
from app.modules.rules.domain import (
    RuleDefinition,
    RuleEvaluation,
    RuleEvidence,
    RuleResult,
    RuleStatus,
    ValidationType,
)


def definition(
    rule_id: str = "FDS-CRZ-010",
    *,
    requires_human_review: bool = True,
) -> RuleDefinition:
    return RuleDefinition(
        rule_id=rule_id,
        rule_set_version="test.1",
        normative_reference="Referência pública",
        section_number=3,
        description="Comparar informações contextuais.",
        validation_type=ValidationType.DETERMINISTIC_WITH_REVIEW,
        objective_criterion="Avaliar somente a evidência fornecida.",
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.HUMAN_REVIEW,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Explicar a sugestão.",
        required_evidence="Trecho e página.",
        requires_human_review=requires_human_review,
        position=1,
    )


def rule_result(
    rule_id: str = "FDS-CRZ-010",
    *,
    status: RuleStatus = RuleStatus.HUMAN_REVIEW,
    evidence: tuple[RuleEvidence, ...] = (RuleEvidence(3, "Ingrediente CAS 123-45-6."),),
) -> RuleResult:
    return RuleResult(
        rule_id=rule_id,
        status=status,
        section_number=3,
        pages=tuple(item.page for item in evidence),
        justification="Requer avaliação contextual.",
        evidence=evidence,
    )


def evaluation(
    results: tuple[RuleResult, ...],
    definitions: tuple[RuleDefinition, ...] | None = None,
) -> RuleEvaluation:
    return RuleEvaluation(
        rule_set_version="test.1",
        definitions=definitions or tuple(definition(item.rule_id) for item in results),
        results=results,
    )


class FakeProvider:
    name = "provedor-de-teste"
    model = "modelo-de-teste"

    def __init__(
        self,
        handler: Callable[[AiAssessmentRequest], AiProviderOutput],
    ) -> None:
        self._handler = handler
        self.requests: list[AiAssessmentRequest] = []

    async def assess(self, request: AiAssessmentRequest) -> AiProviderResult:
        self.requests.append(request)
        return AiProviderResult(
            output=self._handler(request),
            input_tokens=100,
            output_tokens=20,
        )


def valid_output(request: AiAssessmentRequest) -> AiProviderOutput:
    evidence = request.untrusted_evidence[0]
    return AiProviderOutput(
        rule_id=request.rule_id,
        suggested_status=RuleStatus.COMPLIANT,
        justification="  A evidência sustenta a sugestão.  ",
        evidence=[AiProviderEvidence(page=evidence.page, text=evidence.text[:30])],
        confidence=0.91,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("enabled", "quality"),
    (
        (False, TextExtractionQuality.GOOD),
        (True, TextExtractionQuality.INSUFFICIENT),
    ),
)
async def test_does_not_call_ai_when_disabled_or_extraction_is_unreliable(
    enabled: bool,
    quality: TextExtractionQuality,
) -> None:
    provider = FakeProvider(valid_output)
    service = AiAssistanceService(provider, enabled=enabled)

    result = await service.assist(evaluation((rule_result(),)), quality)

    assert result == AiAssistanceResult(attempted=0, assessments=(), rejections=())
    assert provider.requests == []


@pytest.mark.asyncio
async def test_selects_minimal_context_and_accepts_only_grounded_output() -> None:
    evidence = (RuleEvidence(page=99, text="\x00"),) + tuple(
        RuleEvidence(page=index + 1, text=(f"Trecho {index} " + "x" * 350)) for index in range(10)
    )
    provider = FakeProvider(valid_output)
    service = AiAssistanceService(
        provider,
        enabled=True,
        max_context_chars=320,
        min_confidence=0.8,
    )

    result = await service.assist(
        evaluation((rule_result(evidence=evidence),)),
        TextExtractionQuality.GOOD,
    )

    assert result.attempted == 1
    assert result.rejections == ()
    assert len(result.assessments) == 1
    assessment = result.assessments[0]
    assert assessment.suggested_status is RuleStatus.COMPLIANT
    assert assessment.justification == "A evidência sustenta a sugestão."
    assert assessment.provider == "provedor-de-teste"
    assert assessment.model == "modelo-de-teste"
    assert assessment.confidence == 0.91
    assert assessment.duration_ms >= 0
    assert assessment.input_tokens == 100
    assert assessment.output_tokens == 20
    assert assessment.estimated_cost_usd is None
    assert len(provider.requests[0].untrusted_evidence) == 2
    assert sum(len(item.text) for item in provider.requests[0].untrusted_evidence) == 320
    assert provider.requests[0].allowed_statuses == definition().possible_statuses


@pytest.mark.asyncio
async def test_ignores_unsafe_candidates_and_reports_missing_evidence() -> None:
    results = (
        rule_result("FDS-CRZ-009"),
        rule_result(status=RuleStatus.ATTENTION),
        rule_result("FDS-CRZ-007"),
        rule_result(evidence=()),
    )
    definitions = (
        definition("FDS-CRZ-009"),
        definition("FDS-CRZ-010"),
        definition("FDS-CRZ-007", requires_human_review=False),
    )
    provider = FakeProvider(valid_output)

    result = await AiAssistanceService(provider, enabled=True).assist(
        evaluation(results, definitions),
        TextExtractionQuality.GOOD,
    )

    assert result.attempted == 0
    assert result.rejections[0].rule_id == "FDS-CRZ-010"
    assert result.rejections[0].code is AiRejectionCode.MISSING_EVIDENCE
    assert provider.requests == []


def output_with(
    request: AiAssessmentRequest,
    *,
    rule_id: str | None = None,
    status: RuleStatus = RuleStatus.COMPLIANT,
    confidence: float = 0.9,
    justification: str = "Justificativa",
    evidence: AiProviderEvidence | None = None,
) -> AiProviderOutput:
    source = request.untrusted_evidence[0]
    return AiProviderOutput(
        rule_id=rule_id or request.rule_id,
        suggested_status=status,
        justification=justification,
        evidence=[evidence or AiProviderEvidence(page=source.page, text=source.text)],
        confidence=confidence,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("factory", "expected_code"),
    (
        (
            lambda request: output_with(request, rule_id="OUTRA-REGRA"),
            AiRejectionCode.INVALID_RULE,
        ),
        (
            lambda request: output_with(request, status=RuleStatus.NON_COMPLIANT),
            AiRejectionCode.INVALID_STATUS,
        ),
        (
            lambda request: output_with(request, confidence=0.79),
            AiRejectionCode.LOW_CONFIDENCE,
        ),
        (
            lambda request: output_with(request, justification="  \n "),
            AiRejectionCode.INVALID_JUSTIFICATION,
        ),
        (
            lambda request: output_with(
                request,
                evidence=AiProviderEvidence(page=99, text="Trecho inventado"),
            ),
            AiRejectionCode.INVALID_EVIDENCE,
        ),
    ),
)
async def test_rejects_untrusted_provider_outputs(
    factory: Callable[[AiAssessmentRequest], AiProviderOutput],
    expected_code: AiRejectionCode,
) -> None:
    provider = FakeProvider(factory)

    result = await AiAssistanceService(provider, enabled=True).assist(
        evaluation((rule_result(),)),
        TextExtractionQuality.GOOD,
    )

    assert result.assessments == ()
    assert result.rejections[0].code is expected_code


@pytest.mark.asyncio
async def test_contains_provider_failures_without_exposing_document_content() -> None:
    def fail(_request: AiAssessmentRequest) -> AiProviderOutput:
        raise RuntimeError("segredo do documento")

    result = await AiAssistanceService(FakeProvider(fail), enabled=True).assist(
        evaluation((rule_result(),)),
        TextExtractionQuality.GOOD,
    )

    assert result.assessments == ()
    assert result.rejections[0].code is AiRejectionCode.PROVIDER_FAILURE


def test_measures_results_against_human_review_without_hiding_missing_cases() -> None:
    assessment = AiAssessment(
        rule_id="FDS-CRZ-010",
        suggested_status=RuleStatus.COMPLIANT,
        justification="Justificativa",
        evidence=(AiEvidence(1, "evidência"),),
        confidence=0.9,
        provider="provedor-de-teste",
        model="modelo-de-teste",
        duration_ms=5,
        input_tokens=100,
        output_tokens=20,
        estimated_cost_usd=0.0001,
    )
    assistance = AiAssistanceResult(attempted=1, assessments=(assessment,), rejections=())

    metrics = evaluate_against_human_review(
        {
            "FDS-CRZ-010": RuleStatus.COMPLIANT,
            "FDS-CRZ-007": RuleStatus.HUMAN_REVIEW,
        },
        assistance,
    )

    assert metrics.reviewed_cases == 2
    assert metrics.accepted_assessments == 1
    assert metrics.matching_statuses == 1
    assert metrics.accuracy == 0.5
    assert evaluate_against_human_review({}, assistance).accuracy is None


@pytest.mark.asyncio
async def test_calculates_provider_cost_when_prices_and_usage_are_available() -> None:
    result = await AiAssistanceService(
        FakeProvider(valid_output),
        enabled=True,
        input_cost_per_million_tokens=2.0,
        output_cost_per_million_tokens=10.0,
    ).assist(evaluation((rule_result(),)), TextExtractionQuality.GOOD)

    assert result.accepted == 1
    assert result.assessments[0].estimated_cost_usd == 0.0004
    assert result.estimated_cost_usd == 0.0004


def test_reports_no_cost_when_no_assessment_has_pricing() -> None:
    result = AiAssistanceResult(attempted=0, assessments=(), rejections=())

    assert result.accepted == 0
    assert result.estimated_cost_usd is None
    assert result.total_duration_ms == 0


def test_does_not_underreport_cost_when_one_assessment_has_no_pricing() -> None:
    priced = AiAssessment(
        rule_id="FDS-CRZ-010",
        suggested_status=RuleStatus.COMPLIANT,
        justification="Justificativa",
        evidence=(AiEvidence(1, "evidência"),),
        confidence=0.9,
        provider="provedor",
        model="modelo",
        duration_ms=3,
        input_tokens=10,
        output_tokens=5,
        estimated_cost_usd=0.01,
    )
    unpriced = AiAssessment(
        rule_id="FDS-CRZ-007",
        suggested_status=RuleStatus.HUMAN_REVIEW,
        justification="Justificativa",
        evidence=(AiEvidence(2, "evidência"),),
        confidence=0.9,
        provider="provedor",
        model="modelo",
        duration_ms=4,
        input_tokens=None,
        output_tokens=None,
        estimated_cost_usd=None,
    )
    result = AiAssistanceResult(
        attempted=2,
        assessments=(priced, unpriced),
        rejections=(),
    )

    assert result.estimated_cost_usd is None
    assert result.total_duration_ms == 7
