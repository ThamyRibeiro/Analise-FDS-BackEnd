from app.modules.analyses.processing.text import normalize_text


def test_normalizes_text_without_changing_content_meaning() -> None:
    value = "  Cafe\u0301\u00a0químico  \r\nLinha\x00 dois\t \rFinal  "

    assert normalize_text(value) == "Café químico\nLinha dois\nFinal"


def test_normalizes_empty_text() -> None:
    assert normalize_text(" \r\n\x00 ") == ""
