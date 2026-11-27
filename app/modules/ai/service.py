from collections.abc import Mapping
from time import perf_counter

from app.modules.ai.domain import (
    AiAssessment,
    AiAssessmentRequest,
    AiAssistanceResult,
    AiEvaluationMetrics,
    AiEvidence,
    AiRejection,
    AiRejectionCode,
)
from app.modules.ai.provider import AiProvider, AiProviderOutput, AiProviderResult
from app.modules.analyses.domain import TextExtractionQuality
from app.modules.analyses.processing.text import normalize_text
from app.modules.rules.domain import RuleDefinition, RuleEvaluation, RuleResult, RuleStatus

DEFAULT_ELIGIBLE_RULE_IDS = frozenset({"FDS-CRZ-007", "FDS-CRZ-010"})
MAX_EVIDENCE_ITEMS = 8
MAX_EVIDENCE_ITEM_CHARS = 300


class AiAssistanceService:
    def __init__(
        self,
        provider: AiProvider,
        *,
        enabled: bool = False,
        eligible_rule_ids: frozenset[str] = DEFAULT_ELIGIBLE_RULE_IDS,
        max_context_chars: int = 4000,
        min_confidence: float = 0.8,
        input_cost_per_million_tokens: float | None = None,
        output_cost_per_million_tokens: float | None = None,
    ) -> None:
        self._provider = provider
        self._enabled = enabled
        self._eligible_rule_ids = eligible_rule_ids
        self._max_context_chars = max_context_chars
        self._min_confidence = min_confidence
        self._input_cost = input_cost_per_million_tokens
        self._output_cost = output_cost_per_million_tokens

    async def assist(
        self,
        evaluation: RuleEvaluation,
        extraction_quality: TextExtractionQuality,
    ) -> AiAssistanceResult:
        if not self._enabled or extraction_quality is TextExtractionQuality.INSUFFICIENT:
            return AiAssistanceResult(attempted=0, assessments=(), rejections=())

        definitions = {item.rule_id: item for item in evaluation.definitions}
        requests: list[AiAssessmentRequest] = []
        assessments: list[AiAssessment] = []
        rejections: list[AiRejection] = []
        for result in evaluation.results:
            if not self._is_candidate(result, definitions):
                continue
            request = self._build_request(result, definitions[result.rule_id])
            if request is None:
                rejections.append(AiRejection(result.rule_id, AiRejectionCode.MISSING_EVIDENCE))
                continue
            requests.append(request)
        for request in requests:
            started_at = perf_counter()
            try:
                provider_result = await self._provider.assess(request)
            except Exception:
                duration_ms = max(0, round((perf_counter() - started_at) * 1000))
                rejections.append(
                    AiRejection(
                        request.rule_id,
                        AiRejectionCode.PROVIDER_FAILURE,
                        duration_ms,
                    )
                )
                continue
            duration_ms = max(0, round((perf_counter() - started_at) * 1000))
            validated = self._validate_output(request, provider_result, duration_ms)
            if isinstance(validated, AiAssessment):
                assessments.append(validated)
            else:
                rejections.append(validated)
        return AiAssistanceResult(
            attempted=len(requests),
            assessments=tuple(assessments),
            rejections=tuple(rejections),
        )

    def _is_candidate(
        self,
        result: RuleResult,
        definitions: Mapping[str, RuleDefinition],
    ) -> bool:
        definition = definitions.get(result.rule_id)
        return (
            result.rule_id in self._eligible_rule_ids
            and result.status is RuleStatus.HUMAN_REVIEW
            and definition is not None
            and definition.requires_human_review
        )

    def _build_request(
        self,
        result: RuleResult,
        definition: RuleDefinition,
    ) -> AiAssessmentRequest | None:
        evidence = self._limit_evidence(result)
        if not evidence:
            return None
        return AiAssessmentRequest(
            rule_id=result.rule_id,
            requirement=definition.description,
            objective_criterion=definition.objective_criterion,
            allowed_statuses=definition.possible_statuses,
            untrusted_evidence=evidence,
        )

    def _limit_evidence(self, result: RuleResult) -> tuple[AiEvidence, ...]:
        remaining = self._max_context_chars
        selected: list[AiEvidence] = []
        for evidence in result.evidence:
            if remaining <= 0 or len(selected) == MAX_EVIDENCE_ITEMS:
                break
            text = normalize_text(evidence.text)[:MAX_EVIDENCE_ITEM_CHARS]
            text = text[:remaining]
            if not text:
                continue
            selected.append(AiEvidence(page=evidence.page, text=text))
            remaining -= len(text)
        return tuple(selected)

    def _validate_output(
        self,
        request: AiAssessmentRequest,
        provider_result: AiProviderResult,
        duration_ms: int,
    ) -> AiAssessment | AiRejection:
        output: AiProviderOutput = provider_result.output
        if output.rule_id != request.rule_id:
            return AiRejection(request.rule_id, AiRejectionCode.INVALID_RULE, duration_ms)
        if output.suggested_status not in request.allowed_statuses:
            return AiRejection(request.rule_id, AiRejectionCode.INVALID_STATUS, duration_ms)
        if output.confidence < self._min_confidence:
            return AiRejection(request.rule_id, AiRejectionCode.LOW_CONFIDENCE, duration_ms)
        justification = normalize_text(output.justification)
        if not justification:
            return AiRejection(
                request.rule_id,
                AiRejectionCode.INVALID_JUSTIFICATION,
                duration_ms,
            )
        trusted_evidence: list[AiEvidence] = []
        for item in output.evidence:
            text = normalize_text(item.text)
            if not any(
                candidate.page == item.page and text in normalize_text(candidate.text)
                for candidate in request.untrusted_evidence
            ):
                return AiRejection(
                    request.rule_id,
                    AiRejectionCode.INVALID_EVIDENCE,
                    duration_ms,
                )
            trusted_evidence.append(AiEvidence(page=item.page, text=text))
        return AiAssessment(
            rule_id=request.rule_id,
            suggested_status=output.suggested_status,
            justification=justification,
            evidence=tuple(trusted_evidence),
            confidence=output.confidence,
            provider=self._provider.name,
            model=self._provider.model,
            duration_ms=duration_ms,
            input_tokens=provider_result.input_tokens,
            output_tokens=provider_result.output_tokens,
            estimated_cost_usd=self._estimate_cost(provider_result),
        )

    def _estimate_cost(self, result: AiProviderResult) -> float | None:
        if (
            self._input_cost is None
            or self._output_cost is None
            or result.input_tokens is None
            or result.output_tokens is None
        ):
            return None
        cost = (
            result.input_tokens * self._input_cost + result.output_tokens * self._output_cost
        ) / 1_000_000
        return round(cost, 8)


def evaluate_against_human_review(
    expected_statuses: Mapping[str, RuleStatus],
    result: AiAssistanceResult,
) -> AiEvaluationMetrics:
    matches = sum(
        expected_statuses.get(item.rule_id) is item.suggested_status for item in result.assessments
    )
    return AiEvaluationMetrics(
        reviewed_cases=len(expected_statuses),
        accepted_assessments=len(result.assessments),
        matching_statuses=matches,
    )
