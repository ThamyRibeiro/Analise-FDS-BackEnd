import json
from pathlib import Path

import pytest
from app.modules.ai.domain import AiAssessmentRequest
from app.modules.ai.evaluation import AiEvaluationCase, load_evaluation_cases, run_benchmark
from app.modules.ai.provider import AiProviderEvidence, AiProviderOutput, AiProviderResult
from app.modules.ai.service import AiAssistanceService
from app.modules.rules.domain import RuleStatus
from pydantic import ValidationError


class EvaluationProvider:
    name = "provedor-teste"
    model = "modelo-teste"

    async def assess(self, request: AiAssessmentRequest) -> AiProviderResult:
        evidence = request.untrusted_evidence[0]
        confidence = 0.5 if "rejeitar" in evidence.text else 0.95
        return AiProviderResult(
            output=AiProviderOutput(
                rule_id=request.rule_id,
                suggested_status=RuleStatus.COMPLIANT,
                justification="Sugestão baseada no trecho fornecido.",
                evidence=[AiProviderEvidence(page=evidence.page, text=evidence.text)],
                confidence=confidence,
            ),
            input_tokens=100,
            output_tokens=25,
        )


def evaluation_case(
    case_id: str,
    rule_id: str,
    expected_status: RuleStatus,
    text: str,
) -> AiEvaluationCase:
    return AiEvaluationCase.model_validate(
        {
            "case_id": case_id,
            "rule_id": rule_id,
            "expected_status": expected_status,
            "evidence": [{"page": 2, "text": text}],
        }
    )


def test_loads_valid_unique_evaluation_cases(tmp_path: Path) -> None:
    path = tmp_path / "cases.json"
    path.write_text(
        json.dumps(
            [
                {
                    "case_id": "caso-1",
                    "rule_id": "FDS-CRZ-010",
                    "expected_status": "conforme",
                    "evidence": [{"page": 3, "text": "Trecho revisado."}],
                }
            ]
        ),
        encoding="utf-8",
    )

    cases = load_evaluation_cases(path)

    assert cases[0].case_id == "caso-1"


@pytest.mark.parametrize(
    "contents",
    (
        [],
        [
            {
                "case_id": "duplicado",
                "rule_id": "FDS-CRZ-010",
                "expected_status": "conforme",
                "evidence": [{"page": 1, "text": "A"}],
            },
            {
                "case_id": "duplicado",
                "rule_id": "FDS-CRZ-007",
                "expected_status": "revisao_humana",
                "evidence": [{"page": 2, "text": "B"}],
            },
        ],
    ),
)
def test_rejects_empty_or_duplicate_dataset(tmp_path: Path, contents: object) -> None:
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(contents), encoding="utf-8")

    with pytest.raises(ValueError):
        load_evaluation_cases(path)


@pytest.mark.parametrize(
    ("rule_id", "status"),
    (
        ("FDS-STR-001", "conforme"),
        ("FDS-CRZ-010", "nao_conforme"),
    ),
)
def test_rejects_rule_or_professional_label_outside_ai_scope(
    rule_id: str,
    status: str,
) -> None:
    with pytest.raises(ValidationError):
        AiEvaluationCase.model_validate(
            {
                "case_id": "caso",
                "rule_id": rule_id,
                "expected_status": status,
                "evidence": [{"page": 1, "text": "Trecho"}],
            }
        )


@pytest.mark.asyncio
async def test_benchmark_counts_accuracy_coverage_rejections_latency_and_cost() -> None:
    cases = (
        evaluation_case("caso-1", "FDS-CRZ-010", RuleStatus.COMPLIANT, "Trecho A"),
        evaluation_case("caso-2", "FDS-CRZ-007", RuleStatus.HUMAN_REVIEW, "Trecho B"),
        evaluation_case("caso-3", "FDS-CRZ-010", RuleStatus.COMPLIANT, "rejeitar"),
    )
    service = AiAssistanceService(
        EvaluationProvider(),
        enabled=True,
        input_cost_per_million_tokens=2,
        output_cost_per_million_tokens=4,
    )

    metrics = await run_benchmark(cases, service)

    assert metrics.reviewed_cases == 3
    assert metrics.accepted_assessments == 2
    assert metrics.matching_statuses == 1
    assert metrics.rejected_assessments == 1
    assert metrics.resolved_cases == 2
    assert metrics.accuracy == 0.3333
    assert metrics.coverage == 0.6667
    assert metrics.resolution_rate == 0.6667
    assert metrics.average_latency_ms is not None
    assert metrics.p95_latency_ms is not None
    assert metrics.estimated_cost_usd == 0.0006
    assert metrics.estimated_cost_per_case_usd == 0.0002


@pytest.mark.asyncio
async def test_benchmark_rejects_execution_without_professionally_reviewed_cases() -> None:
    with pytest.raises(ValueError):
        await run_benchmark((), AiAssistanceService(EvaluationProvider(), enabled=True))


@pytest.mark.asyncio
async def test_benchmark_exposes_no_latency_or_cost_when_assistance_is_disabled() -> None:
    cases = (evaluation_case("caso-1", "FDS-CRZ-010", RuleStatus.COMPLIANT, "Trecho"),)

    metrics = await run_benchmark(
        cases,
        AiAssistanceService(EvaluationProvider(), enabled=False),
    )

    assert metrics.accepted_assessments == 0
    assert metrics.accuracy == 0
    assert metrics.coverage == 0
    assert metrics.resolution_rate == 0
    assert metrics.average_latency_ms is None
    assert metrics.p95_latency_ms is None
    assert metrics.estimated_cost_usd is None
    assert metrics.estimated_cost_per_case_usd is None
