import re
from dataclasses import replace

import pypdfium2 as pdfium  # type: ignore[import-untyped]

from app.modules.rules.domain import RuleEvaluation, RuleResult

_CODE_PATTERN = re.compile(r"\b(?:GHS\d{2}|[HP]\d{3}(?:\+[HP]\d{3})*)\b", re.IGNORECASE)
_NUMBERING_PATTERN = re.compile(
    r'Numeração encontrada:\s*["\u201c]([^"\u201d]+)["\u201d]', re.IGNORECASE
)


class EvidenceLocator:
    def locate(self, pdf_bytes: bytes, evaluation: RuleEvaluation) -> RuleEvaluation:
        try:
            document = pdfium.PdfDocument(pdf_bytes)
        except (pdfium.PdfiumError, ValueError):
            return evaluation
        try:
            return replace(
                evaluation,
                results=tuple(
                    self._locate_result(document, result) for result in evaluation.results
                ),
            )
        finally:
            document.close()

    def _locate_result(
        self,
        document: pdfium.PdfDocument,
        result: RuleResult,
    ) -> RuleResult:
        evidence = tuple(
            replace(
                item,
                bounding_box=(
                    item.bounding_box
                    or self._locate_text(document, item.page, item.source_text or item.text)
                ),
            )
            for item in result.evidence
        )
        fields = tuple(
            replace(
                field,
                bounding_box=(
                    field.bounding_box
                    or self._locate_text(document, field.page, field.evidence or "")
                    if field.page is not None
                    else None
                ),
            )
            for field in result.fields
        )
        return replace(result, evidence=evidence, fields=fields)

    def _locate_text(
        self,
        document: pdfium.PdfDocument,
        page_number: int,
        text: str,
    ) -> tuple[float, float, float, float] | None:
        if not text or page_number < 1 or page_number > len(document):
            return None
        page = document[page_number - 1]
        text_page = page.get_textpage()
        try:
            for candidate in _search_candidates(text):
                searcher = text_page.search(candidate)
                try:
                    occurrence = searcher.get_next()
                finally:
                    searcher.close()
                if occurrence is not None:
                    return _normalized_box(page, text_page, *occurrence)
        finally:
            text_page.close()
            page.close()
        return None


def _search_candidates(text: str) -> tuple[str, ...]:
    compact = " ".join(text.split())
    candidates: list[str] = []
    numbering = _NUMBERING_PATTERN.search(compact)
    code = _CODE_PATTERN.search(compact)
    if numbering:
        candidates.append(numbering.group(1))
    if code:
        candidates.append(code.group(0))
    candidates.append(compact)
    if len(compact) > 90:
        candidates.append(compact[:90].rsplit(" ", maxsplit=1)[0])
    words = compact.split()
    if len(words) > 6:
        candidates.append(" ".join(words[:6]))
    return tuple(dict.fromkeys(candidate for candidate in candidates if candidate))


def _normalized_box(
    page: pdfium.PdfPage,
    text_page: pdfium.PdfTextPage,
    index: int,
    count: int,
) -> tuple[float, float, float, float] | None:
    boxes = []
    for char_index in range(index, index + count):
        try:
            boxes.append(text_page.get_charbox(char_index))
        except pdfium.PdfiumError:
            continue
    if not boxes:
        return None
    page_width, page_height = page.get_size()
    left = min(box[0] for box in boxes)
    bottom = min(box[1] for box in boxes)
    right = max(box[2] for box in boxes)
    top = max(box[3] for box in boxes)
    return (
        round(left / page_width, 6),
        round((page_height - top) / page_height, 6),
        round((right - left) / page_width, 6),
        round((top - bottom) / page_height, 6),
    )
