from dataclasses import dataclass
from enum import StrEnum

from app.modules.rules.domain import RuleStatus


class AiRejectionCode(StrEnum):
    MISSING_EVIDENCE = "missing_evidence"
    PROVIDER_FAILURE = "provider_failure"
    INVALID_RULE = "invalid_rule"
    INVALID_STATUS = "invalid_status"
    INVALID_EVIDENCE = "invalid_evidence"
    INVALID_JUSTIFICATION = "invalid_justification"
    LOW_CONFIDENCE = "low_confidence"


@dataclass(frozen=True, slots=True)
class AiEvidence:
    page: int
    text: str


@dataclass(frozen=True, slots=True)
class AiAssessmentRequest:
    rule_id: str
    requirement: str
    objective_criterion: str
    allowed_statuses: tuple[RuleStatus, ...]
    untrusted_evidence: tuple[AiEvidence, ...]


@dataclass(frozen=True, slots=True)
class AiAssessment:
    rule_id: str
    suggested_status: RuleStatus
    justification: str
    evidence: tuple[AiEvidence, ...]
    confidence: float
    provider: str
    model: str
    duration_ms: int
    input_tokens: int | None
    output_tokens: int | None
    estimated_cost_usd: float | None


@dataclass(frozen=True, slots=True)
class AiRejection:
    rule_id: str
    code: AiRejectionCode
    duration_ms: int = 0


@dataclass(frozen=True, slots=True)
class AiAssistanceResult:
    attempted: int
    assessments: tuple[AiAssessment, ...]
    rejections: tuple[AiRejection, ...]

    @property
    def accepted(self) -> int:
        return len(self.assessments)

    @property
    def estimated_cost_usd(self) -> float | None:
        if not self.assessments or any(
            item.estimated_cost_usd is None for item in self.assessments
        ):
            return None
        return round(
            sum(item.estimated_cost_usd or 0 for item in self.assessments),
            8,
        )

    @property
    def total_duration_ms(self) -> int:
        return sum(item.duration_ms for item in self.assessments) + sum(
            item.duration_ms for item in self.rejections
        )


@dataclass(frozen=True, slots=True)
class AiEvaluationMetrics:
    reviewed_cases: int
    accepted_assessments: int
    matching_statuses: int

    @property
    def accuracy(self) -> float | None:
        if self.reviewed_cases == 0:
            return None
        return round(self.matching_statuses / self.reviewed_cases, 4)
