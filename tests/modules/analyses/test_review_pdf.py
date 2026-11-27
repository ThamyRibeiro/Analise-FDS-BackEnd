from dataclasses import replace
from io import BytesIO
from typing import cast

from app.modules.analyses.domain import (
    AnalysisFieldResult,
    AnalysisFinding,
    AnalysisReport,
    AnalysisSummary,
    FindingEvidence,
)
from app.modules.analyses.review_pdf import (
    ReviewPdfBuilder,
    _ReportComposer,
    _text_command,
    _TextRun,
)
from app.modules.rules.domain import RuleFieldStatus, RuleStatus
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject


def blank_pdf(*, pages: int = 1) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=300)
    output = BytesIO()
    writer.write(output)
    writer.close()
    return output.getvalue()


def report(*, compliant: bool = False) -> AnalysisReport:
    status = RuleStatus.COMPLIANT if compliant else RuleStatus.ATTENTION
    finding = AnalysisFinding(
        rule_id="FDS-EST-004",
        status=status,
        section_number=None,
        requirement="A numeração deve corresponder à numeração padronizada.",
        normative_reference="ABNT NBR 14725:2023, item 7.3, Tabela 53 e Anexo A",
        message="Foi encontrada a numeração 1.0, mas o esperado é 1.",
        correction=None if compliant else 'Substitua "1.0" por "1".',
        evidence=(
            FindingEvidence(
                page=1,
                text="Numeração divergente",
                source_text="1.0",
                found="1.0",
                expected="1",
                correction='Substitua "1.0" por "1".',
                bounding_box=(0.1, 0.2, 0.3, 0.1),
            ),
            FindingEvidence(
                page=1,
                text="Duplicada",
                source_text="1.0",
                found="1.0",
                expected="1",
                correction=None,
                bounding_box=(0.1, 0.2, 0.3, 0.1),
            ),
            FindingEvidence(
                page=99,
                text="Fora do PDF",
                source_text="fora",
                found="fora",
                expected=None,
                correction=None,
                bounding_box=(0.1, 0.2, 0.3, 0.1),
            ),
        ),
        fields=(
            AnalysisFieldResult(
                field_id="produto",
                label="Produto",
                status=RuleFieldStatus.ABSENT,
                page=1,
                evidence=None,
                correction='Inclua o campo "Produto".',
                bounding_box=None,
            ),
            AnalysisFieldResult(
                field_id="presente",
                label="Presente",
                status=RuleFieldStatus.PRESENT,
                page=1,
                evidence="Presente",
                correction=None,
                bounding_box=None,
            ),
        ),
        confidence=1.0,
    )
    return AnalysisReport(
        overall_status=status,
        summary=AnalysisSummary(
            compliant=int(compliant),
            non_compliant=0,
            attention=int(not compliant),
            human_review=0,
            not_evaluable=0,
        ),
        findings=(finding,),
    )


def test_clones_original_highlights_evidence_and_appends_explanatory_report() -> None:
    generated = ReviewPdfBuilder().build(blank_pdf(), report())
    reader = PdfReader(BytesIO(generated))

    assert len(reader.pages) == 2
    annotations = cast(ArrayObject, reader.pages[0]["/Annots"])
    assert len(annotations) == 1
    text = reader.pages[-1].extract_text()
    assert "RELATÓRIO DE REVISÃO" in text
    assert "Regras conformes: 0 de 1 (0.0% de 100%)" in text
    assert "O que foi identificado" in text
    assert "encontrado" in text
    assert text.count("Esperado:") == 2
    assert "Correção sugerida" in text
    assert "Inclua o campo" in text
    assert "Base ABNT" in text
    reader.close()


def test_omits_compliant_findings_and_reports_that_no_review_is_needed() -> None:
    generated = ReviewPdfBuilder().build(blank_pdf(), report(compliant=True))
    reader = PdfReader(BytesIO(generated))

    assert "/Annots" not in reader.pages[0]
    text = reader.pages[-1].extract_text()
    assert "Nenhum ponto de correção" in text
    assert "Correção sugerida" not in text
    reader.close()


def test_handles_findings_without_a_found_expected_comparison() -> None:
    original = report()
    evidence = replace(original.findings[0].evidence[0], expected=None)
    finding = replace(original.findings[0], evidence=(evidence,))
    generated = ReviewPdfBuilder().build(
        blank_pdf(),
        replace(original, findings=(finding,)),
    )
    reader = PdfReader(BytesIO(generated))

    assert "Correção sugerida" in reader.pages[-1].extract_text()
    assert "Encontrado:" not in reader.pages[-1].extract_text()
    reader.close()


def test_does_not_render_an_empty_correction_section() -> None:
    original = report()
    finding = replace(original.findings[0], correction=None)
    generated = ReviewPdfBuilder().build(
        blank_pdf(),
        replace(original, findings=(finding,)),
    )
    reader = PdfReader(BytesIO(generated))

    assert "Correção sugerida" not in reader.pages[-1].extract_text()
    reader.close()


def test_report_composer_paginates_long_content_and_encodes_supported_fonts() -> None:
    composer = _ReportComposer()
    composer.add_title("Título")
    composer.add_heading("Seção", keep_with_next=42)
    composer.add_label("Rótulo")
    composer.add_paragraph("conteúdo " * 1500, size=10, after=4)
    pages = composer.finish()

    assert len(pages) > 1
    assert all(page[-1].text.startswith("Relatório p.") for page in pages)
    regular = _text_command(_TextRun(1, 2, "ação 🙂", 10, False, (0, 0, 0)))
    bold = _text_command(_TextRun(1, 2, "ação", 10, True, (0, 0, 0)))
    assert b"/F1" in regular
    assert b"/F2" in bold

    empty = _ReportComposer()
    empty._page = []
    assert empty.finish() == ()
