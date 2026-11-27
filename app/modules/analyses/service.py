import asyncio

from fastapi import Request

from app.modules.ai.domain import AiAssistanceResult
from app.modules.ai.service import AiAssistanceService
from app.modules.analyses.domain import AnalysisResult, AnalysisTimeoutError
from app.modules.analyses.multipart import InMemoryMultipartReader, InMemoryPdfUpload
from app.modules.analyses.processing.evidence import EvidenceLocator
from app.modules.analyses.processing.pdf import PdfProcessor
from app.modules.analyses.processing.sections import SectionAnalyzer
from app.modules.analyses.report import AnalysisReportBuilder
from app.modules.analyses.review_pdf import ReviewPdfBuilder
from app.modules.rules.service import RuleService
from app.shared.config import Settings


class AnalysisService:
    def __init__(
        self,
        processor: PdfProcessor | None = None,
        section_analyzer: SectionAnalyzer | None = None,
        evidence_locator: EvidenceLocator | None = None,
        review_pdf_builder: ReviewPdfBuilder | None = None,
        ai_service: AiAssistanceService | None = None,
    ) -> None:
        self._processor = processor or PdfProcessor()
        self._section_analyzer = section_analyzer or SectionAnalyzer()
        self._evidence_locator = evidence_locator or EvidenceLocator()
        self._review_pdf_builder = review_pdf_builder or ReviewPdfBuilder()
        self._ai_service = ai_service

    async def analyze_upload(
        self,
        request: Request,
        settings: Settings,
        rule_service: RuleService,
    ) -> AnalysisResult:
        upload: InMemoryPdfUpload | None = None
        reader = InMemoryMultipartReader(
            max_file_size=settings.pdf_max_size_bytes,
            max_overhead_size=settings.multipart_max_overhead_bytes,
        )
        try:
            async with asyncio.timeout(settings.analysis_timeout_seconds):
                upload = await reader.read(request)
                return await self._analyze(upload, settings, rule_service)
        except TimeoutError as exc:
            raise AnalysisTimeoutError from exc
        finally:
            if upload is not None:
                upload.close()

    async def build_review_pdf(
        self,
        request: Request,
        settings: Settings,
        rule_service: RuleService,
    ) -> bytes:
        upload: InMemoryPdfUpload | None = None
        reader = InMemoryMultipartReader(
            max_file_size=settings.pdf_max_size_bytes,
            max_overhead_size=settings.multipart_max_overhead_bytes,
        )
        try:
            async with asyncio.timeout(settings.analysis_timeout_seconds):
                upload = await reader.read(request)
                result = await self._analyze(upload, settings, rule_service)
                report = AnalysisReportBuilder().build(result)
                return await asyncio.to_thread(
                    self._review_pdf_builder.build,
                    upload.stream.getvalue(),
                    report,
                )
        except TimeoutError as exc:
            raise AnalysisTimeoutError from exc
        finally:
            if upload is not None:
                upload.close()

    async def _analyze(
        self,
        upload: InMemoryPdfUpload,
        settings: Settings,
        rule_service: RuleService,
    ) -> AnalysisResult:
        document = await asyncio.to_thread(
            self._processor.process,
            upload,
            max_pages=settings.pdf_max_pages,
            ocr_enabled=settings.ocr_enabled,
            ocr_dpi=settings.ocr_dpi,
            ocr_language=settings.ocr_language,
            ocr_page_timeout_seconds=settings.ocr_page_timeout_seconds,
            ocr_min_confidence=settings.ocr_min_confidence,
        )
        structure = await asyncio.to_thread(self._section_analyzer.analyze, document)
        rules = await rule_service.evaluate(document, structure)
        rules = await asyncio.to_thread(
            self._evidence_locator.locate,
            upload.stream.getvalue(),
            rules,
        )
        ai_assistance = (
            await self._ai_service.assist(rules, document.text_extraction_quality)
            if self._ai_service is not None
            else AiAssistanceResult(attempted=0, assessments=(), rejections=())
        )
        return AnalysisResult(
            document=document,
            structure=structure,
            rules=rules,
            ai_assistance=ai_assistance,
        )
