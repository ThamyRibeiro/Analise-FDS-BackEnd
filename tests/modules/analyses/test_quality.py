from app.modules.analyses.domain import (
    ExtractedPage,
    ExtractedPdf,
    PageExtractionStatus,
    TextExtractionQuality,
)
from app.modules.analyses.processing.quality import assess_extraction_quality


def page(
    number: int,
    text: str,
    status: PageExtractionStatus,
    *,
    ocr_attempted: bool = False,
    ocr_confidence: float | None = None,
) -> ExtractedPage:
    return ExtractedPage(
        number=number,
        text=text,
        blocks=(),
        status=status,
        ocr_attempted=ocr_attempted,
        ocr_confidence=ocr_confidence,
    )


def test_classifies_complete_extraction_as_good() -> None:
    pages = (
        page(1, "a" * 100, PageExtractionStatus.EXTRACTED),
        page(2, "b" * 150, PageExtractionStatus.EXTRACTED),
    )

    quality, warnings = assess_extraction_quality(pages)

    assert quality is TextExtractionQuality.GOOD
    assert warnings == ()


def test_classifies_partial_extraction_and_reports_each_page_condition() -> None:
    pages = (
        page(1, "a" * 100, PageExtractionStatus.EXTRACTED),
        page(2, "b" * 100, PageExtractionStatus.EXTRACTED),
        page(3, "c" * 100, PageExtractionStatus.EXTRACTED),
        page(4, "short", PageExtractionStatus.EXTRACTED),
        page(5, "", PageExtractionStatus.EMPTY),
        page(6, "", PageExtractionStatus.FAILED),
    )

    quality, warnings = assess_extraction_quality(pages)

    assert quality is TextExtractionQuality.PARTIAL
    assert [(warning.code, warning.pages) for warning in warnings] == [
        ("PAGES_WITHOUT_TEXT", (5,)),
        ("PAGES_WITH_LOW_TEXT", (4,)),
        ("PAGE_TEXT_EXTRACTION_FAILED", (6,)),
    ]


def test_classifies_low_coverage_as_insufficient() -> None:
    pages = (
        page(1, "short", PageExtractionStatus.EXTRACTED),
        page(2, "", PageExtractionStatus.EMPTY),
    )

    quality, warnings = assess_extraction_quality(pages)

    assert quality is TextExtractionQuality.INSUFFICIENT
    assert warnings[-1].code == "TEXT_EXTRACTION_INSUFFICIENT"
    assert warnings[-1].pages == (1, 2)


def test_extracted_pdf_exposes_only_quality_counters() -> None:
    pages = (
        page(1, "text", PageExtractionStatus.EXTRACTED),
        page(2, "", PageExtractionStatus.EMPTY),
        page(3, "", PageExtractionStatus.FAILED),
    )
    document = ExtractedPdf(
        size_bytes=100,
        pages=pages,
        text_extraction_quality=TextExtractionQuality.PARTIAL,
        warnings=(),
    )

    assert document.page_count == 3
    assert document.text_page_count == 1
    assert document.empty_page_count == 1
    assert document.failed_page_count == 1
    assert document.ocr_attempted_page_count == 0
    assert document.ocr_page_count == 0
    assert document.low_confidence_ocr_page_count == 0
    assert document.ocr_average_confidence is None


def test_classifies_reliable_ocr_as_good_and_exposes_metrics() -> None:
    pages = (
        page(
            1,
            "texto reconhecido " * 10,
            PageExtractionStatus.OCR_EXTRACTED,
            ocr_attempted=True,
            ocr_confidence=0.9,
        ),
    )

    quality, warnings = assess_extraction_quality(pages)
    document = ExtractedPdf(
        size_bytes=100,
        pages=pages,
        text_extraction_quality=quality,
        warnings=warnings,
    )

    assert quality is TextExtractionQuality.GOOD
    assert [warning.code for warning in warnings] == ["OCR_APPLIED"]
    assert document.text_page_count == 1
    assert document.ocr_attempted_page_count == 1
    assert document.ocr_page_count == 1
    assert document.low_confidence_ocr_page_count == 0
    assert document.ocr_average_confidence == 0.9


def test_low_confidence_ocr_blocks_reliable_classification() -> None:
    pages = (
        page(
            1,
            "texto reconhecido " * 10,
            PageExtractionStatus.OCR_EXTRACTED,
            ocr_attempted=True,
            ocr_confidence=0.6,
        ),
    )

    quality, warnings = assess_extraction_quality(pages, ocr_min_confidence=0.75)

    assert quality is TextExtractionQuality.INSUFFICIENT
    assert [warning.code for warning in warnings] == [
        "OCR_APPLIED",
        "OCR_LOW_CONFIDENCE",
        "TEXT_EXTRACTION_INSUFFICIENT",
    ]


def test_reports_failed_ocr_attempt_without_counting_it_as_text() -> None:
    pages = (page(1, "", PageExtractionStatus.EMPTY, ocr_attempted=True),)

    quality, warnings = assess_extraction_quality(pages)

    assert quality is TextExtractionQuality.INSUFFICIENT
    assert [warning.code for warning in warnings] == [
        "PAGES_WITHOUT_TEXT",
        "OCR_PAGE_FAILED",
        "TEXT_EXTRACTION_INSUFFICIENT",
    ]
