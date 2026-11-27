import math
from collections.abc import Sequence
from typing import Any

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from app.modules.analyses.domain import (
    EncryptedPdfError,
    ExtractedPage,
    ExtractedPdf,
    InvalidPdfError,
    PageExtractionStatus,
    PageLimitExceededError,
    TextBlock,
    TextExtractionFailedError,
    TextPosition,
    UnsupportedMediaTypeError,
)
from app.modules.analyses.multipart import InMemoryPdfUpload
from app.modules.analyses.processing.ocr import OcrEngine, OcrPageResult, TesseractOcrEngine
from app.modules.analyses.processing.quality import (
    MIN_USEFUL_CHARACTERS_PER_PAGE,
    assess_extraction_quality,
)
from app.modules.analyses.processing.text import normalize_text

PDF_PROCESSING_ERRORS = (PyPdfError, OSError, ValueError, TypeError, RecursionError)


class PdfProcessor:
    def __init__(self, ocr_engine: OcrEngine | None = None) -> None:
        self._ocr_engine = ocr_engine or TesseractOcrEngine()

    def process(
        self,
        upload: InMemoryPdfUpload,
        *,
        max_pages: int,
        ocr_enabled: bool = True,
        ocr_dpi: int = 300,
        ocr_language: str = "por",
        ocr_page_timeout_seconds: float = 20,
        ocr_min_confidence: float = 0.75,
    ) -> ExtractedPdf:
        stream = upload.stream
        stream.seek(0)
        if stream.read(5) != b"%PDF-":
            raise UnsupportedMediaTypeError
        stream.seek(0)

        pdf_bytes = stream.getvalue()
        try:
            reader = PdfReader(stream, strict=True)
        except PDF_PROCESSING_ERRORS as exc:
            raise InvalidPdfError from exc

        try:
            if reader.is_encrypted:
                raise EncryptedPdfError
            page_count = len(reader.pages)
            if page_count == 0:
                raise InvalidPdfError
            if page_count > max_pages:
                raise PageLimitExceededError(max_pages)
            pages = tuple(
                self._extract_page(page, number)
                for number, page in enumerate(reader.pages, start=1)
            )
        except EncryptedPdfError:
            raise
        except (InvalidPdfError, PageLimitExceededError):
            raise
        except PDF_PROCESSING_ERRORS as exc:
            raise InvalidPdfError from exc
        finally:
            reader.close()

        if ocr_enabled:
            pages = self._apply_ocr(
                pdf_bytes,
                pages,
                dpi=ocr_dpi,
                language=ocr_language,
                timeout_seconds=ocr_page_timeout_seconds,
            )
        if all(page.status is PageExtractionStatus.FAILED for page in pages):
            raise TextExtractionFailedError
        quality, warnings = assess_extraction_quality(pages, ocr_min_confidence=ocr_min_confidence)
        return ExtractedPdf(
            size_bytes=upload.size_bytes,
            pages=pages,
            text_extraction_quality=quality,
            warnings=warnings,
            ocr_min_confidence=ocr_min_confidence,
        )

    def _apply_ocr(
        self,
        pdf_bytes: bytes,
        pages: tuple[ExtractedPage, ...],
        *,
        dpi: int,
        language: str,
        timeout_seconds: float,
    ) -> tuple[ExtractedPage, ...]:
        targets = tuple(
            page.number - 1
            for page in pages
            if page.status is not PageExtractionStatus.EXTRACTED
            or len(page.text) < MIN_USEFUL_CHARACTERS_PER_PAGE
        )
        if not targets:
            return pages
        try:
            recognized = self._ocr_engine.recognize(
                pdf_bytes,
                targets,
                dpi=dpi,
                language=language,
                timeout_seconds=timeout_seconds,
            )
        except (OSError, ValueError):
            recognized = {}
        return tuple(
            self._merge_ocr_page(page, recognized.get(page.number - 1))
            if page.number - 1 in targets
            else page
            for page in pages
        )

    @staticmethod
    def _merge_ocr_page(page: ExtractedPage, result: OcrPageResult | None) -> ExtractedPage:
        if result is None or not result.text:
            return ExtractedPage(
                number=page.number,
                text=page.text,
                blocks=page.blocks,
                status=page.status,
                ocr_attempted=True,
            )
        lines = tuple(
            TextBlock(text=line, position=None) for line in result.text.splitlines() if line.strip()
        )
        return ExtractedPage(
            number=page.number,
            text=result.text,
            blocks=lines,
            status=PageExtractionStatus.OCR_EXTRACTED,
            ocr_attempted=True,
            ocr_confidence=result.confidence,
        )

    def _extract_page(self, page: Any, number: int) -> ExtractedPage:
        blocks: list[TextBlock] = []

        def visit_text(
            text: str,
            current_matrix: Sequence[float],
            text_matrix: Sequence[float],
            _font: object,
            font_size: float,
        ) -> None:
            normalized = normalize_text(text)
            if not normalized:
                return
            blocks.append(
                TextBlock(
                    text=normalized,
                    position=self._text_position(current_matrix, text_matrix, font_size),
                )
            )

        try:
            extracted = page.extract_text(visitor_text=visit_text) or ""
            normalized = normalize_text(extracted)
        except PDF_PROCESSING_ERRORS:
            return ExtractedPage(
                number=number,
                text="",
                blocks=(),
                status=PageExtractionStatus.FAILED,
            )

        status = PageExtractionStatus.EXTRACTED if normalized else PageExtractionStatus.EMPTY
        return ExtractedPage(
            number=number,
            text=normalized,
            blocks=tuple(blocks),
            status=status,
        )

    @staticmethod
    def _text_position(
        current_matrix: Sequence[float],
        text_matrix: Sequence[float],
        font_size: float,
    ) -> TextPosition | None:
        if len(current_matrix) < 6 or len(text_matrix) < 6:
            return None
        x = (
            text_matrix[4] * current_matrix[0]
            + text_matrix[5] * current_matrix[2]
            + current_matrix[4]
        )
        y = (
            text_matrix[4] * current_matrix[1]
            + text_matrix[5] * current_matrix[3]
            + current_matrix[5]
        )
        coordinates = (x, y, font_size)
        if not all(math.isfinite(value) for value in coordinates):
            return None
        return TextPosition(
            x=round(x, 3),
            y=round(y, 3),
            font_size=round(font_size, 3),
        )
