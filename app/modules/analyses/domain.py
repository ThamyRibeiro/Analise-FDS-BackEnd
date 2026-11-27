from dataclasses import dataclass
from enum import StrEnum

from app.modules.ai.domain import AiAssistanceResult
from app.modules.rules.domain import RuleEvaluation, RuleFieldStatus, RuleStatus


class AnalysisInputError(Exception):
    """Erro esperado causado pela entrada da análise."""


class InvalidMultipartError(AnalysisInputError):
    pass


class MultipleFilesError(AnalysisInputError):
    pass


class UnsupportedMediaTypeError(AnalysisInputError):
    pass


class InvalidPdfError(AnalysisInputError):
    pass


class EncryptedPdfError(AnalysisInputError):
    pass


class AnalysisTimeoutError(AnalysisInputError):
    pass


class TextExtractionFailedError(AnalysisInputError):
    pass


class PdfTooLargeError(AnalysisInputError):
    def __init__(self, max_size_bytes: int) -> None:
        super().__init__("PDF acima do limite permitido")
        self.max_size_bytes = max_size_bytes


class PageLimitExceededError(AnalysisInputError):
    def __init__(self, max_pages: int) -> None:
        super().__init__("PDF acima do limite de páginas")
        self.max_pages = max_pages


class TextExtractionQuality(StrEnum):
    GOOD = "boa"
    PARTIAL = "parcial"
    INSUFFICIENT = "insuficiente"


class PageExtractionStatus(StrEnum):
    EXTRACTED = "extracted"
    OCR_EXTRACTED = "ocr_extracted"
    EMPTY = "empty"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class TextPosition:
    x: float
    y: float
    font_size: float


@dataclass(frozen=True, slots=True)
class TextBlock:
    text: str
    position: TextPosition | None


@dataclass(frozen=True, slots=True)
class ExtractedPage:
    number: int
    text: str
    blocks: tuple[TextBlock, ...]
    status: PageExtractionStatus
    ocr_attempted: bool = False
    ocr_confidence: float | None = None


@dataclass(frozen=True, slots=True)
class ExtractionWarning:
    code: str
    message: str
    pages: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class SectionTextLine:
    page: int
    text: str


@dataclass(frozen=True, slots=True)
class ExtractedPdf:
    size_bytes: int
    pages: tuple[ExtractedPage, ...]
    text_extraction_quality: TextExtractionQuality
    warnings: tuple[ExtractionWarning, ...]
    ocr_min_confidence: float = 0.75

    @property
    def page_count(self) -> int:
        return len(self.pages)

    @property
    def text_page_count(self) -> int:
        return sum(
            page.status in (PageExtractionStatus.EXTRACTED, PageExtractionStatus.OCR_EXTRACTED)
            for page in self.pages
        )

    @property
    def ocr_attempted_page_count(self) -> int:
        return sum(page.ocr_attempted for page in self.pages)

    @property
    def ocr_page_count(self) -> int:
        return sum(page.status is PageExtractionStatus.OCR_EXTRACTED for page in self.pages)

    @property
    def low_confidence_ocr_page_count(self) -> int:
        return sum(
            page.status is PageExtractionStatus.OCR_EXTRACTED
            and (page.ocr_confidence or 0) < self.ocr_min_confidence
            for page in self.pages
        )

    @property
    def ocr_average_confidence(self) -> float | None:
        confidences = tuple(
            page.ocr_confidence
            for page in self.pages
            if page.status is PageExtractionStatus.OCR_EXTRACTED and page.ocr_confidence is not None
        )
        if not confidences:
            return None
        return round(sum(confidences) / len(confidences), 4)

    @property
    def empty_page_count(self) -> int:
        return sum(page.status is PageExtractionStatus.EMPTY for page in self.pages)

    @property
    def failed_page_count(self) -> int:
        return sum(page.status is PageExtractionStatus.FAILED for page in self.pages)


@dataclass(frozen=True, slots=True)
class DetectedSection:
    number: int
    displayed_number: str
    title: str
    heading: str
    start_page: int
    end_page: int
    content: str
    lines: tuple[SectionTextLine, ...] = ()

    @property
    def numbering_matches(self) -> bool:
        return int(self.displayed_number.split(".", maxsplit=1)[0]) == self.number


@dataclass(frozen=True, slots=True)
class StructuralAnalysis:
    sections: tuple[DetectedSection, ...]
    missing_sections: tuple[int, ...]
    duplicate_sections: tuple[int, ...]
    sections_in_order: bool

    @property
    def detected_section_count(self) -> int:
        return len({section.number for section in self.sections})

    @property
    def numbering_mismatch_count(self) -> int:
        return sum(not section.numbering_matches for section in self.sections)

    @property
    def empty_section_count(self) -> int:
        return sum(not section.content for section in self.sections)


@dataclass(frozen=True, slots=True)
class AnalysisResult:
    document: ExtractedPdf
    structure: StructuralAnalysis
    rules: RuleEvaluation
    ai_assistance: AiAssistanceResult


@dataclass(frozen=True, slots=True)
class AnalysisSummary:
    compliant: int
    non_compliant: int
    attention: int
    human_review: int
    not_evaluable: int

    @property
    def total(self) -> int:
        return (
            self.compliant
            + self.non_compliant
            + self.attention
            + self.human_review
            + self.not_evaluable
        )

    @property
    def conformity_percent(self) -> float:
        return round(100 * self.compliant / self.total, 1) if self.total else 0.0


@dataclass(frozen=True, slots=True)
class FindingEvidence:
    page: int
    text: str
    source_text: str
    found: str
    expected: str | None
    correction: str | None
    bounding_box: tuple[float, float, float, float] | None


@dataclass(frozen=True, slots=True)
class AnalysisFinding:
    rule_id: str
    status: RuleStatus
    section_number: int | None
    requirement: str
    normative_reference: str
    message: str
    correction: str | None
    evidence: tuple[FindingEvidence, ...]
    fields: tuple["AnalysisFieldResult", ...]
    confidence: float | None


@dataclass(frozen=True, slots=True)
class AnalysisFieldResult:
    field_id: str
    label: str
    status: RuleFieldStatus
    page: int | None
    evidence: str | None
    correction: str | None
    bounding_box: tuple[float, float, float, float] | None


@dataclass(frozen=True, slots=True)
class AnalysisReport:
    overall_status: RuleStatus
    summary: AnalysisSummary
    findings: tuple[AnalysisFinding, ...]
