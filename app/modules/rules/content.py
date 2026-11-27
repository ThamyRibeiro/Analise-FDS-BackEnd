from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ContentFieldSpec:
    field_id: str
    label: str
    aliases: tuple[str, ...]
    match_at_line_start: bool = False
    allows_block_value: bool = False


@dataclass(frozen=True, slots=True)
class SectionContentSpec:
    rule_id: str
    section_number: int
    fields: tuple[ContentFieldSpec, ...]
    not_applicable_when: tuple[str, ...] = ()


def _field(field_id: str, label: str, *aliases: str) -> ContentFieldSpec:
    return ContentFieldSpec(field_id, label, (label, *aliases))


def _detail_field(
    field_id: str,
    label: str,
    *aliases: str,
    allows_block_value: bool = False,
) -> ContentFieldSpec:
    return ContentFieldSpec(
        field_id,
        label,
        (label, *aliases),
        match_at_line_start=True,
        allows_block_value=allows_block_value,
    )


SECTION_CONTENT_SPECS = (
    SectionContentSpec(
        "FDS-CON-001",
        1,
        (
            _field("1.1", "Identificação do produto", "nome do produto"),
            _field("1.2", "Outras maneiras de identificação", "sinônimo", "sinonimo"),
            _field(
                "1.3",
                "Usos recomendados e restrições de uso",
                "uso recomendado",
                "usos recomendados do produto químico e restrições de uso",
            ),
            _field("1.4", "Detalhes do fornecedor", "identificação da empresa", "fornecedor"),
            _field("1.5", "Telefone de emergência", "número do telefone de emergência"),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-002",
        2,
        (
            _field("2.1", "Classificação da substância ou mistura", "classificação de perigo"),
            _field("2.2", "Elementos de rotulagem do GHS", "elementos do rótulo"),
            _field("2.3", "Outros perigos", "perigos não classificados"),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-003",
        3,
        (
            _field(
                "3.1",
                "Substância ou mistura",
                "natureza química",
                "substâncias",
                "misturas",
            ),
            _field("3.2", "Identidade química", "ingredientes que contribuam para o perigo"),
            _field("3.3", "Número de registro CAS", "número CAS", "CAS"),
            _field("3.4", "Concentração ou faixa de concentração", "concentração"),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-004",
        4,
        (
            _field(
                "4.1",
                "Medidas necessárias de primeiros-socorros",
                "primeiros socorros",
                "descrição de medidas necessárias de primeiros-socorros",
            ),
            _field("4.2", "Sintomas e efeitos mais importantes", "sintomas e efeitos"),
            _field(
                "4.3",
                "Atenção médica e tratamentos especiais",
                "notas para o médico",
                "indicação de atenção médica imediata e tratamentos especiais requeridos",
            ),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-005",
        5,
        (
            _field("5.1", "Meios de extinção", "meios adequados de extinção"),
            _field("5.2", "Perigos específicos provenientes do produto", "perigos específicos"),
            _field(
                "5.3",
                "Proteção da equipe de combate a incêndio",
                "proteção dos bombeiros",
                "medidas de proteção especiais para a equipe de combate a incêndio",
                "equipamentos de proteção individual e precaução para equipe de bombeiros",
            ),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-006",
        6,
        (
            _field(
                "6.1",
                "Precauções pessoais e procedimentos de emergência",
                "precauções pessoais equipamento de proteção e procedimentos de emergência",
            ),
            _field("6.2", "Precauções ao meio ambiente", "precauções ambientais"),
            _field(
                "6.3",
                "Métodos e materiais para contenção e limpeza",
                "métodos e materiais para a contenção e limpeza",
                "métodos de limpeza",
            ),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-007",
        7,
        (
            _field("7.1", "Precauções para manuseio seguro", "manuseio seguro"),
            _field("7.2", "Condições de armazenamento seguro", "armazenamento seguro"),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-008",
        8,
        (
            _field("8.1", "Parâmetros de controle", "limites de exposição"),
            _field("8.2", "Medidas de controle de engenharia", "controle de engenharia"),
            _field("8.3", "Medidas de proteção pessoal", "equipamento de proteção individual"),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-009",
        9,
        (
            _field("9.1", "Estado físico", "aspecto"),
            _field("9.2", "Cor"),
            _field("9.3", "Odor"),
            _field("9.4", "Ponto de fusão ou congelamento", "ponto de fusão"),
            _field("9.5", "Ponto ou intervalo de ebulição", "ponto de ebulição"),
            _field("9.6", "Inflamabilidade"),
            _field(
                "9.7",
                "Limites de explosividade ou inflamabilidade",
                "limite inferior",
                "limites inferior e superior de explosividade inflamabilidade",
            ),
            _field("9.8", "Ponto de fulgor"),
            _field("9.9", "Temperatura de autoignição", "auto-ignição"),
            _field("9.10", "Temperatura de decomposição"),
            _field("9.11", "pH"),
            _field("9.12", "Viscosidade cinemática", "viscosidade"),
            _field("9.13", "Solubilidade"),
            _field(
                "9.14",
                "Coeficiente de partição n-octanol/água",
                "coeficiente de partição",
                "coeficiente de partição octanol água valor do log kow",
            ),
            _field("9.15", "Pressão de vapor"),
            _field(
                "9.16",
                "Densidade ou densidade relativa",
                "densidade relativa",
                "densidade absoluta",
            ),
            _field(
                "9.17",
                "Densidade relativa do vapor",
                "densidade de vapor",
                "densidade relativa de vapor",
                "densidade do vapor",
            ),
            _field(
                "9.18",
                "Características das partículas",
                "características da partícula",
                "características de las partículas",
                "tamanho de partícula",
            ),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-010",
        10,
        (
            _field("10.1", "Reatividade"),
            _field("10.2", "Estabilidade química"),
            _field("10.3", "Possibilidade de reações perigosas", "reações perigosas"),
            _field("10.4", "Condições a serem evitadas", "condições a evitar"),
            _field("10.5", "Materiais incompatíveis"),
            _field("10.6", "Produtos perigosos da decomposição", "produtos de decomposição"),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-011",
        11,
        (
            _field("11.1", "Toxicidade aguda"),
            _field("11.2", "Corrosão ou irritação da pele", "corrosão/irritação da pele"),
            _field(
                "11.3",
                "Lesões oculares graves ou irritação ocular",
                "lesões oculares graves irritação ocular",
            ),
            _field("11.4", "Sensibilização respiratória ou da pele"),
            _field("11.5", "Mutagenicidade em células germinativas"),
            _field("11.6", "Carcinogenicidade"),
            _field("11.7", "Toxicidade à reprodução", "toxicidade reprodutiva"),
            _field("11.8", "Toxicidade para órgãos-alvo - exposição única", "exposição única"),
            _field(
                "11.9", "Toxicidade para órgãos-alvo - exposição repetida", "exposição repetida"
            ),
            _field("11.10", "Perigo por aspiração"),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-012",
        12,
        (
            _field("12.1", "Ecotoxicidade"),
            _field("12.2", "Persistência e degradabilidade"),
            _field("12.3", "Potencial bioacumulativo"),
            _field("12.4", "Mobilidade no solo"),
            _field("12.5", "Outros efeitos adversos"),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-013",
        13,
        (_field("13.1", "Métodos recomendados para destinação final", "métodos de tratamento"),),
    ),
    SectionContentSpec(
        "FDS-CON-014",
        14,
        (
            _field("14.1", "Número ONU"),
            _field("14.2", "Nome apropriado para embarque"),
            _field(
                "14.3",
                "Classe ou subclasse de risco",
                "classe de risco",
                "classes de perigo para efeitos de transporte",
                "classe subclasse de risco principal e subsidiário",
            ),
            _field("14.4", "Número de risco"),
            _field("14.5", "Grupo de embalagem"),
            _field(
                "14.6",
                "Perigo ao meio ambiente",
                "perigos para o meio ambiente",
                "poluente marinho",
            ),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-015",
        15,
        (
            _field(
                "15.1",
                "Regulamentações de segurança, saúde e meio ambiente",
                "regulamentações específicas",
                "regulamentações federais",
                "regulamentações internacionais",
            ),
        ),
    ),
    SectionContentSpec(
        "FDS-CON-016",
        16,
        (_field("16.1", "Informações sobre preparação ou revisão", "data de revisão"),),
    ),
)


DETAIL_CONTENT_SPECS = (
    SectionContentSpec(
        "FDS-DET-001",
        2,
        (
            _detail_field("2.2.a", "Pictogramas de perigo", "pictogramas", "símbolos de perigo"),
            _detail_field("2.2.b", "Palavra de advertência"),
            _detail_field("2.2.c", "Frases de perigo", "frases h", "frase de perigo"),
            _detail_field("2.2.d", "Frases de precaução", "frases p", "frase de precaução"),
        ),
        not_applicable_when=(
            "não classificado como perigoso de acordo com a ABNT NBR 14725",
            "não classificado como perigoso conforme GHS da ONU",
        ),
    ),
    SectionContentSpec(
        "FDS-DET-002",
        4,
        (
            _detail_field("4.1.a", "Inalação"),
            _detail_field("4.1.b", "Contato com a pele", "contato dérmico"),
            _detail_field("4.1.c", "Contato com os olhos", "contato ocular"),
            _detail_field("4.1.d", "Ingestão"),
        ),
    ),
    SectionContentSpec(
        "FDS-DET-003",
        8,
        (
            _detail_field(
                "8.3.a",
                "Proteção dos olhos ou face",
                "proteção dos olhos face",
                "proteção dos olhos",
                "proteção ocular",
            ),
            _detail_field("8.3.b", "Proteção da pele", "proteção das mãos"),
            _detail_field("8.3.c", "Proteção respiratória"),
            _detail_field("8.3.d", "Perigos térmicos", "proteção térmica"),
        ),
    ),
    SectionContentSpec(
        "FDS-DET-004",
        14,
        (
            _detail_field(
                "14.a",
                "Regulamentações nacionais e internacionais de transporte",
                "regulamentações nacionais e internacionais",
                "transportar segundo as normas",
                allows_block_value=True,
            ),
            _detail_field("14.b", "Transporte terrestre", "terrestre"),
            _detail_field("14.c", "Transporte hidroviário", "hidroviário", "marítimo"),
            _detail_field("14.d", "Transporte aéreo", "aéreo"),
        ),
    ),
    SectionContentSpec(
        "FDS-DET-005",
        14,
        (
            _detail_field("14.1.a", "Número ONU", "número un"),
            _detail_field("14.2.a", "Nome apropriado para embarque"),
            _detail_field(
                "14.3.a",
                "Classe ou subclasse de risco",
                "classe de risco",
                "classes de perigo para efeitos de transporte",
            ),
            _detail_field("14.4.a", "Número de risco"),
            _detail_field("14.5.a", "Grupo de embalagem"),
            _detail_field(
                "14.6.a",
                "Perigo ao meio ambiente",
                "perigos para o meio ambiente",
                "poluente marinho",
            ),
            _detail_field("14.7", "Precauções especiais para o usuário", "precauções especiais"),
            _detail_field(
                "14.8",
                "Transporte a granel conforme instrumentos da IMO",
                "transporte a granel",
                "ems transporte a granel",
            ),
        ),
        not_applicable_when=(
            "não classificado como perigoso para o transporte",
            "não é classificado como perigoso para transporte",
            "produto não perigoso segundo os critérios da regulamentação de transporte",
        ),
    ),
)
