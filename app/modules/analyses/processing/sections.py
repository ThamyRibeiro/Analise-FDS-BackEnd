import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

from app.modules.analyses.domain import (
    DetectedSection,
    ExtractedPdf,
    SectionTextLine,
    StructuralAnalysis,
)
from app.modules.analyses.processing.text import normalize_text

SECTION_NUMBERS = tuple(range(1, 17))

_HEADING_PATTERN = re.compile(
    r"^\s*(?:secc?ao\s+)?"
    r"(?P<number>1[0-6]|[1-9])(?P<suffix>\.0)?(?!\.\d)"
    r"\s*(?:[-:.)]\s*|\s+)"
    r"(?P<title>.+?)\s*$"
)

_TITLE_PATTERNS = {
    1: re.compile(r"^identificac(?:ao|oes)(?:\s+do\s+produto(?:\s+e\s+da\s+empresa)?)?$"),
    2: re.compile(r"^identificacao\s+d(?:e|os?)\s+perigos?$"),
    3: re.compile(
        r"^composicao(?:\s+e|/)?\s*informac(?:ao|oes)\s+"
        r"(?:sobre\s+os\s+(?:ingredientes|componentes)|sobre\s+ingredientes|"
        r"os\s+componentes|componentes)$"
    ),
    4: re.compile(r"^(?:medidas\s+de\s+)?primeiros[- ]socorros$"),
    5: re.compile(r"^medidas\s+de\s+combate\s+a\s+incendios?$"),
    6: re.compile(
        r"^(?:medidas\s+de\s+controle\s+para\s+derramamento\s+ou\s+vazamento|"
        r"medidas\s+a\s+tomar\s+em\s+caso\s+de\s+fugas\s+acidentais)$"
    ),
    7: re.compile(r"^(?:manuseio|manuseamento)\s+e\s+armazen(?:amento|agem)$"),
    8: re.compile(r"^control[eo]\s+d[ae]\s+exposicao(?:\s+e|/)\s*protecao\s+individual$"),
    9: re.compile(r"^propriedades\s+fisic(?:as\s+e\s+quimicas|o-quimicas)$"),
    10: re.compile(r"^estabilidade\s+e\s+reatividade$"),
    11: re.compile(r"^informac(?:ao|oes)\s+toxicologic(?:a|as)$"),
    12: re.compile(r"^informac(?:ao|oes)\s+ecologic(?:a|as)$"),
    13: re.compile(
        r"^consideracoes\s+(?:sobre\s+destinacao\s+final|sobre\s+tratamento\s+e\s+"
        r"disposicao|relativas\s+a\s+eliminacao)$"
    ),
    14: re.compile(r"^informacoes\s+(?:sobre|relativas\s+ao)\s+transporte$"),
    15: re.compile(r"^(?:informac(?:ao|oes)\s+sobre\s+)?regulamentac(?:ao|oes)$"),
    16: re.compile(r"^outras\s+informacoes$"),
}


@dataclass(frozen=True, slots=True)
class _Line:
    page: int
    text: str


@dataclass(frozen=True, slots=True)
class _Heading:
    line_index: int
    canonical_number: int
    displayed_number: str
    title: str
    heading: str
    page: int


class SectionAnalyzer:
    def analyze(self, document: ExtractedPdf) -> StructuralAnalysis:
        lines = tuple(
            _Line(page=page.number, text=line)
            for page in document.pages
            for line in page.text.splitlines()
        )
        headings = tuple(
            heading
            for index, line in enumerate(lines)
            if (heading := self._parse_heading(line, index)) is not None
        )
        sections = tuple(
            self._build_section(lines, headings, index) for index in range(len(headings))
        )
        counts = Counter(section.number for section in sections)
        observed_order = tuple(section.number for section in sections)
        return StructuralAnalysis(
            sections=sections,
            missing_sections=tuple(number for number in SECTION_NUMBERS if counts[number] == 0),
            duplicate_sections=tuple(number for number in SECTION_NUMBERS if counts[number] > 1),
            sections_in_order=observed_order == tuple(sorted(observed_order)),
        )

    @staticmethod
    def _parse_heading(line: _Line, line_index: int) -> _Heading | None:
        folded = _fold_for_detection(line.text)
        match = _HEADING_PATTERN.fullmatch(folded)
        if match is None:
            return None
        folded_title = match.group("title").rstrip(". :;-")
        canonical_number = next(
            (
                number
                for number, pattern in _TITLE_PATTERNS.items()
                if pattern.fullmatch(folded_title)
            ),
            None,
        )
        if canonical_number is None:
            return None
        displayed_number = match.group("number") + (match.group("suffix") or "")
        original = line.text.strip()
        title = _extract_original_title(original)
        return _Heading(
            line_index=line_index,
            canonical_number=canonical_number,
            displayed_number=displayed_number,
            title=title,
            heading=original,
            page=line.page,
        )

    @staticmethod
    def _build_section(
        lines: tuple[_Line, ...], headings: tuple[_Heading, ...], index: int
    ) -> DetectedSection:
        heading = headings[index]
        next_line_index = (
            headings[index + 1].line_index if index + 1 < len(headings) else len(lines)
        )
        content_lines = lines[heading.line_index + 1 : next_line_index]
        content = normalize_text("\n".join(line.text for line in content_lines))
        end_page = next(
            (line.page for line in reversed(content_lines) if line.text.strip()),
            heading.page,
        )
        return DetectedSection(
            number=heading.canonical_number,
            displayed_number=heading.displayed_number,
            title=heading.title,
            heading=heading.heading,
            start_page=heading.page,
            end_page=end_page,
            content=content,
            lines=tuple(SectionTextLine(page=line.page, text=line.text) for line in content_lines),
        )


def _fold_for_detection(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    without_accents = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    collapsed = " ".join(
        without_accents.casefold().replace("–", "-").replace("—", "-").replace("−", "-").split()
    )
    return collapsed


def _extract_original_title(heading: str) -> str:
    match = re.match(
        r"^\s*(?:SE(?:Ç|C)ÇÃO|SEÇÃO)?\s*(?:1[0-6]|[1-9])(?:\.0)?\s*[-–—−:.)]?\s*(.+?)\s*$",
        heading,
        flags=re.IGNORECASE,
    )
    return match.group(1).rstrip(". ") if match is not None else heading
