from app.modules.rules.domain import RuleFieldResult, RuleFieldStatus, RuleResult, RuleStatus

RULE_CORRECTIONS = {
    "FDS-EST-001": (
        "Inclua todas as seções obrigatórias indicadas como ausentes, mantendo a numeração "
        "de 1 a 16."
    ),
    "FDS-EST-002": (
        "Remova ou consolide seções duplicadas e inclua as ausentes. Cada seção principal "
        "deve aparecer uma única vez."
    ),
    "FDS-EST-003": "Reorganize as seções em ordem crescente, da seção 1 até a seção 16.",
    "FDS-EST-004": (
        "Revise somente o número antes de cada título. Use o número inteiro esperado pela "
        'regra, como "1" em vez de "1.0".'
    ),
    "FDS-EST-005": (
        "Compare o título indicado com o título padronizado da seção e ajuste as palavras "
        "que alteram o conteúdo."
    ),
    "FDS-EST-006": (
        "Preencha as seções indicadas com conteúdo identificável; não deixe apenas o título."
    ),
    "FDS-EST-007": (
        "Confirme se o título e o conteúdo de cada seção estão legíveis e delimitados, "
        "permitindo identificar onde a seção começa e termina."
    ),
    "FDS-CRZ-001": (
        "Corrija cada referência para apontar para uma seção existente da FDS, usando números "
        "de 1 a 16."
    ),
    "FDS-CRZ-002": (
        "Revise os códigos H indicados e substitua códigos inválidos por códigos existentes no "
        "Anexo D, quando aplicável."
    ),
    "FDS-CRZ-003": (
        "Revise os códigos P indicados e substitua códigos inválidos por códigos existentes no "
        "Anexo E, quando aplicável."
    ),
    "FDS-CRZ-004": (
        "Retire códigos como GHS01 a GHS09 do texto. Apresente o pictograma gráfico ou o nome do "
        "símbolo conforme a regra."
    ),
    "FDS-CRZ-005": (
        "Compare a frase de perigo indicada com a redação normativa do código H e ajuste a "
        "parte fixa que estiver diferente."
    ),
    "FDS-CRZ-006": (
        "Mantenha o código P e escreva também a frase de precaução correspondente, conferindo "
        "a redação fixa do Anexo E."
    ),
    "FDS-CRZ-007": (
        "Confirme se cada código H possui classe e categoria de perigo correspondente declarada "
        "na Seção 2.1."
    ),
    "FDS-CRZ-008": (
        "Remova a contradição: se o produto é declarado não classificado, não apresente "
        "elementos de perigo incompatíveis; se houver perigos, corrija a classificação."
    ),
    "FDS-CRZ-009": (
        "Inclua na Seção 4 medidas de primeiros socorros para cada via de exposição indicada, "
        "como inalação, pele, olhos ou ingestão."
    ),
    "FDS-CRZ-010": (
        "Revise profissionalmente a composição e deixe identificáveis a substância, o número "
        "CAS e a concentração relacionados aos perigos declarados."
    ),
    "FDS-CRZ-011": (
        "Corrija a coerência da Seção 14: transporte não perigoso não deve coexistir com "
        "dados de produto perigoso; quando houver número ONU, complete os campos centrais."
    ),
}

_FIELD_ACTIONS = {
    RuleFieldStatus.EMPTY: "Preencha o campo",
    RuleFieldStatus.NOT_AVAILABLE: (
        "Informe o dado ou declare justificadamente que não está disponível no momento"
    ),
    RuleFieldStatus.ABSENT: "Inclua o campo",
    RuleFieldStatus.NOT_IDENTIFIED: "Identifique claramente o campo",
}


def field_correction(field: RuleFieldResult) -> str | None:
    action = _FIELD_ACTIONS.get(field.status)
    return f'{action} "{field.label}".' if action else None


def finding_correction(result: RuleResult) -> str | None:
    if result.status is RuleStatus.COMPLIANT:
        return None

    field_actions = tuple(
        correction for field in result.fields if (correction := field_correction(field))
    )
    if field_actions:
        if len(field_actions) == 1:
            return field_actions[0]
        return (
            f"Corrija os {len(field_actions)} campos detalhados abaixo. Cada campo informa "
            "exatamente o que deve ser incluído, preenchido ou identificado."
        )
    if result.rule_id in RULE_CORRECTIONS:
        return RULE_CORRECTIONS[result.rule_id]
    if result.rule_id.startswith("FDS-CON-"):
        return (
            "Abra a seção indicada e confira cada campo. Complete os campos ausentes, vazios "
            "ou não identificados com a informação aplicável."
        )
    if result.rule_id.startswith("FDS-DET-"):
        return (
            "Confira os subtópicos avaliados e detalhe os itens ausentes ou não identificados na "
            "seção correspondente."
        )
    if result.status is RuleStatus.NOT_EVALUABLE:
        return (
            "Confira a legibilidade da página e se o texto pode ser selecionado. Se necessário, "
            "gere um novo PDF com melhor qualidade e analise-o novamente."
        )
    if result.status is RuleStatus.HUMAN_REVIEW:
        return (
            "Compare o trecho indicado com o requisito e a referência normativa. A conclusão "
            "depende da validação do profissional responsável."
        )
    if result.status is RuleStatus.ATTENTION:
        return (
            "Confira o trecho indicado, compare-o com o requisito e ajuste a informação quando "
            "a divergência for confirmada."
        )
    return "Ajuste o conteúdo indicado para atender ao requisito e execute uma nova análise."
