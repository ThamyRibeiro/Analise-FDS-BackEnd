import shutil
from io import BytesIO
from pathlib import Path

import pytest
from app.modules.analyses.domain import TextExtractionQuality
from app.modules.analyses.multipart import InMemoryPdfUpload
from app.modules.analyses.processing.pdf import PdfProcessor
from PIL import Image, ImageDraw, ImageFont

TESSERACT_AVAILABLE = shutil.which("tesseract") is not None


def _scanned_page(identifier: str, *, rotation: float = 0) -> Image.Image:
    image = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("DejaVuSans.ttf", 38)
    lines = [
        f"FICHA COM DADOS DE SEGURANCA - {identifier}",
        "Produto quimico para teste controlado de reconhecimento optico.",
        "Informacoes de seguranca, prevencao, armazenamento e transporte.",
        "Em caso de emergencia, seguir as orientacoes do documento.",
        "Manter o recipiente fechado e consultar o profissional responsavel.",
    ]
    for line_number, line in enumerate(lines):
        draw.text((80, 120 + line_number * 100), line, fill="black", font=font)
    if rotation:
        rotated = image.rotate(rotation, expand=True, fillcolor="white")
        image.close()
        return rotated
    return image


def _scanned_pdf() -> bytes:
    pages = (
        _scanned_page("NORMAL"),
        _scanned_page("INCLINADA", rotation=2),
        _scanned_page("ROTACIONADA", rotation=90),
    )
    buffer = BytesIO()
    try:
        pages[0].save(
            buffer,
            format="PDF",
            resolution=150,
            save_all=True,
            append_images=list(pages[1:]),
        )
        return buffer.getvalue()
    finally:
        for page in pages:
            page.close()
        buffer.close()


@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="Tesseract não instalado no host")
def test_extracts_normal_skewed_and_rotated_scanned_pages_without_temp_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    upload = InMemoryPdfUpload(BytesIO(_scanned_pdf()))

    result = PdfProcessor().process(upload, max_pages=10)

    assert result.text_extraction_quality is TextExtractionQuality.GOOD
    assert result.ocr_attempted_page_count == 3
    assert result.ocr_page_count == 3
    assert result.low_confidence_ocr_page_count == 0
    assert result.ocr_average_confidence is not None
    assert result.ocr_average_confidence >= 0.75
    assert {"NORMAL", "INCLINADA", "ROTACIONADA"} <= {
        identifier
        for page in result.pages
        for identifier in ("NORMAL", "INCLINADA", "ROTACIONADA")
        if identifier in page.text
    }
    assert list(tmp_path.iterdir()) == []
    upload.close()
