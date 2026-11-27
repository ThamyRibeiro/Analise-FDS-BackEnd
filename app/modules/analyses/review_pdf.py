import textwrap
from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Highlight
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    FloatObject,
    NameObject,
)

from app.modules.analyses.domain import AnalysisFinding, AnalysisReport
from app.modules.rules.domain import RuleStatus

_PAGE_WIDTH = 595.0
_PAGE_HEIGHT = 842.0
_LEFT_MARGIN = 52.0
_RIGHT_MARGIN = 52.0
_BOTTOM_MARGIN = 52.0


class ReviewPdfBuilder:
    def build(self, source_pdf: bytes, report: AnalysisReport) -> bytes:
        reader = PdfReader(BytesIO(source_pdf), strict=True)
        writer = PdfWriter()
        writer.clone_document_from_reader(reader)
        findings = tuple(
            finding for finding in report.findings if finding.status is not RuleStatus.COMPLIANT
        )
        self._add_highlights(writer, findings)
        self._append_report(writer, report, findings)
        output = BytesIO()
        writer.write(output)
        writer.close()
        reader.close()
        return output.getvalue()

    @staticmethod
    def _add_highlights(
        writer: PdfWriter,
        findings: tuple[AnalysisFinding, ...],
    ) -> None:
        seen: set[tuple[int, tuple[float, float, float, float]]] = set()
        for finding in findings:
            for evidence in finding.evidence:
                if evidence.bounding_box is None or evidence.page > len(writer.pages):
                    continue
                key = (evidence.page, evidence.bounding_box)
                if key in seen:
                    continue
                seen.add(key)
                page = writer.pages[evidence.page - 1]
                width = float(page.mediabox.width)
                height = float(page.mediabox.height)
                left, top, box_width, box_height = evidence.bounding_box
                x1 = left * width
                x2 = (left + box_width) * width
                y2 = (1 - top) * height
                y1 = (1 - top - box_height) * height
                quad_points = ArrayObject(
                    [
                        FloatObject(x1),
                        FloatObject(y2),
                        FloatObject(x2),
                        FloatObject(y2),
                        FloatObject(x1),
                        FloatObject(y1),
                        FloatObject(x2),
                        FloatObject(y1),
                    ]
                )
                writer.add_annotation(
                    page_number=evidence.page - 1,
                    annotation=Highlight(
                        rect=(x1, y1, x2, y2),
                        quad_points=quad_points,
                        highlight_color="ffe066",
                        printing=True,
                    ),
                )

    @staticmethod
    def _append_report(
        writer: PdfWriter,
        report: AnalysisReport,
        findings: tuple[AnalysisFinding, ...],
    ) -> None:
        composer = _ReportComposer()
        composer.add_title("RELATÓRIO DE REVISÃO")
        composer.add_paragraph(
            f"Regras conformes: {report.summary.compliant} de {report.summary.total} "
            f"({report.summary.conformity_percent:.1f}% de 100%). "
            "Este percentual não é uma nota de aprovação da FDS.",
            size=10,
            color=(0.12, 0.15, 0.2),
            after=8,
        )
        composer.add_paragraph(
            "Este relatório apresenta os pontos que precisam de correção, conferência ou "
            "validação profissional. Os trechos localizados no documento original foram "
            "marcados em amarelo.",
            size=10,
            color=(0.25, 0.29, 0.36),
            after=18,
        )
        if not findings:
            composer.add_paragraph(
                "Nenhum ponto de correção ou revisão foi identificado nesta análise.",
                size=11,
                after=12,
            )
        for index, finding in enumerate(findings, start=1):
            pages = sorted({evidence.page for evidence in finding.evidence})
            page_label = ", ".join(str(page) for page in pages) if pages else "não localizada"
            composer.add_heading(
                f"{index}. {finding.requirement} (FDS p. {page_label})",
                keep_with_next=42,
            )
            composer.add_label("O que foi identificado")
            composer.add_paragraph(finding.message, size=9.5, after=6)
            for comparison in (evidence for evidence in finding.evidence if evidence.expected):
                composer.add_paragraph(
                    f'Página {comparison.page}: encontrado "{comparison.found}". '
                    f'Esperado: "{comparison.expected}".',
                    size=9.5,
                    color=(0.45, 0.29, 0.02),
                    after=6,
                )
            if finding.correction:
                composer.add_label("Correção sugerida")
                composer.add_paragraph(finding.correction, size=9.5, after=6)
            for field in finding.fields:
                if field.correction is not None:
                    composer.add_paragraph(
                        f"• {field.correction}",
                        size=9,
                        color=(0.12, 0.15, 0.2),
                        after=3,
                    )
            composer.add_label("Base ABNT")
            composer.add_paragraph(
                finding.normative_reference,
                size=9.5,
                color=(0.25, 0.29, 0.36),
                after=18,
            )
        for page_runs in composer.finish():
            page = writer.add_blank_page(width=_PAGE_WIDTH, height=_PAGE_HEIGHT)
            page[NameObject("/Resources")] = _font_resources()
            stream = DecodedStreamObject()
            stream.set_data(b"".join(_text_command(run) for run in page_runs))
            page[NameObject("/Contents")] = writer._add_object(stream)


@dataclass(frozen=True, slots=True)
class _TextRun:
    x: float
    y: float
    text: str
    size: float
    bold: bool
    color: tuple[float, float, float]


class _ReportComposer:
    def __init__(self) -> None:
        self._pages: list[list[_TextRun]] = []
        self._page: list[_TextRun] = []
        self._y = 0.0
        self._new_page()

    def _new_page(self) -> None:
        if self._page:
            self._pages.append(self._page)
        self._page = []
        self._y = _PAGE_HEIGHT - 48
        self._page.append(
            _TextRun(
                _LEFT_MARGIN,
                self._y,
                "Revisão da FDS - ABNT NBR 14725:2023",
                8,
                False,
                (0.38, 0.42, 0.48),
            )
        )
        self._y -= 30

    def _ensure_space(self, height: float) -> None:
        if self._y - height < _BOTTOM_MARGIN:
            self._new_page()

    def add_title(self, text: str) -> None:
        self._ensure_space(40)
        self._page.append(_TextRun(_LEFT_MARGIN, self._y, text, 17, True, (0.08, 0.12, 0.2)))
        self._y -= 32

    def add_heading(self, text: str, *, keep_with_next: float) -> None:
        self._ensure_space(keep_with_next)
        self.add_paragraph(text, size=11, bold=True, color=(0.08, 0.12, 0.2), after=10)

    def add_label(self, text: str) -> None:
        self._ensure_space(20)
        self._page.append(_TextRun(_LEFT_MARGIN, self._y, text, 8.5, True, (0.1, 0.35, 0.68)))
        self._y -= 14

    def add_paragraph(
        self,
        text: str,
        *,
        size: float,
        bold: bool = False,
        color: tuple[float, float, float] = (0.12, 0.15, 0.2),
        after: float,
    ) -> None:
        line_height = size * 1.42
        usable_width = _PAGE_WIDTH - _LEFT_MARGIN - _RIGHT_MARGIN
        max_characters = max(20, int(usable_width / (size * 0.52)))
        lines = textwrap.wrap(
            " ".join(text.split()),
            width=max_characters,
            break_long_words=False,
            break_on_hyphens=False,
        ) or [""]
        for line in lines:
            self._ensure_space(line_height)
            self._page.append(_TextRun(_LEFT_MARGIN, self._y, line, size, bold, color))
            self._y -= line_height
        self._y -= after

    def finish(self) -> tuple[tuple[_TextRun, ...], ...]:
        if self._page:
            self._pages.append(self._page)
            self._page = []
        total = len(self._pages)
        for index, page in enumerate(self._pages, start=1):
            page.append(
                _TextRun(
                    _PAGE_WIDTH - _RIGHT_MARGIN - 72,
                    28,
                    f"Relatório p. {index} de {total}",
                    8,
                    False,
                    (0.38, 0.42, 0.48),
                )
            )
        return tuple(tuple(page) for page in self._pages)


def _font_resources() -> DictionaryObject:
    return DictionaryObject(
        {
            NameObject("/Font"): DictionaryObject(
                {
                    NameObject("/F1"): DictionaryObject(
                        {
                            NameObject("/Type"): NameObject("/Font"),
                            NameObject("/Subtype"): NameObject("/Type1"),
                            NameObject("/BaseFont"): NameObject("/Helvetica"),
                            NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
                        }
                    ),
                    NameObject("/F2"): DictionaryObject(
                        {
                            NameObject("/Type"): NameObject("/Font"),
                            NameObject("/Subtype"): NameObject("/Type1"),
                            NameObject("/BaseFont"): NameObject("/Helvetica-Bold"),
                            NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
                        }
                    ),
                }
            )
        }
    )


def _text_command(run: _TextRun) -> bytes:
    font = "F2" if run.bold else "F1"
    red, green, blue = run.color
    encoded = run.text.encode("cp1252", errors="replace").hex().upper()
    return (
        f"BT /{font} {run.size:.2f} Tf {red:.3f} {green:.3f} {blue:.3f} rg "
        f"1 0 0 1 {run.x:.2f} {run.y:.2f} Tm <{encoded}> Tj ET\n"
    ).encode("ascii")
