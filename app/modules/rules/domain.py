from dataclasses import dataclass
from enum import StrEnum


class RuleConfigurationError(Exception):
    """A configuração persistida das regras não pode ser executada."""


class RuleStatus(StrEnum):
    COMPLIANT = "conforme"
    NON_COMPLIANT = "nao_conforme"
    ATTENTION = "atencao"
    HUMAN_REVIEW = "revisao_humana"
    NOT_EVALUABLE = "nao_avaliavel"


class ValidationType(StrEnum):
    DETERMINISTIC = "deterministica"
    DETERMINISTIC_WITH_REVIEW = "deterministica_com_revisao"
    TECHNICAL = "tecnica"


class RuleFieldStatus(StrEnum):
    PRESENT = "presente"
    EMPTY = "vazio"
    NOT_APPLICABLE = "nao_aplicavel"
    NOT_AVAILABLE = "nao_disponivel"
    ABSENT = "ausente"
    NOT_IDENTIFIED = "nao_identificado"


@dataclass(frozen=True, slots=True)
class RuleDefinition:
    rule_id: str
    rule_set_version: str
    normative_reference: str
    section_number: int | None
    description: str
    validation_type: ValidationType
    objective_criterion: str
    possible_statuses: tuple[RuleStatus, ...]
    expected_justification: str
    required_evidence: str
    requires_human_review: bool
    position: int


@dataclass(frozen=True, slots=True)
class RuleSet:
    version: str
    definitions: tuple[RuleDefinition, ...]


@dataclass(frozen=True, slots=True)
class RuleResult:
    rule_id: str
    status: RuleStatus
    section_number: int | None
    pages: tuple[int, ...]
    justification: str
    evidence: tuple["RuleEvidence", ...] = ()
    fields: tuple["RuleFieldResult", ...] = ()


@dataclass(frozen=True, slots=True)
class RuleEvidence:
    page: int
    text: str
    source_text: str | None = None
    found: str | None = None
    expected: str | None = None
    correction: str | None = None
    bounding_box: tuple[float, float, float, float] | None = None


@dataclass(frozen=True, slots=True)
class RuleFieldResult:
    field_id: str
    label: str
    status: RuleFieldStatus
    page: int | None
    evidence: str | None
    bounding_box: tuple[float, float, float, float] | None = None


@dataclass(frozen=True, slots=True)
class RuleEvaluation:
    rule_set_version: str
    definitions: tuple[RuleDefinition, ...]
    results: tuple[RuleResult, ...]
