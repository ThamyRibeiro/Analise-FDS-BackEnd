from app.modules.analyses.domain import (
    ExtractedPage,
    ExtractionWarning,
    PageExtractionStatus,
    TextExtractionQuality,
)

MIN_USEFUL_CHARACTERS_PER_PAGE = 100
MIN_USEFUL_PAGE_RATIO = 0.5


def assess_extraction_quality(
    pages: tuple[ExtractedPage, ...],
    *,
    ocr_min_confidence: float = 0.75,
) -> tuple[TextExtractionQuality, tuple[ExtractionWarning, ...]]:
    empty_pages = tuple(page.number for page in pages if page.status is PageExtractionStatus.EMPTY)
    failed_pages = tuple(
        page.number for page in pages if page.status is PageExtractionStatus.FAILED
    )
    sparse_pages = tuple(
        page.number
        for page in pages
        if page.status in (PageExtractionStatus.EXTRACTED, PageExtractionStatus.OCR_EXTRACTED)
        and len(page.text) < MIN_USEFUL_CHARACTERS_PER_PAGE
    )
    ocr_pages = tuple(
        page.number for page in pages if page.status is PageExtractionStatus.OCR_EXTRACTED
    )
    low_confidence_ocr_pages = tuple(
        page.number
        for page in pages
        if page.status is PageExtractionStatus.OCR_EXTRACTED
        and (page.ocr_confidence or 0) < ocr_min_confidence
    )
    failed_ocr_pages = tuple(
        page.number
        for page in pages
        if page.ocr_attempted and page.status is not PageExtractionStatus.OCR_EXTRACTED
    )
    useful_page_count = sum(
        page.status in (PageExtractionStatus.EXTRACTED, PageExtractionStatus.OCR_EXTRACTED)
        and len(page.text) >= MIN_USEFUL_CHARACTERS_PER_PAGE
        and (
            page.status is not PageExtractionStatus.OCR_EXTRACTED
            or (page.ocr_confidence or 0) >= ocr_min_confidence
        )
        for page in pages
    )

    if low_confidence_ocr_pages:
        quality = TextExtractionQuality.INSUFFICIENT
    elif useful_page_count == len(pages) and not failed_pages:
        quality = TextExtractionQuality.GOOD
    elif useful_page_count / len(pages) >= MIN_USEFUL_PAGE_RATIO:
        quality = TextExtractionQuality.PARTIAL
    else:
        quality = TextExtractionQuality.INSUFFICIENT

    warnings: list[ExtractionWarning] = []
    if empty_pages:
        warnings.append(
            ExtractionWarning(
                code="PAGES_WITHOUT_TEXT",
                message="Há páginas sem camada de texto extraível.",
                pages=empty_pages,
            )
        )
    if sparse_pages:
        warnings.append(
            ExtractionWarning(
                code="PAGES_WITH_LOW_TEXT",
                message="Há páginas com quantidade muito baixa de texto extraído.",
                pages=sparse_pages,
            )
        )
    if failed_pages:
        warnings.append(
            ExtractionWarning(
                code="PAGE_TEXT_EXTRACTION_FAILED",
                message="Não foi possível extrair o texto de algumas páginas.",
                pages=failed_pages,
            )
        )
    if ocr_pages:
        warnings.append(
            ExtractionWarning(
                code="OCR_APPLIED",
                message="O OCR foi aplicado somente às páginas sem texto confiável.",
                pages=ocr_pages,
            )
        )
    if low_confidence_ocr_pages:
        warnings.append(
            ExtractionWarning(
                code="OCR_LOW_CONFIDENCE",
                message="O texto reconhecido por OCR possui confiança insuficiente.",
                pages=low_confidence_ocr_pages,
            )
        )
    if failed_ocr_pages:
        warnings.append(
            ExtractionWarning(
                code="OCR_PAGE_FAILED",
                message="Não foi possível reconhecer o texto de algumas páginas por OCR.",
                pages=failed_ocr_pages,
            )
        )
    if quality is TextExtractionQuality.INSUFFICIENT:
        warnings.append(
            ExtractionWarning(
                code="TEXT_EXTRACTION_INSUFFICIENT",
                message="O texto extraído é insuficiente para uma análise confiável.",
                pages=tuple(page.number for page in pages),
            )
        )
    return quality, tuple(warnings)
