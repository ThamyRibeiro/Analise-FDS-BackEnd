from dataclasses import dataclass

from app.modules.rules.content import DETAIL_CONTENT_SPECS, SECTION_CONTENT_SPECS
from app.modules.rules.domain import (
    RuleDefinition,
    RuleSet,
    RuleStatus,
    ValidationType,
)

RULE_SET_VERSION = "abnt-nbr-14725-2023-mvp.7"
NORMATIVE_REFERENCE = "ABNT NBR 14725:2023, item 7.3, Tabela 53 e Anexos A a E"


@dataclass(frozen=True, slots=True)
class InitialRuleDefinition:
    rule_id: str
    description: str
    validation_type: ValidationType
    objective_criterion: str
    possible_statuses: tuple[RuleStatus, ...]
    expected_justification: str
    required_evidence: str
    requires_human_review: bool = False
    section_number: int | None = None
    normative_reference: str = NORMATIVE_REFERENCE


_STRUCTURAL_RULE_DEFINITIONS = (
    InitialRuleDefinition(
        rule_id="FDS-EST-001",
        description="A FDS deve apresentar as 16 seções obrigatórias.",
        validation_type=ValidationType.DETERMINISTIC,
        objective_criterion="Os números canônicos de 1 a 16 devem ser detectados.",
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.NON_COMPLIANT,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar as seções detectadas ou ausentes.",
        required_evidence="Títulos detectados e respectivas páginas.",
    ),
    InitialRuleDefinition(
        rule_id="FDS-EST-002",
        description="Cada seção principal deve aparecer uma única vez.",
        validation_type=ValidationType.DETERMINISTIC,
        objective_criterion="Não pode haver seção ausente ou duplicada.",
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.NON_COMPLIANT,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar números ausentes ou duplicados.",
        required_evidence="Número, título e página de cada ocorrência.",
    ),
    InitialRuleDefinition(
        rule_id="FDS-EST-003",
        description="As seções devem aparecer na sequência de 1 a 16.",
        validation_type=ValidationType.DETERMINISTIC,
        objective_criterion="A sequência canônica deve ser completa e crescente.",
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.NON_COMPLIANT,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar a sequência estrutural observada.",
        required_evidence="Números canônicos e páginas na ordem do documento.",
    ),
    InitialRuleDefinition(
        rule_id="FDS-EST-004",
        description="A numeração deve corresponder à numeração padronizada.",
        validation_type=ValidationType.DETERMINISTIC_WITH_REVIEW,
        objective_criterion="O número impresso deve ser o inteiro canônico da seção.",
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.ATTENTION,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar variações ou incompatibilidades de numeração.",
        required_evidence="Número impresso, número canônico e página.",
        requires_human_review=True,
    ),
    InitialRuleDefinition(
        rule_id="FDS-EST-005",
        description="Os títulos devem corresponder aos títulos padronizados.",
        validation_type=ValidationType.DETERMINISTIC,
        objective_criterion="O título deve diferir apenas na tipografia autorizada.",
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.NON_COMPLIANT,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar títulos com variação de conteúdo.",
        required_evidence="Título original, título esperado e página.",
        requires_human_review=False,
    ),
    InitialRuleDefinition(
        rule_id="FDS-EST-006",
        description="Cada seção deve possuir conteúdo identificável.",
        validation_type=ValidationType.DETERMINISTIC,
        objective_criterion="Toda seção detectada deve possuir conteúdo delimitado.",
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.ATTENTION,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar seções vazias ou não delimitáveis.",
        required_evidence="Limites por página e presença de conteúdo.",
    ),
    InitialRuleDefinition(
        rule_id="FDS-EST-007",
        description="O início e o fim de cada seção devem ser rastreáveis por página.",
        validation_type=ValidationType.TECHNICAL,
        objective_criterion="Toda seção deve possuir páginas inicial e final válidas.",
        possible_statuses=(RuleStatus.COMPLIANT, RuleStatus.NOT_EVALUABLE),
        expected_justification="Informar a disponibilidade dos limites por página.",
        required_evidence="Página inicial e final de cada seção.",
    ),
)

_CONTENT_RULE_DEFINITIONS = tuple(
    InitialRuleDefinition(
        rule_id=spec.rule_id,
        description=(
            f"A seção {spec.section_number} deve declarar os tópicos mínimos identificáveis."
        ),
        validation_type=ValidationType.DETERMINISTIC_WITH_REVIEW,
        objective_criterion=(
            "Identificar declarações correspondentes aos campos mínimos da Tabela 53 e do Anexo A, "
            "aceitando equivalências lexicais controladas."
        ),
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.ATTENTION,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification=(
            "Informar campos presentes, vazios, não aplicáveis, não disponíveis, ausentes ou "
            "não identificados."
        ),
        required_evidence="Trecho identificado e página de cada declaração.",
        requires_human_review=True,
        section_number=spec.section_number,
    )
    for spec in SECTION_CONTENT_SPECS
)

_DETAIL_RULE_DEFINITIONS = tuple(
    InitialRuleDefinition(
        rule_id=spec.rule_id,
        description=(
            f"A seção {spec.section_number} deve detalhar os subtópicos normativos aplicáveis."
        ),
        validation_type=ValidationType.DETERMINISTIC_WITH_REVIEW,
        objective_criterion=(
            "Identificar separadamente cada declaração detalhada exigida ou orientada pela "
            "Tabela 53 e pelos Anexos A e B."
        ),
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.ATTENTION,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification=(
            "Informar subtópicos presentes, vazios, não aplicáveis, não disponíveis, ausentes "
            "ou não identificados."
        ),
        required_evidence="Trecho identificado e página de cada declaração detalhada.",
        requires_human_review=True,
        section_number=spec.section_number,
    )
    for spec in DETAIL_CONTENT_SPECS
)

_CROSS_RULE_DEFINITIONS = (
    InitialRuleDefinition(
        rule_id="FDS-CRZ-001",
        description="Referências explícitas a outras seções devem apontar para seções existentes.",
        validation_type=ValidationType.DETERMINISTIC,
        objective_criterion=(
            "Referências introduzidas por 'ver', 'vide' ou 'consultar' devem usar números de 1 a "
            "16 e apontar para uma seção identificada no documento."
        ),
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.ATTENTION,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar referências válidas, inválidas ou não verificáveis.",
        required_evidence="Trecho da referência e respectiva página.",
    ),
    InitialRuleDefinition(
        rule_id="FDS-CRZ-002",
        description="Códigos de frases de perigo utilizados devem existir no Anexo D.",
        validation_type=ValidationType.DETERMINISTIC,
        objective_criterion=(
            "Quando a Seção 2 utilizar códigos H opcionais, cada código deve constar no catálogo "
            "normativo de frases de perigo."
        ),
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.NON_COMPLIANT,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar os códigos H válidos ou inválidos identificados.",
        required_evidence="Código H, trecho da Seção 2 e respectiva página.",
        section_number=2,
        normative_reference="ABNT NBR 14725:2023, Anexo A, 2.2, e Anexo D",
    ),
    InitialRuleDefinition(
        rule_id="FDS-CRZ-003",
        description="Códigos de frases de precaução utilizados devem existir no Anexo E.",
        validation_type=ValidationType.DETERMINISTIC,
        objective_criterion=(
            "Quando a Seção 2 utilizar códigos P opcionais, cada código deve constar no catálogo "
            "normativo de frases de precaução."
        ),
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.NON_COMPLIANT,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar os códigos P válidos ou inválidos identificados.",
        required_evidence="Código P, trecho da Seção 2 e respectiva página.",
        section_number=2,
        normative_reference="ABNT NBR 14725:2023, Anexo A, 2.2, e Anexo E",
    ),
    InitialRuleDefinition(
        rule_id="FDS-CRZ-004",
        description="O código do pictograma não pode aparecer na FDS.",
        validation_type=ValidationType.DETERMINISTIC,
        objective_criterion=(
            "A Seção 2 não pode apresentar códigos de pictograma GHS01 a GHS09; deve usar a "
            "representação gráfica ou o nome do símbolo."
        ),
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.NON_COMPLIANT,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar os códigos de pictograma proibidos identificados.",
        required_evidence="Código de pictograma, trecho da Seção 2 e respectiva página.",
        section_number=2,
        normative_reference="ABNT NBR 14725:2023, Anexo A, 2.2",
    ),
    InitialRuleDefinition(
        rule_id="FDS-CRZ-005",
        description="Códigos H devem estar associados à redação normativa da frase de perigo.",
        validation_type=ValidationType.DETERMINISTIC_WITH_REVIEW,
        objective_criterion=(
            "Comparar a parte fixa da frase H usada na Seção 2 com a redação do Anexo D, "
            "preservando campos condicionais para revisão."
        ),
        possible_statuses=(RuleStatus.COMPLIANT, RuleStatus.ATTENTION, RuleStatus.NOT_EVALUABLE),
        expected_justification="Informar códigos cujas frases divergem ou não são identificáveis.",
        required_evidence="Código H, frase identificada e página.",
        requires_human_review=True,
        section_number=2,
        normative_reference="ABNT NBR 14725:2023, Anexo A, 2.2, e Anexo D",
    ),
    InitialRuleDefinition(
        rule_id="FDS-CRZ-006",
        description="O código P não pode substituir o texto da frase de precaução.",
        validation_type=ValidationType.DETERMINISTIC_WITH_REVIEW,
        objective_criterion=(
            "Comparar a parte fixa da frase P usada na Seção 2 com a redação do Anexo E, "
            "preservando campos condicionais e combinações para revisão."
        ),
        possible_statuses=(RuleStatus.COMPLIANT, RuleStatus.ATTENTION, RuleStatus.NOT_EVALUABLE),
        expected_justification="Informar códigos P cuja redação requer conferência.",
        required_evidence="Código P, texto associado e página.",
        requires_human_review=True,
        section_number=2,
        normative_reference="ABNT NBR 14725:2023, Anexo A, 2.2, e Anexo E",
    ),
    InitialRuleDefinition(
        rule_id="FDS-CRZ-007",
        description="As classes declaradas devem sustentar os códigos H utilizados.",
        validation_type=ValidationType.DETERMINISTIC_WITH_REVIEW,
        objective_criterion=(
            "Correlacionar cada código H com a classe de perigo correspondente declarada em 2.1."
        ),
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.HUMAN_REVIEW,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar códigos H sem classe correspondente confirmada.",
        required_evidence="Classificação declarada, códigos H e páginas.",
        requires_human_review=True,
        section_number=2,
        normative_reference="ABNT NBR 14725:2023, Anexos A, 2.1 e 2.2, e C",
    ),
    InitialRuleDefinition(
        rule_id="FDS-CRZ-008",
        description=("Produto declarado não classificado não pode apresentar elementos de perigo."),
        validation_type=ValidationType.DETERMINISTIC,
        objective_criterion=(
            "A declaração de não classificação deve ser coerente com a não aplicabilidade dos "
            "elementos de rotulagem."
        ),
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.NON_COMPLIANT,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar a declaração e os elementos contraditórios.",
        required_evidence="Declaração, elemento de perigo e página.",
        section_number=2,
        normative_reference="ABNT NBR 14725:2023, Anexo A, 2.1 e 2.2",
    ),
    InitialRuleDefinition(
        rule_id="FDS-CRZ-009",
        description=(
            "Perigos por via de exposição devem possuir primeiros socorros correspondentes."
        ),
        validation_type=ValidationType.DETERMINISTIC_WITH_REVIEW,
        objective_criterion=(
            "Usar os códigos H de inalação, pele, olhos e ingestão para conferir as medidas da "
            "Seção 4."
        ),
        possible_statuses=(RuleStatus.COMPLIANT, RuleStatus.ATTENTION, RuleStatus.NOT_EVALUABLE),
        expected_justification="Informar vias de exposição sem medida identificável.",
        required_evidence="Código H, medida de primeiros socorros e página.",
        requires_human_review=True,
        section_number=4,
        normative_reference="ABNT NBR 14725:2023, Anexo A, 2.2 e 4.1",
    ),
    InitialRuleDefinition(
        rule_id="FDS-CRZ-010",
        description="Perigos declarados devem ser rastreáveis às informações de composição.",
        validation_type=ValidationType.DETERMINISTIC_WITH_REVIEW,
        objective_criterion=(
            "Quando houver código H, conferir se identidade, CAS e concentração estão "
            "identificáveis para a revisão da composição."
        ),
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.HUMAN_REVIEW,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar dados de composição que exigem revisão profissional.",
        required_evidence="Campos da composição e respectivas páginas.",
        requires_human_review=True,
        section_number=3,
        normative_reference="ABNT NBR 14725:2023, Tabela 53 e Anexo A, 2 e 3",
    ),
    InitialRuleDefinition(
        rule_id="FDS-CRZ-011",
        description="A aplicabilidade e os dados centrais de transporte devem ser coerentes.",
        validation_type=ValidationType.DETERMINISTIC_WITH_REVIEW,
        objective_criterion=(
            "Impedir dados preenchidos junto de declaração de transporte não perigoso e conferir "
            "os campos centrais quando houver número ONU."
        ),
        possible_statuses=(
            RuleStatus.COMPLIANT,
            RuleStatus.NON_COMPLIANT,
            RuleStatus.ATTENTION,
            RuleStatus.NOT_EVALUABLE,
        ),
        expected_justification="Informar contradições ou campos de transporte não identificados.",
        required_evidence="Declaração e campos de transporte com página.",
        requires_human_review=True,
        section_number=14,
        normative_reference="ABNT NBR 14725:2023, Tabela 53 e Anexo A, 14",
    ),
)

INITIAL_RULE_DEFINITIONS = (
    _STRUCTURAL_RULE_DEFINITIONS
    + _CONTENT_RULE_DEFINITIONS
    + _DETAIL_RULE_DEFINITIONS
    + _CROSS_RULE_DEFINITIONS
)


def initial_rule_set() -> RuleSet:
    return RuleSet(
        version=RULE_SET_VERSION,
        definitions=tuple(
            RuleDefinition(
                rule_id=definition.rule_id,
                rule_set_version=RULE_SET_VERSION,
                normative_reference=definition.normative_reference,
                section_number=definition.section_number,
                description=definition.description,
                validation_type=definition.validation_type,
                objective_criterion=definition.objective_criterion,
                possible_statuses=definition.possible_statuses,
                expected_justification=definition.expected_justification,
                required_evidence=definition.required_evidence,
                requires_human_review=definition.requires_human_review,
                position=position,
            )
            for position, definition in enumerate(INITIAL_RULE_DEFINITIONS, start=1)
        ),
    )
