import csv
import importlib
import subprocess
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from io import BytesIO, StringIO
from typing import Protocol, cast

from PIL import Image, ImageFilter, ImageOps

from app.modules.analyses.processing.text import normalize_text


@dataclass(frozen=True, slots=True)
class OcrPageResult:
    text: str
    confidence: float


class OcrEngine(Protocol):
    def recognize(
        self,
        pdf_bytes: bytes,
        page_indexes: tuple[int, ...],
        *,
        dpi: int,
        language: str,
        timeout_seconds: float,
    ) -> Mapping[int, OcrPageResult]: ...


class _PdfBitmap(Protocol):
    def to_pil(self) -> Image.Image: ...

    def close(self) -> None: ...


class _PdfPage(Protocol):
    def render(self, *, scale: float) -> _PdfBitmap: ...

    def close(self) -> None: ...


class _PdfDocument(Protocol):
    def __getitem__(self, index: int) -> _PdfPage: ...

    def close(self) -> None: ...


class _PdfDocumentFactory(Protocol):
    def __call__(self, source: bytes) -> _PdfDocument: ...


class _PdfiumModule(Protocol):
    PdfDocument: _PdfDocumentFactory
    PdfiumError: type[Exception]


PDFIUM = cast(_PdfiumModule, importlib.import_module("pypdfium2"))


class TesseractOcrEngine(OcrEngine):
    def recognize(
        self,
        pdf_bytes: bytes,
        page_indexes: tuple[int, ...],
        *,
        dpi: int,
        language: str,
        timeout_seconds: float,
    ) -> Mapping[int, OcrPageResult]:
        results: dict[int, OcrPageResult] = {}
        try:
            document = PDFIUM.PdfDocument(pdf_bytes)
        except PDFIUM.PdfiumError:
            return results
        try:
            for page_index in page_indexes:
                try:
                    result = self._recognize_page(
                        document,
                        page_index,
                        dpi=dpi,
                        language=language,
                        timeout_seconds=timeout_seconds,
                    )
                except (PDFIUM.PdfiumError, OSError, subprocess.SubprocessError, ValueError):
                    continue
                if result is not None:
                    results[page_index] = result
        finally:
            document.close()
        return results

    def _recognize_page(
        self,
        document: _PdfDocument,
        page_index: int,
        *,
        dpi: int,
        language: str,
        timeout_seconds: float,
    ) -> OcrPageResult | None:
        page = document[page_index]
        try:
            bitmap = page.render(scale=dpi / 72)
            try:
                image = bitmap.to_pil()
                try:
                    prepared = ImageOps.autocontrast(image.convert("L")).filter(ImageFilter.SHARPEN)
                    try:
                        buffer = BytesIO()
                        prepared.save(buffer, format="PNG", optimize=True)
                    finally:
                        prepared.close()
                finally:
                    image.close()
            finally:
                bitmap.close()
        finally:
            page.close()
        completed = subprocess.run(
            (
                "tesseract",
                "stdin",
                "stdout",
                "--oem",
                "1",
                "--psm",
                "1",
                "-l",
                language,
                "tsv",
            ),
            input=buffer.getvalue(),
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
        )
        if completed.returncode != 0:
            return None
        return _parse_tesseract_tsv(completed.stdout.decode("utf-8", errors="replace"))


def _parse_tesseract_tsv(tsv: str) -> OcrPageResult | None:
    grouped_words: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    weighted_confidence = 0.0
    confidence_weight = 0
    for row in csv.DictReader(StringIO(tsv), delimiter="\t"):
        text = (row.get("text") or "").strip()
        if not text:
            continue
        try:
            confidence = float(row.get("conf") or -1)
        except ValueError:
            continue
        if confidence < 0:
            continue
        key = (
            row.get("block_num") or "0",
            row.get("par_num") or "0",
            row.get("line_num") or "0",
        )
        grouped_words[key].append(text)
        weight = max(len(text), 1)
        weighted_confidence += confidence * weight
        confidence_weight += weight
    if not grouped_words or confidence_weight == 0:
        return None
    text = normalize_text("\n".join(" ".join(words) for words in grouped_words.values()))
    if not text:
        return None
    return OcrPageResult(
        text=text,
        confidence=round(weighted_confidence / confidence_weight / 100, 4),
    )
