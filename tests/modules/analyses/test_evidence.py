from io import BytesIO
from unittest.mock import Mock

import pypdfium2 as pdfium  # type: ignore[import-untyped]
from app.modules.analyses.processing.evidence import (
    EvidenceLocator,
    _normalized_box,
    _search_candidates,
)
from app.modules.rules.domain import (
    RuleEvaluation,
    RuleEvidence,
    RuleFieldResult,
    RuleFieldStatus,
    RuleResult,
    RuleStatus,
)
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


def text_pdf(text: str) -> bytes:
    writer = PdfWriter()
    page = writer.add_blank_page(width=300, height=200)
    page[NameObject("/Resources")] = DictionaryObject(
        {
            NameObject("/Font"): DictionaryObject(
                {
                    NameObject("/F1"): DictionaryObject(
                        {
                            NameObject("/Type"): NameObject("/Font"),
                            NameObject("/Subtype"): NameObject("/Type1"),
                            NameObject("/BaseFont"): NameObject("/Helvetica"),
                        }
                    )
                }
            )
        }
    )
    stream = DecodedStreamObject()
    encoded = text.encode("cp1252").hex().upper()
    stream.set_data(f"BT /F1 12 Tf 20 150 Td <{encoded}> Tj ET".encode())
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    writer.close()
    return output.getvalue()


def evaluation(*, existing_box: bool = False) -> RuleEvaluation:
    box = (0.1, 0.1, 0.2, 0.1) if existing_box else None
    return RuleEvaluation(
        rule_set_version="test",
        definitions=(),
        results=(
            RuleResult(
                rule_id="FDS-EST-004",
                status=RuleStatus.ATTENTION,
                section_number=None,
                pages=(1,),
                justification="Numeração divergente",
                evidence=(
                    RuleEvidence(
                        page=1,
                        text='Numeração encontrada: "1.0". Numeração esperada: "1".',
                        source_text="1.0",
                        bounding_box=box,
                    ),
                    RuleEvidence(page=2, text="Página inexistente"),
                ),
                fields=(
                    RuleFieldResult(
                        field_id="produto",
                        label="Produto",
                        status=RuleFieldStatus.EMPTY,
                        page=1,
                        evidence="Produto",
                        bounding_box=box,
                    ),
                    RuleFieldResult(
                        field_id="sem_pagina",
                        label="Sem página",
                        status=RuleFieldStatus.ABSENT,
                        page=None,
                        evidence=None,
                    ),
                ),
            ),
        ),
    )


def test_locates_evidence_and_fields_using_normalized_pdf_coordinates() -> None:
    located = EvidenceLocator().locate(text_pdf("1.0 Produto"), evaluation())
    result = located.results[0]

    assert result.evidence[0].bounding_box is not None
    assert result.evidence[1].bounding_box is None
    assert result.fields[0].bounding_box is not None
    assert result.fields[1].bounding_box is None
    assert all(0 <= value <= 1 for value in result.evidence[0].bounding_box)


def test_preserves_existing_coordinates_and_invalid_pdf() -> None:
    original = evaluation(existing_box=True)

    assert EvidenceLocator().locate(b"not a pdf", original) is original
    located = EvidenceLocator().locate(text_pdf("sem correspondência"), original)
    assert located.results[0].evidence[0].bounding_box == (0.1, 0.1, 0.2, 0.1)
    assert located.results[0].fields[0].bounding_box == (0.1, 0.1, 0.2, 0.1)


def test_search_candidates_prioritize_numbering_codes_and_short_fallbacks() -> None:
    numbering = _search_candidates('Numeração encontrada: "1.0". Numeração esperada: "1".')
    code = _search_candidates("A frase P305+P351+P338 possui redação divergente")
    long_text = _search_candidates("palavra " * 30)

    assert numbering[0] == "1.0"
    assert code[0] == "P305+P351+P338"
    assert len(long_text) == 3
    assert _search_candidates("   ") == ()


def test_normalized_box_ignores_unreadable_characters_and_empty_matches() -> None:
    page = Mock()
    page.get_size.return_value = (100.0, 200.0)
    text_page = Mock()
    text_page.get_charbox.side_effect = [pdfium.PdfiumError("bad"), (10, 20, 30, 40)]

    assert _normalized_box(page, text_page, 0, 2) == (0.1, 0.8, 0.2, 0.1)
    text_page.get_charbox.side_effect = pdfium.PdfiumError("bad")
    assert _normalized_box(page, text_page, 0, 1) is None
