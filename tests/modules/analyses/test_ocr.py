import subprocess
from types import SimpleNamespace

import pytest
from app.modules.analyses.processing import ocr as ocr_module
from app.modules.analyses.processing.ocr import TesseractOcrEngine, _parse_tesseract_tsv
from PIL import Image

TSV_HEADER = (
    "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\t"
    "left\ttop\twidth\theight\tconf\ttext\n"
)
TSV = (
    TSV_HEADER
    + """5\t1\t1\t1\t1\t1\t10\t10\t20\t10\t90.0\tFICHA
5\t1\t1\t1\t1\t2\t35\t10\t20\t10\t80.0\tDE
5\t1\t1\t1\t2\t1\t10\t30\t20\t10\tvalor-inválido\tignorado
5\t1\t1\t1\t2\t2\t35\t30\t20\t10\t-1\tignorado
5\t1\t1\t1\t2\t3\t55\t30\t20\t10\t70.0\tSEGURANÇA
"""
)


class FakePdfiumError(Exception):
    pass


class FakeBitmap:
    def __init__(self) -> None:
        self.closed = False

    def to_pil(self) -> Image.Image:
        return Image.new("RGB", (100, 100), "white")

    def close(self) -> None:
        self.closed = True


class FakePage:
    def __init__(self, *, fails: bool = False) -> None:
        self.fails = fails
        self.closed = False

    def render(self, *, scale: float) -> FakeBitmap:
        assert scale == pytest.approx(300 / 72)
        if self.fails:
            raise OSError("renderização indisponível")
        return FakeBitmap()

    def close(self) -> None:
        self.closed = True


class FakeDocument:
    def __init__(self, _source: bytes) -> None:
        self.closed = False

    def __getitem__(self, index: int) -> FakePage:
        return FakePage(fails=index == 1)

    def close(self) -> None:
        self.closed = True


def test_parses_tesseract_tsv_text_lines_and_weighted_confidence() -> None:
    result = _parse_tesseract_tsv(TSV)

    assert result is not None
    assert result.text == "FICHA DE\nSEGURANÇA"
    assert result.confidence == pytest.approx(0.775, abs=0.0001)


@pytest.mark.parametrize(
    "tsv",
    (
        "",
        "conf\ttext\n-1\t",
        "conf\ttext\ninválida\ttexto",
        TSV_HEADER + "5\t1\t1\t1\t1\t1\t0\t0\t1\t1\t90\t\x00\n",
    ),
)
def test_rejects_tsv_without_reliable_words(tsv: str) -> None:
    assert _parse_tesseract_tsv(tsv) is None


def test_renders_in_memory_and_runs_tesseract_with_confidence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_pdfium = SimpleNamespace(PdfDocument=FakeDocument, PdfiumError=FakePdfiumError)
    monkeypatch.setattr(ocr_module, "PDFIUM", fake_pdfium)
    calls: list[tuple[tuple[str, ...], bytes, float]] = []

    def run_tesseract(
        command: tuple[str, ...],
        *,
        input: bytes,
        capture_output: bool,
        timeout: float,
        check: bool,
    ) -> subprocess.CompletedProcess[bytes]:
        assert capture_output is True
        assert check is False
        assert input.startswith(b"\x89PNG")
        calls.append((command, input, timeout))
        return subprocess.CompletedProcess(command, 0, stdout=TSV.encode(), stderr=b"")

    monkeypatch.setattr(subprocess, "run", run_tesseract)

    results = TesseractOcrEngine().recognize(
        b"%PDF-scan",
        (0, 1),
        dpi=300,
        language="por",
        timeout_seconds=12,
    )

    assert set(results) == {0}
    assert results[0].text == "FICHA DE\nSEGURANÇA"
    assert calls[0][0] == (
        "tesseract",
        "stdin",
        "stdout",
        "--oem",
        "1",
        "--psm",
        "1",
        "-l",
        "por",
        "tsv",
    )
    assert calls[0][2] == 12


def test_returns_no_result_when_pdfium_or_tesseract_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def reject_document(_source: bytes) -> FakeDocument:
        raise FakePdfiumError

    monkeypatch.setattr(
        ocr_module,
        "PDFIUM",
        SimpleNamespace(PdfDocument=reject_document, PdfiumError=FakePdfiumError),
    )
    assert (
        TesseractOcrEngine().recognize(b"invalid", (0,), dpi=300, language="por", timeout_seconds=1)
        == {}
    )

    monkeypatch.setattr(
        ocr_module,
        "PDFIUM",
        SimpleNamespace(PdfDocument=FakeDocument, PdfiumError=FakePdfiumError),
    )

    def reject_ocr(*_args: object, **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess((), 1, stdout=b"", stderr=b"erro")

    monkeypatch.setattr(subprocess, "run", reject_ocr)
    assert (
        TesseractOcrEngine().recognize(
            b"%PDF-scan", (0,), dpi=300, language="por", timeout_seconds=1
        )
        == {}
    )
