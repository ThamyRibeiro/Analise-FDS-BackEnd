import json
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator

from app.modules.ai.domain import AiAssistanceResult
from app.modules.ai.service import DEFAULT_ELIGIBLE_RULE_IDS, AiAssistanceService
from app.modules.analyses.domain import TextExtractionQuality
from app.modules.rules.catalog import initial_rule_set
from app.modules.rules.domain import RuleEvaluation, RuleEvidence, RuleResult, RuleStatus


class AiEvaluationEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1)
    text: str = Field(min_length=1, max_length=300)


class AiEvaluationCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(min_length=1, max_length=100)
    rule_id: str
    expected_status: RuleStatus
    evidence: list[AiEvaluationEvidence] = Field(min_length=1, max_length=8)

    @field_validator("rule_id")
    @classmethod
    def validate_rule_id(cls, value: str) -> str:
        if value not in DEFAULT_ELIGIBLE_RULE_IDS:
            raise ValueError("Caso usa regra não elegível para IA.")
        return value

    @field_validator("expected_status")
    @classmethod
    def validate_expected_status(cls, value: RuleStatus) -> RuleStatus:
        allowed = {RuleStatus.COMPLIANT, RuleStatus.HUMAN_REVIEW, RuleStatus.NOT_EVALUABLE}
        if value not in allowed:
            raise ValueError("Rótulo profissional não é permitido para esta avaliação.")
        return value


@dataclass(frozen=True, slots=True)
class AiBenchmarkMetrics:
    reviewed_cases: int
    accepted_assessments: int
    matching_statuses: int
    rejected_assessments: int
    resolved_cases: int
    accuracy: float
    coverage: float
    resolution_rate: float
    average_latency_ms: float | None
    p95_latency_ms: int | None
    estimated_cost_usd: float | None
    estimated_cost_per_case_usd: float | None


def load_evaluation_cases(path: Path) -> tuple[AiEvaluationCase, ...]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    cases = tuple(TypeAdapter(list[AiEvaluationCase]).validate_python(raw))
    if not cases:
        raise ValueError("A base de avaliação não pode estar vazia.")
    case_ids = tuple(item.case_id for item in cases)
    if len(case_ids) != len(set(case_ids)):
        raise ValueError("A base de avaliação contém case_id duplicado.")
    return cases


async def run_benchmark(
    cases: tuple[AiEvaluationCase, ...],
    service: AiAssistanceService,
) -> AiBenchmarkMetrics:
    if not cases:
        raise ValueError("A avaliação exige ao menos um caso revisado.")
    results = tuple([await _evaluate_case(case, service) for case in cases])
    accepted = tuple(result.assessments[0] for result in results if result.assessments)
    matching = sum(
        bool(result.assessments) and result.assessments[0].suggested_status is case.expected_status
        for case, result in zip(cases, results, strict=True)
    )
    latencies = tuple(result.total_duration_ms for result in results if result.attempted)
    costs = tuple(
        item.estimated_cost_usd for item in accepted if item.estimated_cost_usd is not None
    )
    total = len(cases)
    resolved = sum(item.suggested_status is not RuleStatus.HUMAN_REVIEW for item in accepted)
    total_cost = round(sum(costs), 8) if accepted and len(costs) == len(accepted) else None
    return AiBenchmarkMetrics(
        reviewed_cases=total,
        accepted_assessments=len(accepted),
        matching_statuses=matching,
        rejected_assessments=sum(len(result.rejections) for result in results),
        resolved_cases=resolved,
        accuracy=round(matching / total, 4),
        coverage=round(len(accepted) / total, 4),
        resolution_rate=round(resolved / total, 4),
        average_latency_ms=(round(sum(latencies) / len(latencies), 2) if latencies else None),
        p95_latency_ms=_percentile_95(latencies),
        estimated_cost_usd=total_cost,
        estimated_cost_per_case_usd=(
            round(total_cost / total, 8) if total_cost is not None else None
        ),
    )


def _percentile_95(values: tuple[int, ...]) -> int | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, (95 * len(ordered) + 99) // 100 - 1)
    return ordered[index]


async def _evaluate_case(
    case: AiEvaluationCase,
    service: AiAssistanceService,
) -> AiAssistanceResult:
    definitions = {item.rule_id: item for item in initial_rule_set().definitions}
    definition = definitions[case.rule_id]
    evaluation = RuleEvaluation(
        rule_set_version=definition.rule_set_version,
        definitions=(definition,),
        results=(
            RuleResult(
                rule_id=case.rule_id,
                status=RuleStatus.HUMAN_REVIEW,
                section_number=definition.section_number,
                pages=tuple(item.page for item in case.evidence),
                justification="Caso rotulado para avaliação reproduzível.",
                evidence=tuple(
                    RuleEvidence(page=item.page, text=item.text) for item in case.evidence
                ),
            ),
        ),
    )
    return await service.assist(evaluation, TextExtractionQuality.GOOD)
