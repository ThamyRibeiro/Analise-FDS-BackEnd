from fastapi import APIRouter, Request, Response, status

from app.modules.analyses.dependencies import AnalysisAccessDependency
from app.modules.analyses.domain import (
    AnalysisTimeoutError,
    EncryptedPdfError,
    InvalidMultipartError,
    InvalidPdfError,
    MultipleFilesError,
    PageLimitExceededError,
    PdfTooLargeError,
    TextExtractionFailedError,
    UnsupportedMediaTypeError,
)
from app.modules.analyses.report import AnalysisReportBuilder
from app.modules.analyses.schemas import (
    AiAssessmentResponse,
    AiAssistanceResponse,
    AiRejectionResponse,
    AnalysisFieldResponse,
    AnalysisFindingResponse,
    AnalysisResponse,
    AnalysisSummaryResponse,
    DetectedSectionResponse,
    ExtractionWarningResponse,
    FindingEvidenceResponse,
    ValidatedDocumentResponse,
)
from app.modules.analyses.service import AnalysisService
from app.modules.auth.dependencies import SessionDependency
from app.modules.rules.domain import RuleConfigurationError
from app.modules.rules.repository import RuleRepository
from app.modules.rules.service import RuleService
from app.shared.config import Settings
from app.shared.errors import AppError

router = APIRouter(prefix="/analyses", tags=["analyses"])

UPLOAD_REQUEST_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["file"],
                    "properties": {"file": {"type": "string", "format": "binary"}},
                    "additionalProperties": False,
                }
            }
        },
    }
}

_EXPECTED_ANALYSIS_ERRORS = (
    InvalidMultipartError,
    MultipleFilesError,
    PdfTooLargeError,
    UnsupportedMediaTypeError,
    InvalidPdfError,
    EncryptedPdfError,
    PageLimitExceededError,
    AnalysisTimeoutError,
    TextExtractionFailedError,
    RuleConfigurationError,
)


def _as_app_error(exc: Exception) -> AppError:
    if isinstance(exc, InvalidMultipartError):
        return AppError(
            code="INVALID_MULTIPART",
            message="A requisição de upload é inválida.",
            status_code=400,
        )
    if isinstance(exc, MultipleFilesError):
        return AppError(
            code="MULTIPLE_FILES_NOT_ALLOWED",
            message="Envie exatamente um arquivo PDF.",
            status_code=400,
        )
    if isinstance(exc, PdfTooLargeError):
        return AppError(
            code="PDF_TOO_LARGE",
            message="O PDF excede o limite permitido.",
            status_code=413,
            details={"max_size_bytes": exc.max_size_bytes},
        )
    if isinstance(exc, UnsupportedMediaTypeError):
        return AppError(
            code="UNSUPPORTED_MEDIA_TYPE",
            message="O arquivo enviado não é um PDF compatível.",
            status_code=415,
        )
    if isinstance(exc, InvalidPdfError):
        return AppError(
            code="INVALID_PDF",
            message="A estrutura do PDF é inválida ou está corrompida.",
            status_code=422,
        )
    if isinstance(exc, EncryptedPdfError):
        return AppError(
            code="ENCRYPTED_PDF",
            message="PDFs protegidos por senha não são aceitos.",
            status_code=422,
        )
    if isinstance(exc, PageLimitExceededError):
        return AppError(
            code="PAGE_LIMIT_EXCEEDED",
            message="O PDF excede o limite de páginas.",
            status_code=422,
            details={"max_pages": exc.max_pages},
        )
    if isinstance(exc, AnalysisTimeoutError):
        return AppError(
            code="ANALYSIS_TIMEOUT",
            message="A validação do PDF excedeu o tempo permitido.",
            status_code=504,
        )
    if isinstance(exc, TextExtractionFailedError):
        return AppError(
            code="TEXT_EXTRACTION_FAILED",
            message="Não foi possível extrair o conteúdo do PDF.",
            status_code=422,
        )
    return AppError(
        code="RULES_NOT_CONFIGURED",
        message="O conjunto de regras não está disponível.",
        status_code=503,
    )


@router.post(
    "",
    response_model=AnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Recebe, extrai e identifica as seções de uma FDS sem persistir o documento",
    openapi_extra=UPLOAD_REQUEST_BODY,
)
async def validate_analysis_upload(
    request: Request,
    session: SessionDependency,
    _analysis_access: AnalysisAccessDependency,
) -> AnalysisResponse:
    settings: Settings = request.app.state.settings
    service: AnalysisService = request.app.state.analysis_service
    rule_service = RuleService(RuleRepository(session))
    try:
        result = await service.analyze_upload(request, settings, rule_service)
    except _EXPECTED_ANALYSIS_ERRORS as exc:
        raise _as_app_error(exc) from exc

    report = AnalysisReportBuilder().build(result)
    return AnalysisResponse(
        rule_set_version=result.rules.rule_set_version,
        overall_status=report.overall_status,
        summary=AnalysisSummaryResponse(
            total=report.summary.total,
            conformity_percent=report.summary.conformity_percent,
            conforme=report.summary.compliant,
            nao_conforme=report.summary.non_compliant,
            atencao=report.summary.attention,
            revisao_humana=report.summary.human_review,
            nao_avaliavel=report.summary.not_evaluable,
        ),
        document=ValidatedDocumentResponse(
            size_bytes=result.document.size_bytes,
            page_count=result.document.page_count,
            text_extraction_quality=result.document.text_extraction_quality,
            text_page_count=result.document.text_page_count,
            empty_page_count=result.document.empty_page_count,
            failed_page_count=result.document.failed_page_count,
            ocr_attempted_page_count=result.document.ocr_attempted_page_count,
            ocr_page_count=result.document.ocr_page_count,
            low_confidence_ocr_page_count=(result.document.low_confidence_ocr_page_count),
            ocr_average_confidence=result.document.ocr_average_confidence,
        ),
        sections=[
            DetectedSectionResponse(
                number=section.number,
                displayed_number=section.displayed_number,
                title=section.title,
                start_page=section.start_page,
                end_page=section.end_page,
                numbering_matches=section.numbering_matches,
            )
            for section in result.structure.sections
        ],
        findings=[
            AnalysisFindingResponse(
                rule_id=finding.rule_id,
                status=finding.status,
                section_number=finding.section_number,
                requirement=finding.requirement,
                normative_reference=finding.normative_reference,
                message=finding.message,
                correction=finding.correction,
                evidence=[
                    FindingEvidenceResponse(
                        page=evidence.page,
                        text=evidence.text,
                        source_text=evidence.source_text,
                        found=evidence.found,
                        expected=evidence.expected,
                        correction=evidence.correction,
                        bounding_box=evidence.bounding_box,
                    )
                    for evidence in finding.evidence
                ],
                fields=[
                    AnalysisFieldResponse(
                        field_id=field.field_id,
                        label=field.label,
                        status=field.status,
                        page=field.page,
                        evidence=field.evidence,
                        correction=field.correction,
                        bounding_box=field.bounding_box,
                    )
                    for field in finding.fields
                ],
                confidence=finding.confidence,
            )
            for finding in report.findings
        ],
        warnings=[
            ExtractionWarningResponse(
                code=warning.code,
                message=warning.message,
                pages=list(warning.pages),
            )
            for warning in result.document.warnings
        ],
        ai_assistance=AiAssistanceResponse(
            enabled=settings.ai_enabled,
            attempted=result.ai_assistance.attempted,
            accepted=result.ai_assistance.accepted,
            estimated_cost_usd=result.ai_assistance.estimated_cost_usd,
            assessments=[
                AiAssessmentResponse(
                    rule_id=assessment.rule_id,
                    suggested_status=assessment.suggested_status,
                    justification=assessment.justification,
                    evidence=[
                        FindingEvidenceResponse(
                            page=evidence.page,
                            text=evidence.text,
                            source_text=evidence.text,
                            found=evidence.text,
                            expected=None,
                            correction=None,
                            bounding_box=None,
                        )
                        for evidence in assessment.evidence
                    ],
                    confidence=assessment.confidence,
                    provider=assessment.provider,
                    model=assessment.model,
                    duration_ms=assessment.duration_ms,
                    input_tokens=assessment.input_tokens,
                    output_tokens=assessment.output_tokens,
                    estimated_cost_usd=assessment.estimated_cost_usd,
                )
                for assessment in result.ai_assistance.assessments
            ],
            rejections=[
                AiRejectionResponse(
                    rule_id=rejection.rule_id,
                    code=rejection.code,
                    duration_ms=rejection.duration_ms,
                )
                for rejection in result.ai_assistance.rejections
            ],
        ),
    )


@router.post(
    "/review-pdf",
    response_class=Response,
    status_code=status.HTTP_200_OK,
    summary="Gera uma cópia da FDS com evidências destacadas e relatório de revisão",
    openapi_extra=UPLOAD_REQUEST_BODY,
    responses={
        200: {
            "content": {"application/pdf": {}},
            "description": "PDF original anotado, seguido do relatório de revisão.",
        }
    },
)
async def build_analysis_review_pdf(
    request: Request,
    session: SessionDependency,
    _analysis_access: AnalysisAccessDependency,
) -> Response:
    settings: Settings = request.app.state.settings
    service: AnalysisService = request.app.state.analysis_service
    rule_service = RuleService(RuleRepository(session))
    try:
        pdf = await service.build_review_pdf(request, settings, rule_service)
    except _EXPECTED_ANALYSIS_ERRORS as exc:
        raise _as_app_error(exc) from exc
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="fds-revisada.pdf"',
            "Cache-Control": "no-store",
        },
    )
