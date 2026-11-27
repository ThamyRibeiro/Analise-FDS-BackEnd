import pytest
from app.modules.analyses.domain import (
    ExtractedPage,
    ExtractedPdf,
    PageExtractionStatus,
    TextExtractionQuality,
)
from app.modules.analyses.processing.sections import (
    SectionAnalyzer,
    _extract_original_title,
)


def document(*page_texts: str) -> ExtractedPdf:
    return ExtractedPdf(
        size_bytes=1,
        pages=tuple(
            ExtractedPage(
                number=number,
                text=text,
                blocks=(),
                status=PageExtractionStatus.EXTRACTED,
            )
            for number, text in enumerate(page_texts, start=1)
        ),
        text_extraction_quality=TextExtractionQuality.GOOD,
        warnings=(),
    )


@pytest.mark.parametrize(
    ("heading", "expected_number"),
    [
        ("SEÇÃO 1. IDENTIFICAÇÃO", 1),
        ("1.0 - IDENTIFICAÇÕES DO PRODUTO E DA EMPRESA", 1),
        ("SECÇÃO 2: Identificação dos perigos", 2),
        ("SECÇÃO 3: Composição/informação sobre os componentes", 3),
        ("4. Primeiros socorros", 4),
        ("5 - MEDIDAS DE COMBATE A INCÊNDIO", 5),
        ("SECÇÃO 6: Medidas a tomar em caso de fugas acidentais", 6),
        ("SECÇÃO 7: Manuseamento e armazenagem", 7),
        ("SECÇÃO 8: Controlo da exposição/Proteção individual", 8),
        ("SECÇÃO 9: Propriedades físico-químicas", 9),
        ("10 - ESTABILIDADE E REATIVIDADE", 10),
        ("SECÇÃO 11: Informação toxicológica", 11),
        ("SECÇÃO 12: Informação ecológica", 12),
        ("13. Considerações sobre tratamento e disposição", 13),
        ("SECÇÃO 14: Informações relativas ao transporte", 14),
        ("15. Regulamentações", 15),
        ("16 - OUTRAS INFORMAÇÕES", 16),
    ],
)
def test_recognizes_authorized_heading_variants(heading: str, expected_number: int) -> None:
    result = SectionAnalyzer().analyze(document(f"{heading}\nConteúdo da seção"))

    assert len(result.sections) == 1
    assert result.sections[0].number == expected_number
    assert result.sections[0].title
    assert result.sections[0].content == "Conteúdo da seção"


def test_reports_missing_duplicate_disordered_and_mismatched_sections() -> None:
    result = SectionAnalyzer().analyze(
        document(
            "1 - IDENTIFICAÇÃO\nConteúdo 1\n"
            "2 - COMPOSIÇÃO E INFORMAÇÕES SOBRE OS INGREDIENTES\nConteúdo 3a\n"
            "3 - COMPOSIÇÃO E INFORMAÇÕES SOBRE OS INGREDIENTES\nConteúdo 3b",
            "2 - IDENTIFICAÇÃO DE PERIGOS\nConteúdo 2",
        )
    )

    assert result.detected_section_count == 3
    assert result.missing_sections == tuple(range(4, 17))
    assert result.duplicate_sections == (3,)
    assert result.sections_in_order is False
    assert result.numbering_mismatch_count == 1
    assert result.empty_section_count == 0
    assert result.sections[1].number == 3
    assert result.sections[1].displayed_number == "2"
    assert result.sections[1].numbering_matches is False
    assert result.sections[1].start_page == 1
    assert result.sections[1].end_page == 1
    assert result.sections[-1].start_page == 2
    assert result.sections[-1].end_page == 2


def test_rejects_subsections_mentions_and_unknown_titles() -> None:
    result = SectionAnalyzer().analyze(
        document(
            "1.1 Identificação do produto\n"
            "Consultar a seção 8 para proteção individual.\n"
            "2 - Um título que não pertence à FDS"
        )
    )

    assert result.sections == ()
    assert result.missing_sections == tuple(range(1, 17))
    assert result.duplicate_sections == ()
    assert result.sections_in_order is True


def test_reports_empty_content_between_consecutive_headings() -> None:
    result = SectionAnalyzer().analyze(
        document("1 - IDENTIFICAÇÃO\n2 - IDENTIFICAÇÃO DE PERIGOS\nConteúdo")
    )

    assert result.empty_section_count == 1
    assert result.sections[0].content == ""
    assert result.sections[0].end_page == 1


def test_original_title_fallback_preserves_unexpected_heading() -> None:
    assert _extract_original_title("Título sem numeração") == "Título sem numeração"


@pytest.mark.parametrize("separator", ["-", "–", "—", "−", ":", "."])
def test_heading_separator_is_not_part_of_the_title(separator: str) -> None:
    result = SectionAnalyzer().analyze(
        document(f"15.0 {separator} INFORMAÇÕES SOBRE REGULAMENTAÇÕES\nConteúdo")
    )

    assert len(result.sections) == 1
    assert result.sections[0].title == "INFORMAÇÕES SOBRE REGULAMENTAÇÕES"
    assert result.sections[0].heading == f"15.0 {separator} INFORMAÇÕES SOBRE REGULAMENTAÇÕES"
