from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.ai.domain import AiRejectionCode
from app.modules.analyses.domain import TextExtractionQuality
from app.modules.rules.domain import RuleFieldStatus, RuleStatus


class ValidatedDocumentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    size_bytes: int = Field(ge=1)
    page_count: int = Field(ge=1)
    text_extraction_quality: TextExtractionQuality
    text_page_count: int = Field(ge=0)
    empty_page_count: int = Field(ge=0)
    failed_page_count: int = Field(ge=0)
    ocr_attempted_page_count: int = Field(ge=0)
    ocr_page_count: int = Field(ge=0)
    low_confidence_ocr_page_count: int = Field(ge=0)
    ocr_average_confidence: float | None = Field(default=None, ge=0, le=1)


class ExtractionWarningResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1)
    message: str = Field(min_length=1)
    pages: list[int]


class DetectedSectionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    number: int = Field(ge=1, le=16)
    displayed_number: str = Field(min_length=1)
    title: str = Field(min_length=1)
    start_page: int = Field(ge=1)
    end_page: int = Field(ge=1)
    numbering_matches: bool


class AnalysisSummaryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int = Field(ge=0)
    conformity_percent: float = Field(
        ge=0,
        le=100,
        description=(
            "Percentual de regras com status conforme entre todas as regras executadas; "
            "não é certificação da FDS."
        ),
    )
    conforme: int = Field(ge=0)
    nao_conforme: int = Field(ge=0)
    atencao: int = Field(ge=0)
    revisao_humana: int = Field(ge=0)
    nao_avaliavel: int = Field(ge=0)


class FindingEvidenceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1)
    text: str = Field(min_length=1, max_length=300)
    source_text: str = Field(min_length=1, max_length=300)
    found: str = Field(min_length=1, max_length=300)
    expected: str | None = Field(default=None, min_length=1, max_length=300)
    correction: str | None = Field(default=None, min_length=1, max_length=500)
    bounding_box: tuple[float, float, float, float] | None


class AnalysisFieldResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field_id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    status: RuleFieldStatus
    page: int | None = Field(default=None, ge=1)
    evidence: str | None = Field(default=None, min_length=1, max_length=300)
    correction: str | None = Field(default=None, min_length=1, max_length=500)
    bounding_box: tuple[float, float, float, float] | None = None


class AnalysisFindingResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(min_length=1)
    status: RuleStatus
    section_number: int | None = Field(default=None, ge=1, le=16)
    requirement: str = Field(min_length=1)
    normative_reference: str = Field(min_length=1)
    message: str = Field(min_length=1)
    correction: str | None = Field(default=None, min_length=1, max_length=1000)
    evidence: list[FindingEvidenceResponse]
    fields: list[AnalysisFieldResponse]
    confidence: float | None = Field(default=None, ge=0, le=1)


class AiAssessmentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(min_length=1)
    suggested_status: RuleStatus
    justification: str = Field(min_length=1, max_length=1000)
    evidence: list[FindingEvidenceResponse] = Field(min_length=1, max_length=8)
    confidence: float = Field(ge=0, le=1)
    provider: str = Field(min_length=1)
    model: str = Field(min_length=1)
    duration_ms: int = Field(ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    estimated_cost_usd: float | None = Field(default=None, ge=0)


class AiRejectionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(min_length=1)
    code: AiRejectionCode
    duration_ms: int = Field(ge=0)


class AiAssistanceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool
    attempted: int = Field(ge=0)
    accepted: int = Field(ge=0)
    estimated_cost_usd: float | None = Field(default=None, ge=0)
    assessments: list[AiAssessmentResponse]
    rejections: list[AiRejectionResponse]


class AnalysisResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    api_version: Literal["v1"] = "v1"
    rule_set_version: str = Field(min_length=1)
    overall_status: RuleStatus
    summary: AnalysisSummaryResponse
    document: ValidatedDocumentResponse
    sections: list[DetectedSectionResponse]
    findings: list[AnalysisFindingResponse]
    warnings: list[ExtractionWarningResponse]
    ai_assistance: AiAssistanceResponse
