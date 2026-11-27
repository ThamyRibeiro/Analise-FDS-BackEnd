import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from app.modules.rules.content import (
    DETAIL_CONTENT_SPECS,
    SECTION_CONTENT_SPECS,
    ContentFieldSpec,
    SectionContentSpec,
)
from app.modules.rules.domain import (
    RuleConfigurationError,
    RuleEvaluation,
    RuleEvidence,
    RuleFieldResult,
    RuleFieldStatus,
    RuleResult,
    RuleSet,
    RuleStatus,
)
from app.modules.rules.ghs import (
    HAZARD_STATEMENT_PHRASES,
    PRECAUTIONARY_STATEMENT_PHRASES,
    VALID_HAZARD_STATEMENT_CODES,
    VALID_PRECAUTIONARY_STATEMENT_CODES,
)

EXPECTED_TITLES = {
    1: "Identificação",
    2: "Identificação de perigos",
    3: "Composição e informações sobre os ingredientes",
    4: "Medidas de primeiros-socorros",
    5: "Medidas de combate a incêndio",
    6: "Medidas de controle para derramamento ou vazamento",
    7: "Manuseio e armazenamento",
    8: "Controle de exposição e proteção individual",
    9: "Propriedades físicas e químicas",
    10: "Estabilidade e reatividade",
    11: "Informações toxicológicas",
    12: "Informações ecológicas",
    13: "Considerações sobre destinação final",
    14: "Informações sobre transporte",
    15: "Informações sobre regulamentações",
    16: "Outras informações",
}


@dataclass(frozen=True, slots=True)
class RuleContext:
    document: "RuleDocument"
    structure: "RuleStructure"


class RuleDocument(Protocol):
    @property
    def text_extraction_quality(self) -> str: ...

    @property
    def pages(self) -> tuple["RulePage", ...]: ...


class RuleTextPosition(Protocol):
    @property
    def x(self) -> float: ...

    @property
    def y(self) -> float: ...


class RuleTextBlock(Protocol):
    @property
    def text(self) -> str: ...

    @property
    def position(self) -> RuleTextPosition | None: ...


class RulePage(Protocol):
    @property
    def number(self) -> int: ...

    @property
    def blocks(self) -> tuple[RuleTextBlock, ...]: ...


class RuleSection(Protocol):
    @property
    def number(self) -> int: ...

    @property
    def displayed_number(self) -> str: ...

    @property
    def title(self) -> str: ...

    @property
    def start_page(self) -> int: ...

    @property
    def end_page(self) -> int: ...

    @property
    def content(self) -> str: ...

    @property
    def lines(self) -> tuple["RuleTextLine", ...]: ...


class RuleTextLine(Protocol):
    @property
    def page(self) -> int: ...

    @property
    def text(self) -> str: ...


class RuleStructure(Protocol):
    @property
    def sections(self) -> tuple[RuleSection, ...]: ...

    @property
    def missing_sections(self) -> tuple[int, ...]: ...

    @property
    def duplicate_sections(self) -> tuple[int, ...]: ...

    @property
    def sections_in_order(self) -> bool: ...


class StructuralRule(Protocol):
    @property
    def rule_id(self) -> str: ...

    def evaluate(self, context: RuleContext) -> RuleResult: ...


class RuleSetRepository(Protocol):
    async def get_active(self) -> RuleSet: ...


@dataclass(frozen=True, slots=True)
class _FunctionalRule:
    rule_id: str
    evaluator: Callable[[RuleContext], RuleResult]

    def evaluate(self, context: RuleContext) -> RuleResult:
        return self.evaluator(context)


@dataclass(frozen=True, slots=True)
class _SectionContentRule:
    spec: SectionContentSpec

    @property
    def rule_id(self) -> str:
        return self.spec.rule_id

    def evaluate(self, context: RuleContext) -> RuleResult:
        return _evaluate_section_content(context, self.spec)


class RuleEngine:
    def __init__(self, rules: tuple[StructuralRule, ...] | None = None) -> None:
        self._rules = _INITIAL_RULES if rules is None else rules

    def evaluate(self, rule_set: RuleSet, context: RuleContext) -> RuleEvaluation:
        configured_ids = tuple(definition.rule_id for definition in rule_set.definitions)
        evaluator_ids = tuple(rule.rule_id for rule in self._rules)
        if configured_ids != evaluator_ids:
            raise RuleConfigurationError(
                "As definições persistidas não correspondem aos avaliadores disponíveis."
            )
        definitions = {definition.rule_id: definition for definition in rule_set.definitions}
        for definition in rule_set.definitions:
            if definition.rule_set_version != rule_set.version:
                raise RuleConfigurationError("A versão de uma regra é incompatível com o conjunto.")

        results = tuple(rule.evaluate(context) for rule in self._rules)
        for result in results:
            if result.status not in definitions[result.rule_id].possible_statuses:
                raise RuleConfigurationError("Uma regra produziu um status não configurado.")
        return RuleEvaluation(
            rule_set_version=rule_set.version,
            definitions=rule_set.definitions,
            results=results,
        )


class RuleService:
    def __init__(
        self,
        repository: RuleSetRepository,
        engine: RuleEngine | None = None,
    ) -> None:
        self._repository = repository
        self._engine = engine or RuleEngine()

    async def evaluate(self, document: RuleDocument, structure: RuleStructure) -> RuleEvaluation:
        rule_set = await self._repository.get_active()
        return self._engine.evaluate(rule_set, RuleContext(document=document, structure=structure))


def _not_evaluable(rule_id: str) -> RuleResult:
    return RuleResult(
        rule_id=rule_id,
        status=RuleStatus.NOT_EVALUABLE,
        section_number=None,
        pages=(),
        justification="A extração ou a estrutura é insuficiente para avaliar esta regra.",
    )


def _extraction_is_insufficient(context: RuleContext) -> bool:
    return context.document.text_extraction_quality == "insuficiente"


def _section_pages(context: RuleContext) -> tuple[int, ...]:
    return tuple(dict.fromkeys(section.start_page for section in context.structure.sections))


def _evaluate_presence(context: RuleContext) -> RuleResult:
    rule_id = "FDS-EST-001"
    if _extraction_is_insufficient(context):
        return _not_evaluable(rule_id)
    if context.structure.missing_sections:
        missing = ", ".join(map(str, context.structure.missing_sections))
        return RuleResult(
            rule_id,
            RuleStatus.NON_COMPLIANT,
            None,
            _section_pages(context),
            f"Seções ausentes: {missing}.",
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        None,
        _section_pages(context),
        "As 16 seções obrigatórias foram identificadas.",
    )


def _evaluate_uniqueness(context: RuleContext) -> RuleResult:
    rule_id = "FDS-EST-002"
    if _extraction_is_insufficient(context):
        return _not_evaluable(rule_id)
    problems: list[str] = []
    if context.structure.missing_sections:
        problems.append("há seções ausentes")
    if context.structure.duplicate_sections:
        duplicated = ", ".join(map(str, context.structure.duplicate_sections))
        problems.append(f"seções duplicadas: {duplicated}")
    if problems:
        return RuleResult(
            rule_id,
            RuleStatus.NON_COMPLIANT,
            None,
            _section_pages(context),
            "; ".join(problems).capitalize() + ".",
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        None,
        _section_pages(context),
        "Cada seção principal aparece exatamente uma vez.",
    )


def _evaluate_order(context: RuleContext) -> RuleResult:
    rule_id = "FDS-EST-003"
    if _extraction_is_insufficient(context):
        return _not_evaluable(rule_id)
    complete = not context.structure.missing_sections and not context.structure.duplicate_sections
    if not complete or not context.structure.sections_in_order:
        observed = ", ".join(str(section.number) for section in context.structure.sections)
        return RuleResult(
            rule_id,
            RuleStatus.NON_COMPLIANT,
            None,
            _section_pages(context),
            "A sequência estrutural observada não é completa e crescente: "
            f"{observed or 'nenhuma'}.",
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        None,
        _section_pages(context),
        "As seções aparecem na sequência completa de 1 a 16.",
    )


def _evaluate_numbering(context: RuleContext) -> RuleResult:
    rule_id = "FDS-EST-004"
    if _extraction_is_insufficient(context) or context.structure.missing_sections:
        return _not_evaluable(rule_id)
    variants = tuple(
        section
        for section in context.structure.sections
        if section.displayed_number != str(section.number)
    )
    if variants:
        example = variants[0]
        evidence = tuple(
            RuleEvidence(
                section.start_page,
                (
                    f'Numeração encontrada: "{section.displayed_number}". '
                    f'Numeração esperada: "{section.number}". '
                    f'Seção: "{section.title}". '
                    "O que revisar: o número antes do título. "
                    "O título da seção não é o motivo deste alerta."
                ),
                source_text=section.displayed_number,
                found=section.displayed_number,
                expected=str(section.number),
                correction=(
                    f'Substitua a numeração "{section.displayed_number}" por "{section.number}" '
                    "antes do título da seção."
                ),
            )
            for section in variants
        )
        return RuleResult(
            rule_id,
            RuleStatus.ATTENTION,
            None,
            tuple(dict.fromkeys(section.start_page for section in variants)),
            (
                "O que está diferente: a numeração impressa não corresponde ao número inteiro "
                f"esperado. Quantidade de seções afetadas: {len(variants)}. "
                f'Exemplo: foi encontrado "{example.displayed_number}", mas o padrão esperado '
                f'é "{example.number}". '
                "O que revisar: somente o número antes do título; o texto do título não é o "
                "motivo deste alerta."
            ),
            evidence=evidence,
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        None,
        _section_pages(context),
        "A numeração impressa corresponde aos números inteiros padronizados.",
    )


def _evaluate_titles(context: RuleContext) -> RuleResult:
    rule_id = "FDS-EST-005"
    if _extraction_is_insufficient(context) or context.structure.missing_sections:
        return _not_evaluable(rule_id)
    variants = tuple(
        section
        for section in context.structure.sections
        if _normalize_title(section.title) != _normalize_title(EXPECTED_TITLES[section.number])
    )
    if variants:
        evidence = tuple(
            RuleEvidence(
                page=section.start_page,
                text=(
                    f'Seção {section.number}: título encontrado "{section.title}". '
                    f'Título esperado "{EXPECTED_TITLES[section.number]}".'
                ),
                source_text=section.title,
                found=section.title,
                expected=EXPECTED_TITLES[section.number],
                correction=(
                    f"Substitua o título da seção {section.number} por "
                    f'"{EXPECTED_TITLES[section.number]}".'
                ),
            )
            for section in variants
        )
        return RuleResult(
            rule_id,
            RuleStatus.NON_COMPLIANT,
            None,
            tuple(dict.fromkeys(section.start_page for section in variants)),
            (
                f"Foram encontrados {len(variants)} títulos diferentes do padrão: "
                + ", ".join(
                    f"seção {section.number} (p. {section.start_page})" for section in variants
                )
                + "."
            ),
            evidence=evidence,
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        None,
        _section_pages(context),
        "Os títulos diferem, quando aplicável, apenas na tipografia autorizada.",
    )


def _evaluate_content(context: RuleContext) -> RuleResult:
    rule_id = "FDS-EST-006"
    if _extraction_is_insufficient(context) or context.structure.missing_sections:
        return _not_evaluable(rule_id)
    empty = tuple(section for section in context.structure.sections if not section.content)
    if empty:
        return RuleResult(
            rule_id,
            RuleStatus.ATTENTION,
            None,
            tuple(dict.fromkeys(section.start_page for section in empty)),
            f"Foram encontradas {len(empty)} seções sem conteúdo identificável.",
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        None,
        _section_pages(context),
        "Todas as seções possuem conteúdo identificável.",
    )


def _evaluate_traceability(context: RuleContext) -> RuleResult:
    rule_id = "FDS-EST-007"
    if _extraction_is_insufficient(context) or context.structure.missing_sections:
        return _not_evaluable(rule_id)
    invalid = tuple(
        section
        for section in context.structure.sections
        if section.start_page < 1 or section.end_page < section.start_page
    )
    if invalid:
        return _not_evaluable(rule_id)
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        None,
        _section_pages(context),
        "Todas as seções possuem limites rastreáveis por página.",
    )


def _normalize_title(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    without_accents = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    typographic = re.sub(r"[^\w]+", " ", without_accents.casefold())
    return " ".join(typographic.split()).rstrip(".")


def _evaluate_section_content(context: RuleContext, spec: SectionContentSpec) -> RuleResult:
    sections = tuple(
        section for section in context.structure.sections if section.number == spec.section_number
    )
    if _extraction_is_insufficient(context):
        return RuleResult(
            spec.rule_id,
            RuleStatus.NOT_EVALUABLE,
            spec.section_number,
            (),
            "A extração é insuficiente para identificar os campos mínimos da seção.",
            fields=tuple(_unresolved_field(field) for field in spec.fields),
        )
    if not sections:
        return RuleResult(
            spec.rule_id,
            RuleStatus.NOT_EVALUABLE,
            spec.section_number,
            (),
            "A seção não foi identificada; seus campos mínimos estão ausentes.",
            fields=tuple(
                RuleFieldResult(
                    field.field_id,
                    field.label,
                    RuleFieldStatus.ABSENT,
                    None,
                    None,
                )
                for field in spec.fields
            ),
        )

    lines = tuple(
        (line.page, line.text)
        for section in sections
        for line in (
            section.lines
            or tuple(
                _FallbackLine(section.start_page, text)
                for text in section.content.splitlines()
                if text.strip()
            )
        )
    )
    fields = tuple(_evaluate_field(field, lines) for field in spec.fields)
    if (not_applicable := _find_not_applicable_declaration(spec, lines)) is not None:
        page, evidence_text = not_applicable
        fields = tuple(
            RuleFieldResult(
                field.field_id,
                field.label,
                RuleFieldStatus.NOT_APPLICABLE,
                page,
                evidence_text,
            )
            if field.status is RuleFieldStatus.NOT_IDENTIFIED
            else field
            for field in fields
        )
    unresolved = sum(
        field.status in {RuleFieldStatus.EMPTY, RuleFieldStatus.NOT_IDENTIFIED} for field in fields
    )
    status = RuleStatus.ATTENTION if unresolved or len(sections) > 1 else RuleStatus.COMPLIANT
    counts = {field_status: 0 for field_status in RuleFieldStatus}
    for field in fields:
        counts[field.status] += 1
    message = (
        f"Seção {spec.section_number}: {counts[RuleFieldStatus.PRESENT]} presentes, "
        f"{counts[RuleFieldStatus.NOT_APPLICABLE]} não aplicáveis, "
        f"{counts[RuleFieldStatus.NOT_AVAILABLE]} não disponíveis, "
        f"{counts[RuleFieldStatus.EMPTY]} vazios e "
        f"{counts[RuleFieldStatus.NOT_IDENTIFIED]} não identificados."
    )
    evidence = tuple(
        RuleEvidence(field.page, field.evidence)
        for field in fields
        if field.page is not None and field.evidence is not None
    )
    return RuleResult(
        spec.rule_id,
        status,
        spec.section_number,
        tuple(dict.fromkeys(item.page for item in evidence)),
        message,
        evidence=tuple(dict.fromkeys(evidence)),
        fields=fields,
    )


@dataclass(frozen=True, slots=True)
class _FallbackLine:
    page: int
    text: str


def _unresolved_field(field: ContentFieldSpec) -> RuleFieldResult:
    return RuleFieldResult(
        field.field_id,
        field.label,
        RuleFieldStatus.NOT_IDENTIFIED,
        None,
        None,
    )


def _find_not_applicable_declaration(
    spec: SectionContentSpec,
    lines: tuple[tuple[int, str], ...],
) -> tuple[int, str] | None:
    triggers = tuple(_normalize_title(trigger) for trigger in spec.not_applicable_when)
    for page, text in lines:
        normalized = _normalize_title(text)
        if any(_contains_phrase(normalized, trigger) for trigger in triggers):
            return page, text.strip()[:300]
    return None


def _evaluate_field(
    field: ContentFieldSpec,
    lines: tuple[tuple[int, str], ...],
) -> RuleFieldResult:
    aliases = tuple(_normalize_title(alias) for alias in field.aliases)
    candidates: list[RuleFieldResult] = []
    for index, (page, text) in enumerate(lines):
        normalized = _normalize_title(text)
        matching_alias = next(
            (
                alias
                for alias in sorted(aliases, key=len, reverse=True)
                if _field_alias_matches(field, normalized, alias)
            ),
            None,
        )
        if matching_alias is None:
            continue
        evidence = text.strip()[:300]
        status_text = normalized
        has_following_value = False
        if _alias_ends_line(normalized, matching_alias) and index + 1 < len(lines):
            next_text = lines[index + 1][1].strip()
            next_normalized = _normalize_title(next_text)
            next_is_field_label = _contains_known_field_alias(next_normalized)
            if _has_explicit_availability_status(next_normalized) and not next_is_field_label:
                status_text = f"{status_text} {next_normalized}"
                evidence = f"{evidence} {next_text}"[:300]
            elif re.search(r":\s*$", text) and not next_is_field_label:
                has_following_value = bool(next_normalized)
                evidence = f"{evidence} {next_text}"[:300]
        candidates.append(
            RuleFieldResult(
                field.field_id,
                field.label,
                _field_status(
                    status_text,
                    text,
                    has_following_value=has_following_value or field.allows_block_value,
                ),
                page,
                evidence,
            )
        )
    if not candidates:
        return _unresolved_field(field)
    priority = {
        RuleFieldStatus.PRESENT: 4,
        RuleFieldStatus.NOT_APPLICABLE: 3,
        RuleFieldStatus.NOT_AVAILABLE: 2,
        RuleFieldStatus.EMPTY: 1,
    }
    return max(candidates, key=lambda candidate: priority[candidate.status])


def _alias_ends_line(text: str, alias: str) -> bool:
    match = re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", text)
    return match is not None and not text[match.end() :].strip()


def _field_alias_matches(field: ContentFieldSpec, text: str, alias: str) -> bool:
    match = re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", text)
    if match is None:
        return False
    if not field.match_at_line_start:
        return True
    prefix = text[: match.start()].strip()
    return not prefix or re.fullmatch(r"(?:(?:\d+\s*)+|[a-z])", prefix) is not None


def _has_explicit_availability_status(text: str) -> bool:
    return any(
        phrase in text
        for phrase in (
            "nao aplicavel",
            "nao se aplica",
            "not applicable",
            "nao disponivel",
            "nao informado",
            "not available",
        )
    )


def _contains_known_field_alias(text: str) -> bool:
    return any(
        _contains_phrase(text, _normalize_title(alias))
        for spec in SECTION_CONTENT_SPECS
        for field in spec.fields
        for alias in field.aliases
    )


def _field_status(
    normalized: str,
    original: str,
    *,
    has_following_value: bool,
) -> RuleFieldStatus:
    if any(phrase in normalized for phrase in ("nao aplicavel", "nao se aplica", "not applicable")):
        return RuleFieldStatus.NOT_APPLICABLE
    if any(phrase in normalized for phrase in ("nao disponivel", "nao informado", "not available")):
        return RuleFieldStatus.NOT_AVAILABLE
    if re.search(r":\s*$", original) and not has_following_value:
        return RuleFieldStatus.EMPTY
    return RuleFieldStatus.PRESENT


def _contains_phrase(text: str, phrase: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", text) is not None


_CROSS_REFERENCE_PATTERN = re.compile(
    r"\b(?:ver|vide|consultar|consulte)\s+(?:a\s+)?secao\s+(?P<number>\d{1,2})\b"
)

_GHS_STATEMENT_CODE_PATTERN = re.compile(
    r"(?<!\w)(?P<code>[HP]\d{3}[A-Za-z]{0,2})(?!\w)", re.IGNORECASE
)
_GHS_PICTOGRAM_CODE_PATTERN = re.compile(r"(?<!\w)GHS\s*0?[1-9](?!\d)", re.IGNORECASE)
_COMBINED_HAZARD_CODE_PATTERN = re.compile(
    r"(?<!\w)H\d{3}[A-Za-z]{0,2}(?:\s*\+\s*H\d{3}[A-Za-z]{0,2})+(?!\w)",
    re.IGNORECASE,
)
_CAS_NUMBER_PATTERN = re.compile(r"(?<!\d)\d{2,7}-\d{2}-\d(?!\d)")
_CAS_NUMBER_AT_START_PATTERN = re.compile(r"^\s*\d{2,7}-\d{2}-\d(?!\d)")
_CONCENTRATION_VALUE_PATTERN = re.compile(
    r"^\s*(?:[<>]=?\s*)?\d+(?:[.,]\d+)?(?:\s*(?:-|a)\s*\d+(?:[.,]\d+)?)?\s*%?\s*$",
    re.IGNORECASE,
)
_CLASSIFICATION_CATEGORY_PATTERN = re.compile(r"\b(?:1[abc]?|2[ab]?|3|4|5)\s*$", re.IGNORECASE)
_LAYOUT_ROW_Y_TOLERANCE = 2.0
_CLASSIFICATION_HEADING_PHRASES = (
    "classificacao do ghs",
    "classificacao da substancia ou mistura",
    "classificacao de perigo da mistura",
    "classificacao de perigo do produto",
    "sistema de classificacao adotado",
)
_NON_HAZARDOUS_DECLARATIONS = (
    "nao classificado como perigoso de acordo com a abnt nbr 14725",
    "nao classificado como perigoso conforme ghs da onu",
)


def _canonical_statement_code(code: str) -> str:
    normalized_prefix = code[0].upper() + code[1:]
    known_codes = (
        VALID_HAZARD_STATEMENT_CODES
        | VALID_PRECAUTIONARY_STATEMENT_CODES
        | frozenset(HAZARD_STATEMENT_PHRASES)
    )
    if normalized_prefix in known_codes:
        return normalized_prefix
    if normalized_prefix.startswith(("H360", "H361")) and len(normalized_prefix) > 4:
        return normalized_prefix
    casefold_matches = tuple(
        candidate
        for candidate in known_codes
        if candidate.casefold() == normalized_prefix.casefold()
    )
    return casefold_matches[0] if len(casefold_matches) == 1 else normalized_prefix


_HAZARD_CLASS_ALIASES = {
    "explosives": ("explosivo",),
    "flammable_gas": ("gases inflamaveis", "gas inflamavel"),
    "aerosol": ("aerossois", "aerossol"),
    "flammable_liquid": ("liquidos inflamaveis", "liquido inflamavel"),
    "flammable_solid": ("solidos inflamaveis", "solido inflamavel"),
    "self_reactive": ("substancias e misturas autorreativas", "autorreativ"),
    "pyrophoric": ("piroforic",),
    "self_heating": ("autoaquecimento", "auto aquecimento"),
    "water_reactive": ("em contato com a agua emitem gases inflamaveis",),
    "oxidizing_gas": ("gases oxidantes", "gas oxidante"),
    "oxidizing_liquid_solid": ("liquidos oxidantes", "solidos oxidantes", "oxidante"),
    "gas_under_pressure": ("gases sob pressao", "gas sob pressao"),
    "corrosive_to_metals": ("corrosivo para os metais", "corrosao para os metais"),
    "acute_oral": ("toxicidade aguda oral", "toxicidade aguda por via oral"),
    "aspiration": ("perigo por aspiracao",),
    "acute_dermal": ("toxicidade aguda dermica", "toxicidade aguda por via dermica"),
    "skin_corrosion": (
        "corrosao irritacao da pele",
        "corrosao e irritacao a pele",
        "corrosao irritacao cutanea",
        "corrosivo para pele",
        "corrosivo para a pele",
    ),
    "skin_sensitization": (
        "sensibilizacao da pele",
        "sensibilizacao a pele",
        "sensibilizante a pele",
    ),
    "eye_damage": (
        "lesoes oculares graves",
        "lesoes oculares irritacao ocular graves",
        "irritacao ocular",
    ),
    "acute_inhalation": ("toxicidade aguda inalacao", "toxicidade inalatoria"),
    "respiratory_sensitization": ("sensibilizacao respiratoria",),
    "stot_single": ("orgaos alvo especificos exposicao unica", "exposicao unica"),
    "mutagenicity": ("mutagenicidade em celulas germinativas", "mutagenicidade"),
    "carcinogenicity": ("carcinogenicidade",),
    "reproductive": ("toxicidade a reproducao", "toxicidade reprodutiva"),
    "stot_repeated": ("orgaos alvo especificos exposicao repetida", "exposicao repetida"),
    "aquatic_acute": (
        "ambiente aquatico perigo agudo",
        "ambiente aquatico agudo",
        "toxicidade aguda para o ambiente aquatico",
    ),
    "aquatic_chronic": (
        "ambiente aquatico perigo cronico",
        "ambiente aquatico cronico",
        "toxicidade cronica para o ambiente aquatico",
    ),
    "ozone": ("camada de ozonio",),
}


def _section_lines(context: RuleContext, number: int) -> tuple[_FallbackLine | RuleTextLine, ...]:
    return tuple(
        line
        for section in context.structure.sections
        if section.number == number
        for line in (
            section.lines
            or tuple(
                _FallbackLine(section.start_page, text)
                for text in section.content.splitlines()
                if text.strip()
            )
        )
    )


def _evaluate_statement_codes(
    context: RuleContext,
    *,
    rule_id: str,
    prefix: str,
    valid_codes: frozenset[str],
    statement_name: str,
) -> RuleResult:
    if _extraction_is_insufficient(context) or not any(
        section.number == 2 for section in context.structure.sections
    ):
        return RuleResult(
            rule_id,
            RuleStatus.NOT_EVALUABLE,
            2,
            (),
            "A extração ou a Seção 2 é insuficiente para avaliar esta regra.",
        )

    occurrences: list[tuple[int, str, str]] = []
    for line in _section_lines(context, 2):
        for match in _GHS_STATEMENT_CODE_PATTERN.finditer(line.text):
            code = _canonical_statement_code(match.group("code"))
            if code.startswith(prefix):
                occurrences.append((line.page, code, line.text.strip()[:300]))

    invalid = tuple(item for item in occurrences if item[1] not in valid_codes)
    selected = invalid or tuple(occurrences)
    evidence = tuple(
        dict.fromkeys(RuleEvidence(page=page, text=text) for page, _, text in selected)
    )
    if invalid:
        codes = ", ".join(dict.fromkeys(code for _, code, _ in invalid))
        return RuleResult(
            rule_id,
            RuleStatus.NON_COMPLIANT,
            2,
            tuple(dict.fromkeys(page for page, _, _ in invalid)),
            f"Códigos inválidos de {statement_name}: {codes}.",
            evidence=evidence,
        )
    if occurrences:
        unique_codes = tuple(dict.fromkeys(code for _, code, _ in occurrences))
        return RuleResult(
            rule_id,
            RuleStatus.COMPLIANT,
            2,
            tuple(dict.fromkeys(page for page, _, _ in occurrences)),
            f"Os {len(unique_codes)} códigos de {statement_name} identificados são válidos.",
            evidence=evidence,
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        2,
        (),
        f"Nenhum código opcional de {statement_name} foi identificado.",
    )


def _evaluate_hazard_statement_codes(context: RuleContext) -> RuleResult:
    return _evaluate_statement_codes(
        context,
        rule_id="FDS-CRZ-002",
        prefix="H",
        valid_codes=VALID_HAZARD_STATEMENT_CODES,
        statement_name="frase de perigo",
    )


def _evaluate_precautionary_statement_codes(context: RuleContext) -> RuleResult:
    return _evaluate_statement_codes(
        context,
        rule_id="FDS-CRZ-003",
        prefix="P",
        valid_codes=VALID_PRECAUTIONARY_STATEMENT_CODES,
        statement_name="frase de precaução",
    )


def _evaluate_pictogram_codes(context: RuleContext) -> RuleResult:
    rule_id = "FDS-CRZ-004"
    if _extraction_is_insufficient(context) or not any(
        section.number == 2 for section in context.structure.sections
    ):
        return RuleResult(
            rule_id,
            RuleStatus.NOT_EVALUABLE,
            2,
            (),
            "A extração ou a Seção 2 é insuficiente para avaliar esta regra.",
        )

    occurrences = tuple(
        (line.page, match.group().upper().replace(" ", ""), line.text.strip()[:300])
        for line in _section_lines(context, 2)
        for match in _GHS_PICTOGRAM_CODE_PATTERN.finditer(line.text)
    )
    if occurrences:
        codes = ", ".join(dict.fromkeys(code for _, code, _ in occurrences))
        evidence = tuple(
            dict.fromkeys(RuleEvidence(page=page, text=text) for page, _, text in occurrences)
        )
        return RuleResult(
            rule_id,
            RuleStatus.NON_COMPLIANT,
            2,
            tuple(dict.fromkeys(page for page, _, _ in occurrences)),
            f"Códigos de pictograma não permitidos na FDS: {codes}.",
            evidence=evidence,
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        2,
        (),
        "Nenhum código de pictograma proibido foi identificado na Seção 2.",
    )


def _statement_window(
    lines: tuple[_FallbackLine | RuleTextLine, ...], index: int, *, size: int = 3
) -> str:
    page = lines[index].page
    selected: list[str] = []
    for line in lines[index:]:
        if line.page != page:
            break
        if (
            selected
            and _GHS_STATEMENT_CODE_PATTERN.search(line.text)
            and not selected[-1].rstrip().endswith("+")
        ):
            break
        if line.text.strip():
            selected.append(line.text.strip())
        if len(selected) == size:
            break
    return " ".join(selected)[:900]


def _hazard_phrase_fragment(phrase: str) -> str:
    fixed = phrase.split("(", maxsplit=1)[0].replace("...", " ").strip()
    return _normalize_title(fixed)


def _hazard_expressions(text: str) -> tuple[str, ...]:
    combined = tuple(match.group() for match in _COMBINED_HAZARD_CODE_PATTERN.finditer(text))
    covered = {
        _canonical_statement_code(code)
        for expression in combined
        for code in re.findall(r"H\d{3}[A-Za-z]{0,2}", expression, re.IGNORECASE)
    }
    individual = tuple(
        match.group("code")
        for match in _GHS_STATEMENT_CODE_PATTERN.finditer(text)
        if match.group("code").upper().startswith("H")
        and _canonical_statement_code(match.group("code")) not in covered
    )
    return combined + individual


def _canonical_hazard_expression(expression: str) -> str:
    codes = re.findall(r"H\d{3}[A-Za-z]{0,2}", expression, re.IGNORECASE)
    canonical_codes = tuple(_canonical_statement_code(code) for code in codes)
    if len(canonical_codes) > 1:
        return " + ".join(canonical_codes)
    return canonical_codes[0]


def _evaluate_hazard_statement_text(context: RuleContext) -> RuleResult:
    rule_id = "FDS-CRZ-005"
    lines = _section_lines(context, 2)
    if _extraction_is_insufficient(context) or not lines:
        return RuleResult(
            rule_id,
            RuleStatus.NOT_EVALUABLE,
            2,
            (),
            "A extração ou a Seção 2 é insuficiente para comparar códigos e frases de perigo.",
        )

    checked: list[tuple[int, str, str]] = []
    mismatches: list[tuple[int, str, str]] = []
    for index, line in enumerate(lines):
        window = _statement_window(lines, index)
        normalized_window = _normalize_title(window)
        for expression in _hazard_expressions(line.text):
            canonical = _canonical_hazard_expression(expression)
            expected = HAZARD_STATEMENT_PHRASES.get(canonical)
            if expected is None:
                continue
            item = (line.page, canonical, window[:300])
            checked.append(item)
            if not _contains_phrase(normalized_window, _hazard_phrase_fragment(expected)):
                mismatches.append(item)

    selected = mismatches or checked
    evidence = tuple(
        dict.fromkeys(RuleEvidence(page=page, text=text) for page, _, text in selected)
    )
    if mismatches:
        codes = ", ".join(dict.fromkeys(code for _, code, _ in mismatches))
        return RuleResult(
            rule_id,
            RuleStatus.ATTENTION,
            2,
            tuple(dict.fromkeys(page for page, _, _ in mismatches)),
            f"A redação normativa das frases de perigo requer conferência para: {codes}.",
            evidence=evidence,
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        2,
        tuple(dict.fromkeys(page for page, _, _ in checked)),
        (
            f"As {len(checked)} frases H identificadas preservam a redação normativa fixa."
            if checked
            else "Nenhum código H opcional foi identificado para comparação textual."
        ),
        evidence=evidence,
    )


def _precaution_phrase_fragment(phrase: str) -> str:
    fixed = re.split(r"\.\.\.|\[|\(|/", phrase, maxsplit=1)[0].strip()
    return _normalize_title(fixed)


def _evaluate_precautionary_statement_text(context: RuleContext) -> RuleResult:
    rule_id = "FDS-CRZ-006"
    lines = _section_lines(context, 2)
    if _extraction_is_insufficient(context) or not lines:
        return RuleResult(
            rule_id,
            RuleStatus.NOT_EVALUABLE,
            2,
            (),
            "A extração ou a Seção 2 é insuficiente para conferir as frases de precaução.",
        )
    checked: list[tuple[int, str, str]] = []
    mismatches: list[tuple[int, str, str]] = []
    for index, line in enumerate(lines):
        codes = tuple(
            _canonical_statement_code(match.group("code"))
            for match in _GHS_STATEMENT_CODE_PATTERN.finditer(line.text)
            if match.group("code").upper().startswith("P")
        )
        if not codes:
            continue
        window = _statement_window(lines, index)
        normalized_window = _normalize_title(window)
        for code in codes:
            expected = PRECAUTIONARY_STATEMENT_PHRASES.get(code)
            if expected is None:
                continue
            item = (line.page, code, window[:300])
            checked.append(item)
            if not _contains_phrase(normalized_window, _precaution_phrase_fragment(expected)):
                mismatches.append(item)
    selected = mismatches or checked
    evidence = tuple(dict.fromkeys(RuleEvidence(page, text) for page, _, text in selected))
    if mismatches:
        mismatched_codes = ", ".join(dict.fromkeys(code for _, code, _ in mismatches))
        return RuleResult(
            rule_id,
            RuleStatus.ATTENTION,
            2,
            tuple(dict.fromkeys(page for page, _, _ in mismatches)),
            (
                "A redação normativa das frases de precaução requer conferência para: "
                f"{mismatched_codes}."
            ),
            evidence=evidence,
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        2,
        tuple(dict.fromkeys(page for page, _, _ in checked)),
        (
            "As frases P identificadas preservam a redação normativa fixa."
            if checked
            else "Nenhum código P opcional foi identificado para conferência textual."
        ),
        evidence=evidence,
    )


def _visual_hazard_rows(
    context: RuleContext,
    codes: tuple[str, ...],
) -> tuple[RuleEvidence, ...]:
    section_two = next(section for section in context.structure.sections if section.number == 2)

    classification_pages = frozenset(
        page.number
        for page in context.document.pages
        if any(
            phrase in _normalize_title(block.text)
            for block in page.blocks
            for phrase in _CLASSIFICATION_HEADING_PHRASES
        )
    )

    rows: list[tuple[int, int, float, RuleEvidence]] = []
    for page in context.document.pages:
        if (
            page.number not in classification_pages
            or not section_two.start_page <= page.number <= section_two.end_page
        ):
            continue
        positioned = tuple(
            (block.position, block)
            for block in page.blocks
            if block.text.strip() and block.position is not None
        )
        ordered = sorted(positioned, key=lambda item: (-item[0].y, item[0].x))
        grouped: list[list[tuple[RuleTextPosition, RuleTextBlock]]] = []
        row_y_positions: list[float] = []
        for position, block in ordered:
            if not grouped or abs(position.y - row_y_positions[-1]) > _LAYOUT_ROW_Y_TOLERANCE:
                grouped.append([(position, block)])
                row_y_positions.append(position.y)
            else:
                grouped[-1].append((position, block))
        for row_y, row in zip(row_y_positions, grouped, strict=True):
            text = " ".join(
                block.text.strip() for _, block in sorted(row, key=lambda item: item[0].x)
            )[:300]
            row_codes = tuple(
                _canonical_statement_code(match.group("code"))
                for match in _GHS_STATEMENT_CODE_PATTERN.finditer(text)
            )
            if not any(code in row_codes for code in codes):
                continue
            category_priority = 0 if _CLASSIFICATION_CATEGORY_PATTERN.search(text) else 1
            rows.append(
                (
                    category_priority,
                    page.number,
                    -row_y,
                    RuleEvidence(page.number, text),
                )
            )
    return tuple(dict.fromkeys(item[3] for item in sorted(rows)))


def _classification_text(
    context: RuleContext,
    codes: tuple[str, ...],
) -> tuple[str, tuple[RuleEvidence, ...]]:
    lines = _section_lines(context, 2)
    start = next(
        (index for index, line in enumerate(lines) if "classific" in _normalize_title(line.text)),
        None,
    )
    selected: list[_FallbackLine | RuleTextLine] = []
    if start is not None:
        for line in lines[start : start + 30]:
            normalized = _normalize_title(line.text)
            if selected and (
                "elementos de rotulagem" in normalized or "palavra de advertencia" in normalized
            ):
                break
            selected.append(line)
    visual_evidence = _visual_hazard_rows(context, codes)
    line_evidence = tuple(
        dict.fromkeys(
            RuleEvidence(line.page, line.text.strip()[:300])
            for line in selected
            if line.text.strip()
        )
    )
    evidence = tuple(dict.fromkeys(visual_evidence + line_evidence))
    text = _normalize_title(
        " ".join(line.text for line in selected)
        + " "
        + " ".join(item.text for item in visual_evidence)
    )
    return text, evidence


def _line_evidence(
    lines: tuple[_FallbackLine | RuleTextLine, ...],
    *,
    limit: int,
) -> tuple[RuleEvidence, ...]:
    return tuple(
        dict.fromkeys(
            RuleEvidence(line.page, line.text.strip()[:300]) for line in lines if line.text.strip()
        )
    )[:limit]


def _hazard_class_key(code: str) -> str | None:
    number = int(code[1:4])
    if 200 <= number <= 208 or number in {230, 231}:
        return "explosives"
    if number in {220, 221}:
        return "flammable_gas"
    if number in {222, 223, 229}:
        return "aerosol"
    if 224 <= number <= 227:
        return "flammable_liquid"
    if number == 228:
        return "flammable_solid"
    if 240 <= number <= 242:
        return "self_reactive"
    if number in {232, 250}:
        return "pyrophoric"
    if number in {251, 252}:
        return "self_heating"
    if number in {260, 261}:
        return "water_reactive"
    if number == 270:
        return "oxidizing_gas"
    if number in {271, 272}:
        return "oxidizing_liquid_solid"
    if number in {280, 281}:
        return "gas_under_pressure"
    if number == 290:
        return "corrosive_to_metals"
    if 300 <= number <= 303:
        return "acute_oral"
    if number in {304, 305}:
        return "aspiration"
    if 310 <= number <= 313:
        return "acute_dermal"
    if number in {314, 315, 316}:
        return "skin_corrosion"
    if number == 317:
        return "skin_sensitization"
    if 318 <= number <= 320:
        return "eye_damage"
    if 330 <= number <= 333:
        return "acute_inhalation"
    if number == 334:
        return "respiratory_sensitization"
    if number in {335, 336, 370, 371}:
        return "stot_single"
    if number in {340, 341}:
        return "mutagenicity"
    if number in {350, 351}:
        return "carcinogenicity"
    if 360 <= number <= 362:
        return "reproductive"
    if number in {372, 373}:
        return "stot_repeated"
    if 400 <= number <= 402:
        return "aquatic_acute"
    if 410 <= number <= 413:
        return "aquatic_chronic"
    if number == 420:
        return "ozone"
    return None


def _composition_record_evidence(
    lines: tuple[_FallbackLine | RuleTextLine, ...],
    *,
    limit: int,
) -> tuple[RuleEvidence, ...]:
    """Keep complete ingredient rows instead of generic composition headings."""
    cas_indexes = tuple(
        index for index, line in enumerate(lines) if _CAS_NUMBER_PATTERN.search(line.text)
    )
    selected: list[RuleEvidence] = []
    for position, cas_index in enumerate(cas_indexes[:limit]):
        next_cas_index = (
            cas_indexes[position + 1] if position + 1 < len(cas_indexes) else len(lines)
        )
        start = cas_index
        if _CAS_NUMBER_AT_START_PATTERN.search(lines[cas_index].text):
            for index in range(cas_index - 1, max(-1, cas_index - 7), -1):
                candidate = lines[index].text.strip()
                normalized = _normalize_title(candidate)
                if _CONCENTRATION_VALUE_PATTERN.fullmatch(candidate) or any(
                    marker in normalized
                    for marker in (
                        "componentes perigosos",
                        "nome quimico",
                        "substancia mistura",
                        "natureza quimica",
                    )
                ):
                    break
                if candidate:
                    start = index
        end = next_cas_index
        for index in range(cas_index, next_cas_index):
            if _CONCENTRATION_VALUE_PATTERN.fullmatch(lines[index].text):
                end = index + 1
                break
        record_text = " ".join(line.text.strip() for line in lines[start:end] if line.text.strip())[
            :300
        ]
        selected.append(RuleEvidence(lines[cas_index].page, record_text))
    return tuple(dict.fromkeys(selected))


def _evaluate_classification_hazard_consistency(context: RuleContext) -> RuleResult:
    rule_id = "FDS-CRZ-007"
    lines = _section_lines(context, 2)
    if _extraction_is_insufficient(context) or not lines:
        return RuleResult(rule_id, RuleStatus.NOT_EVALUABLE, 2, (), "A Seção 2 não é avaliável.")
    codes = tuple(
        dict.fromkeys(
            _canonical_statement_code(match.group("code"))
            for line in lines
            for match in _GHS_STATEMENT_CODE_PATTERN.finditer(line.text)
            if match.group("code").upper().startswith("H")
            and _canonical_statement_code(match.group("code")) in VALID_HAZARD_STATEMENT_CODES
        )
    )
    if not codes:
        return RuleResult(
            rule_id,
            RuleStatus.COMPLIANT,
            2,
            (),
            "Nenhum código H opcional foi identificado para correlação automática.",
        )
    classification, evidence = _classification_text(context, codes)
    unmatched = tuple(
        code
        for code in codes
        if (key := _hazard_class_key(code)) is None
        or not any(alias in classification for alias in _HAZARD_CLASS_ALIASES[key])
    )
    if unmatched:
        hazard_lines = tuple(
            line
            for line in lines
            if any(
                _canonical_statement_code(match.group("code")) in unmatched
                for match in _GHS_STATEMENT_CODE_PATTERN.finditer(line.text)
            )
        )
        review_evidence = tuple(
            dict.fromkeys(
                _line_evidence(hazard_lines, limit=8) + evidence + _line_evidence(lines, limit=8)
            )
        )[:8]
        return RuleResult(
            rule_id,
            RuleStatus.HUMAN_REVIEW,
            2,
            tuple(dict.fromkeys(item.page for item in review_evidence)),
            "A classificação declarada não confirmou automaticamente as classes dos códigos H: "
            + ", ".join(unmatched)
            + ".",
            evidence=review_evidence,
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        2,
        tuple(dict.fromkeys(item.page for item in evidence)),
        "As classes declaradas são compatíveis com todos os códigos H identificados.",
        evidence=evidence[:8],
    )


def _evaluate_non_hazardous_label_consistency(context: RuleContext) -> RuleResult:
    rule_id = "FDS-CRZ-008"
    lines = _section_lines(context, 2)
    if _extraction_is_insufficient(context) or not lines:
        return RuleResult(rule_id, RuleStatus.NOT_EVALUABLE, 2, (), "A Seção 2 não é avaliável.")
    declaration = next(
        (
            line
            for line in lines
            if any(phrase in _normalize_title(line.text) for phrase in _NON_HAZARDOUS_DECLARATIONS)
        ),
        None,
    )
    if declaration is None:
        return RuleResult(
            rule_id,
            RuleStatus.COMPLIANT,
            2,
            (),
            "Não há declaração explícita de produto não classificado para confrontar.",
        )
    label_spec = DETAIL_CONTENT_SPECS[0]
    field_lines = tuple((line.page, line.text) for line in lines)
    fields = tuple(_evaluate_field(field, field_lines) for field in label_spec.fields)
    contradictions = tuple(field for field in fields if field.status is RuleFieldStatus.PRESENT)
    codes = tuple(
        match.group("code").upper()
        for line in lines
        for match in _GHS_STATEMENT_CODE_PATTERN.finditer(line.text)
    )
    if contradictions or codes:
        evidence = (RuleEvidence(declaration.page, declaration.text.strip()[:300]),) + tuple(
            RuleEvidence(field.page, field.evidence)
            for field in contradictions
            if field.page is not None and field.evidence is not None
        )
        return RuleResult(
            rule_id,
            RuleStatus.NON_COMPLIANT,
            2,
            tuple(dict.fromkeys(item.page for item in evidence)),
            "A declaração de produto não classificado contradiz elementos de perigo presentes.",
            evidence=tuple(dict.fromkeys(evidence)),
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        2,
        (declaration.page,),
        "A ausência de elementos de rotulagem é coerente com a declaração de não classificação.",
        evidence=(RuleEvidence(declaration.page, declaration.text.strip()[:300]),),
    )


_FIRST_AID_CODES = {
    "4.1.a": frozenset({"H330", "H331", "H332", "H333", "H334", "H335", "H336"}),
    "4.1.b": frozenset({"H310", "H311", "H312", "H313", "H314", "H315", "H316", "H317"}),
    "4.1.c": frozenset({"H314", "H318", "H319", "H320"}),
    "4.1.d": frozenset({"H300", "H301", "H302", "H303", "H304", "H305"}),
}


def _evaluate_first_aid_hazard_consistency(context: RuleContext) -> RuleResult:
    rule_id = "FDS-CRZ-009"
    section_two = _section_lines(context, 2)
    section_four = _section_lines(context, 4)
    if _extraction_is_insufficient(context) or not section_two or not section_four:
        return RuleResult(
            rule_id,
            RuleStatus.NOT_EVALUABLE,
            4,
            (),
            "As Seções 2 e 4 são necessárias para avaliar primeiros socorros por perigo.",
        )
    codes = {
        match.group("code").upper()
        for line in section_two
        for match in _GHS_STATEMENT_CODE_PATTERN.finditer(line.text)
    }
    required_ids = {
        field_id
        for field_id, applicable_codes in _FIRST_AID_CODES.items()
        if codes & applicable_codes
    }
    if not required_ids:
        return RuleResult(
            rule_id,
            RuleStatus.COMPLIANT,
            4,
            (),
            "Nenhum código H identificado exige correlação automática com uma via de exposição.",
        )
    spec = DETAIL_CONTENT_SPECS[1]
    field_lines = tuple((line.page, line.text) for line in section_four)
    fields = tuple(
        _evaluate_field(field, field_lines)
        for field in spec.fields
        if field.field_id in required_ids
    )
    unresolved = tuple(
        field
        for field in fields
        if field.status in {RuleFieldStatus.EMPTY, RuleFieldStatus.NOT_IDENTIFIED}
    )
    selected = unresolved or fields
    evidence = tuple(
        RuleEvidence(field.page, field.evidence)
        for field in selected
        if field.page is not None and field.evidence is not None
    )
    return RuleResult(
        rule_id,
        RuleStatus.ATTENTION if unresolved else RuleStatus.COMPLIANT,
        4,
        tuple(dict.fromkeys(item.page for item in evidence)),
        (
            "Faltam medidas identificáveis para vias de exposição associadas aos perigos "
            "declarados."
            if unresolved
            else "As vias de primeiros socorros requeridas pelos códigos H foram identificadas."
        ),
        evidence=tuple(dict.fromkeys(evidence)),
        fields=fields,
    )


def _evaluate_composition_hazard_traceability(context: RuleContext) -> RuleResult:
    rule_id = "FDS-CRZ-010"
    section_two = _section_lines(context, 2)
    section_three = _section_lines(context, 3)
    if _extraction_is_insufficient(context) or not section_two or not section_three:
        return RuleResult(
            rule_id,
            RuleStatus.NOT_EVALUABLE,
            3,
            (),
            "As Seções 2 e 3 são necessárias para avaliar a rastreabilidade dos perigos.",
        )
    has_hazard_code = any(
        match.group("code").upper().startswith("H")
        for line in section_two
        for match in _GHS_STATEMENT_CODE_PATTERN.finditer(line.text)
    )
    if not has_hazard_code:
        return RuleResult(
            rule_id,
            RuleStatus.COMPLIANT,
            3,
            (),
            "Não há código H na Seção 2 para correlação automática com a composição.",
        )
    spec = SECTION_CONTENT_SPECS[2]
    field_lines = tuple((line.page, line.text) for line in section_three)
    fields = tuple(
        _evaluate_field(field, field_lines) for field in spec.fields if field.field_id != "3.1"
    )
    uncertain = tuple(field for field in fields if field.status is not RuleFieldStatus.PRESENT)
    selected = uncertain or fields
    field_evidence = tuple(
        RuleEvidence(field.page, field.evidence)
        for field in selected
        if field.page is not None and field.evidence is not None
    )
    hazard_lines = tuple(
        line
        for line in section_two
        if any(
            match.group("code").upper().startswith("H")
            for match in _GHS_STATEMENT_CODE_PATTERN.finditer(line.text)
        )
    )
    composition_records = _composition_record_evidence(section_three, limit=5)
    evidence = tuple(
        dict.fromkeys(
            _line_evidence(hazard_lines, limit=3)
            + composition_records
            + field_evidence
            + _line_evidence(section_three, limit=8)
        )
    )[:8]
    return RuleResult(
        rule_id,
        RuleStatus.HUMAN_REVIEW if uncertain else RuleStatus.COMPLIANT,
        3,
        tuple(dict.fromkeys(item.page for item in evidence)),
        (
            "A composição requer revisão para confirmar os ingredientes que sustentam os perigos."
            if uncertain
            else "Identidade, CAS e concentração estão rastreáveis para revisão dos perigos."
        ),
        evidence=evidence,
        fields=fields,
    )


def _evaluate_transport_consistency(context: RuleContext) -> RuleResult:
    rule_id = "FDS-CRZ-011"
    lines = _section_lines(context, 14)
    if _extraction_is_insufficient(context) or not lines:
        return RuleResult(rule_id, RuleStatus.NOT_EVALUABLE, 14, (), "A Seção 14 não é avaliável.")
    spec = DETAIL_CONTENT_SPECS[4]
    field_lines = tuple((line.page, line.text) for line in lines)
    fields = tuple(_evaluate_field(field, field_lines) for field in spec.fields)
    declaration = _find_not_applicable_declaration(spec, field_lines)
    transport_core = tuple(
        field
        for field in fields
        if field.field_id in {"14.1.a", "14.2.a", "14.3.a", "14.4.a", "14.5.a"}
    )
    populated = tuple(
        field
        for field in transport_core
        if field.status is RuleFieldStatus.PRESENT
        and not any(
            phrase in _normalize_title(field.evidence or "")
            for phrase in (
                "nao classificado como perigoso para o transporte",
                "nao e classificado como perigoso para transporte",
                "produto nao perigoso segundo os criterios da regulamentacao de transporte",
            )
        )
    )
    if declaration is not None and populated:
        page, text = declaration
        evidence = (RuleEvidence(page, text),) + tuple(
            RuleEvidence(field.page, field.evidence)
            for field in populated
            if field.page is not None and field.evidence is not None
        )
        return RuleResult(
            rule_id,
            RuleStatus.NON_COMPLIANT,
            14,
            tuple(dict.fromkeys(item.page for item in evidence)),
            "A declaração de transporte não perigoso contradiz dados de transporte preenchidos.",
            evidence=tuple(dict.fromkeys(evidence)),
            fields=transport_core,
        )
    un_number = next(field for field in transport_core if field.field_id == "14.1.a")
    missing_related = tuple(
        field
        for field in transport_core
        if field.field_id != "14.1.a"
        and field.status in {RuleFieldStatus.EMPTY, RuleFieldStatus.NOT_IDENTIFIED}
    )
    status = (
        RuleStatus.ATTENTION if un_number in populated and missing_related else RuleStatus.COMPLIANT
    )
    evidence = tuple(
        RuleEvidence(field.page, field.evidence)
        for field in (missing_related or transport_core)
        if field.page is not None and field.evidence is not None
    )
    return RuleResult(
        rule_id,
        status,
        14,
        tuple(dict.fromkeys(item.page for item in evidence)),
        (
            "Há número ONU preenchido sem todos os dados centrais de transporte identificáveis."
            if status is RuleStatus.ATTENTION
            else "A declaração de aplicabilidade e os dados centrais de transporte são coerentes."
        ),
        evidence=tuple(dict.fromkeys(evidence)),
        fields=transport_core,
    )


def _evaluate_cross_references(context: RuleContext) -> RuleResult:
    rule_id = "FDS-CRZ-001"
    if _extraction_is_insufficient(context):
        return _not_evaluable(rule_id)

    detected_sections = {section.number for section in context.structure.sections}
    references: list[tuple[int, int, str]] = []
    for section in context.structure.sections:
        lines = section.lines or tuple(
            _FallbackLine(section.start_page, text)
            for text in section.content.splitlines()
            if text.strip()
        )
        for line in lines:
            normalized = _normalize_title(line.text)
            for match in _CROSS_REFERENCE_PATTERN.finditer(normalized):
                remainder = normalized[match.end() :]
                if re.match(r"\s+(?:desta|da)\s+norma\b", remainder):
                    continue
                references.append((line.page, int(match.group("number")), line.text.strip()))

    invalid = tuple(
        reference
        for reference in references
        if reference[1] not in range(1, 17) or reference[1] not in detected_sections
    )
    selected = invalid or tuple(references)
    evidence = tuple(
        dict.fromkeys(RuleEvidence(page=page, text=text[:300]) for page, _, text in selected)
    )
    if invalid:
        targets = ", ".join(str(number) for _, number, _ in invalid)
        return RuleResult(
            rule_id,
            RuleStatus.ATTENTION,
            None,
            tuple(dict.fromkeys(page for page, _, _ in invalid)),
            f"Foram encontradas referências para seções não identificadas ou inválidas: {targets}.",
            evidence=evidence,
        )
    return RuleResult(
        rule_id,
        RuleStatus.COMPLIANT,
        None,
        tuple(dict.fromkeys(page for page, _, _ in references)),
        (
            f"As {len(references)} referências explícitas a outras seções são válidas."
            if references
            else "Não foram encontradas referências explícitas a outras seções."
        ),
        evidence=evidence,
    )


_INITIAL_RULES: tuple[StructuralRule, ...] = (
    _FunctionalRule("FDS-EST-001", _evaluate_presence),
    _FunctionalRule("FDS-EST-002", _evaluate_uniqueness),
    _FunctionalRule("FDS-EST-003", _evaluate_order),
    _FunctionalRule("FDS-EST-004", _evaluate_numbering),
    _FunctionalRule("FDS-EST-005", _evaluate_titles),
    _FunctionalRule("FDS-EST-006", _evaluate_content),
    _FunctionalRule("FDS-EST-007", _evaluate_traceability),
    *(_SectionContentRule(spec) for spec in SECTION_CONTENT_SPECS),
    *(_SectionContentRule(spec) for spec in DETAIL_CONTENT_SPECS),
    _FunctionalRule("FDS-CRZ-001", _evaluate_cross_references),
    _FunctionalRule("FDS-CRZ-002", _evaluate_hazard_statement_codes),
    _FunctionalRule("FDS-CRZ-003", _evaluate_precautionary_statement_codes),
    _FunctionalRule("FDS-CRZ-004", _evaluate_pictogram_codes),
    _FunctionalRule("FDS-CRZ-005", _evaluate_hazard_statement_text),
    _FunctionalRule("FDS-CRZ-006", _evaluate_precautionary_statement_text),
    _FunctionalRule("FDS-CRZ-007", _evaluate_classification_hazard_consistency),
    _FunctionalRule("FDS-CRZ-008", _evaluate_non_hazardous_label_consistency),
    _FunctionalRule("FDS-CRZ-009", _evaluate_first_aid_hazard_consistency),
    _FunctionalRule("FDS-CRZ-010", _evaluate_composition_hazard_traceability),
    _FunctionalRule("FDS-CRZ-011", _evaluate_transport_consistency),
)
