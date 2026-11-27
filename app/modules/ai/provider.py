from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field

from app.modules.ai.domain import AiAssessmentRequest
from app.modules.rules.domain import RuleStatus


class AiProviderEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1)
    text: str = Field(min_length=1, max_length=300)


class AiProviderOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(min_length=1)
    suggested_status: RuleStatus
    justification: str = Field(min_length=1, max_length=1000)
    evidence: list[AiProviderEvidence] = Field(min_length=1, max_length=8)
    confidence: float = Field(ge=0, le=1)


@dataclass(frozen=True, slots=True)
class AiProviderResult:
    output: AiProviderOutput
    input_tokens: int | None = None
    output_tokens: int | None = None


class AiProvider(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def model(self) -> str: ...

    async def assess(self, request: AiAssessmentRequest) -> AiProviderResult: ...
