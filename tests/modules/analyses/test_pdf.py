import math
from collections.abc import Callable, Sequence
from io import BytesIO

import pytest
from app.modules.analyses.domain import (
    PageExtractionStatus,
    TextExtractionFailedError,
    TextExtractionQuality,
)
from app.modules.analyses.multipart import InMemoryPdfUpload
from app.modules.analyses.processing.ocr import OcrPageResult
from app.modules.analyses.processing.pdf import PdfProcessor
from pypdf.errors import PdfReadError

Visitor = Callable[[str, Sequence[float], Sequence[float], object, float], None]


class TextPage:
    def extract_text(self, *, visitor_text: Visitor) -> str:
        text = "Conteúdo rastreável " + "x" * 100
        visitor_text(text, (1, 0, 0, 1, 10, 20), (1, 0, 0, 1, 3, 4), None, 12)
        visitor_text("Matriz curta", (1,), (1,), None, 10)
        visitor_text(
            "Coordenada inválida",
            (1, 0, 0, 1, math.nan, 0),
            (1, 0, 0, 1, 0, 0),
            None,
            10,
        )
        return text


class FailedPage:
    def extract_text(self, *, visitor_text: Visitor) -> str:
        raise PdfReadError("content stream inválido")


class FakeReader:
    is_encrypted = False

    def __init__(self, pages: list[object]) -> None:
        self.pages = pages
        self.closed = False

    def close(self) -> None:
        self.closed = True


class FakeOcrEngine:
    def __init__(self, results: dict[int, OcrPageResult]) -> None:
        self.results = results
        self.calls: list[tuple[tuple[int, ...], int, str, float]] = []

    def recognize(
        self,
        pdf_bytes: bytes,
        page_indexes: tuple[int, ...],
        *,
        dpi: int,
        language: str,
        timeout_seconds: float,
    ) -> dict[int, OcrPageResult]:
        assert pdf_bytes.startswith(b"%PDF-")
        self.calls.append((page_indexes, dpi, language, timeout_seconds))
        return self.results


class FailingOcrEngine:
    def recognize(
        self,
        pdf_bytes: bytes,
        page_indexes: tuple[int, ...],
        *,
        dpi: int,
        language: str,
        timeout_seconds: float,
    ) -> dict[int, OcrPageResult]:
        raise OSError("OCR indisponível")


def use_reader(monkeypatch: pytest.MonkeyPatch, pages: list[object]) -> FakeReader:
    reader = FakeReader(pages)

    def create_reader(*_args: object, **_kwargs: object) -> FakeReader:
        return reader

    monkeypatch.setattr("app.modules.analyses.processing.pdf.PdfReader", create_reader)
    return reader


def test_extracts_page_text_blocks_and_coordinates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reader = use_reader(monkeypatch, [TextPage()])
    upload = InMemoryPdfUpload(BytesIO(b"%PDF-fake"))

    result = PdfProcessor().process(upload, max_pages=10)

    assert result.text_extraction_quality is TextExtractionQuality.GOOD
    assert result.pages[0].status is PageExtractionStatus.EXTRACTED
    assert result.pages[0].text.startswith("Conteúdo rastreável")
    assert result.pages[0].blocks[0].position is not None
    assert result.pages[0].blocks[0].position.x == 13
    assert result.pages[0].blocks[0].position.y == 24
    assert result.pages[0].blocks[0].position.font_size == 12
    assert result.pages[0].blocks[1].position is None
    assert result.pages[0].blocks[2].position is None
    assert reader.closed is True
    upload.close()


def test_preserves_partial_result_when_only_one_page_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    use_reader(monkeypatch, [TextPage(), FailedPage()])
    upload = InMemoryPdfUpload(BytesIO(b"%PDF-fake"))

    result = PdfProcessor().process(upload, max_pages=10)

    assert result.text_extraction_quality is TextExtractionQuality.PARTIAL
    assert result.failed_page_count == 1
    assert result.warnings[0].code == "PAGE_TEXT_EXTRACTION_FAILED"
    upload.close()


def test_fails_when_no_page_can_be_extracted(monkeypatch: pytest.MonkeyPatch) -> None:
    use_reader(monkeypatch, [FailedPage()])
    upload = InMemoryPdfUpload(BytesIO(b"%PDF-fake"))

    with pytest.raises(TextExtractionFailedError):
        PdfProcessor().process(upload, max_pages=10)

    upload.close()


def test_applies_ocr_only_to_pages_without_useful_native_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    use_reader(monkeypatch, [TextPage(), FailedPage()])
    ocr = FakeOcrEngine(
        {1: OcrPageResult(text="Seção reconhecida por OCR " + "x" * 100, confidence=0.91)}
    )
    upload = InMemoryPdfUpload(BytesIO(b"%PDF-fake"))

    result = PdfProcessor(ocr).process(
        upload,
        max_pages=10,
        ocr_dpi=360,
        ocr_language="por+eng",
        ocr_page_timeout_seconds=7,
    )

    assert ocr.calls == [((1,), 360, "por+eng", 7)]
    assert result.pages[0].status is PageExtractionStatus.EXTRACTED
    assert result.pages[1].status is PageExtractionStatus.OCR_EXTRACTED
    assert result.pages[1].ocr_attempted is True
    assert result.pages[1].ocr_confidence == 0.91
    assert result.pages[1].blocks[0].position is None
    assert result.text_extraction_quality is TextExtractionQuality.GOOD
    assert result.warnings[0].code == "OCR_APPLIED"
    upload.close()


def test_low_confidence_ocr_makes_the_document_not_reliable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    use_reader(monkeypatch, [FailedPage()])
    ocr = FakeOcrEngine({0: OcrPageResult(text="Texto incerto " + "x" * 100, confidence=0.5)})
    upload = InMemoryPdfUpload(BytesIO(b"%PDF-fake"))

    result = PdfProcessor(ocr).process(upload, max_pages=10)

    assert result.text_extraction_quality is TextExtractionQuality.INSUFFICIENT
    assert result.low_confidence_ocr_page_count == 1
    assert [warning.code for warning in result.warnings][:2] == [
        "OCR_APPLIED",
        "OCR_LOW_CONFIDENCE",
    ]
    upload.close()


def test_failed_or_disabled_ocr_preserves_the_native_page_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    use_reader(monkeypatch, [TextPage(), FailedPage()])
    ocr = FakeOcrEngine({})
    upload = InMemoryPdfUpload(BytesIO(b"%PDF-fake"))

    failed = PdfProcessor(ocr).process(upload, max_pages=10)

    assert failed.pages[1].status is PageExtractionStatus.FAILED
    assert failed.pages[1].ocr_attempted is True
    assert [warning.code for warning in failed.warnings[:2]] == [
        "PAGE_TEXT_EXTRACTION_FAILED",
        "OCR_PAGE_FAILED",
    ]
    assert failed.text_extraction_quality is TextExtractionQuality.PARTIAL

    use_reader(monkeypatch, [TextPage(), FailedPage()])
    disabled = PdfProcessor(ocr).process(upload, max_pages=10, ocr_enabled=False)

    assert disabled.pages[1].ocr_attempted is False
    assert len(ocr.calls) == 1
    upload.close()


def test_handles_an_unavailable_ocr_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    use_reader(monkeypatch, [TextPage(), FailedPage()])
    upload = InMemoryPdfUpload(BytesIO(b"%PDF-fake"))

    result = PdfProcessor(FailingOcrEngine()).process(upload, max_pages=10)

    assert result.pages[1].ocr_attempted is True
    assert result.pages[1].status is PageExtractionStatus.FAILED
    upload.close()
