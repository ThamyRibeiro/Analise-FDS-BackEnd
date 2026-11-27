VALID_HAZARD_STATEMENT_CODES = frozenset(
    {
        "H200",
        "H201",
        "H202",
        "H203",
        "H204",
        "H205",
        "H206",
        "H207",
        "H208",
        "H220",
        "H221",
        "H222",
        "H223",
        "H224",
        "H225",
        "H226",
        "H227",
        "H228",
        "H229",
        "H230",
        "H231",
        "H232",
        "H240",
        "H241",
        "H242",
        "H250",
        "H251",
        "H252",
        "H260",
        "H261",
        "H270",
        "H271",
        "H272",
        "H280",
        "H281",
        "H290",
        "H300",
        "H301",
        "H302",
        "H303",
        "H304",
        "H305",
        "H310",
        "H311",
        "H312",
        "H313",
        "H314",
        "H315",
        "H316",
        "H317",
        "H318",
        "H319",
        "H320",
        "H330",
        "H331",
        "H332",
        "H333",
        "H334",
        "H335",
        "H336",
        "H340",
        "H341",
        "H350",
        "H351",
        "H360",
        "H360D",
        "H360F",
        "H360FD",
        "H360Fd",
        "H360Df",
        "H361",
        "H361d",
        "H361f",
        "H361fd",
        "H362",
        "H370",
        "H371",
        "H372",
        "H373",
        "H400",
        "H401",
        "H402",
        "H410",
        "H411",
        "H412",
        "H413",
        "H420",
    }
)


VALID_PRECAUTIONARY_STATEMENT_CODES = frozenset(
    {
        "P101",
        "P102",
        "P103",
        "P201",
        "P202",
        "P210",
        "P211",
        "P212",
        "P220",
        "P222",
        "P223",
        "P230",
        "P231",
        "P232",
        "P233",
        "P234",
        "P235",
        "P240",
        "P241",
        "P242",
        "P243",
        "P244",
        "P250",
        "P251",
        "P260",
        "P261",
        "P262",
        "P263",
        "P264",
        "P270",
        "P271",
        "P272",
        "P273",
        "P280",
        "P282",
        "P283",
        "P284",
        "P301",
        "P302",
        "P303",
        "P304",
        "P305",
        "P306",
        "P308",
        "P310",
        "P311",
        "P312",
        "P313",
        "P314",
        "P315",
        "P320",
        "P321",
        "P330",
        "P331",
        "P332",
        "P333",
        "P334",
        "P335",
        "P336",
        "P337",
        "P338",
        "P340",
        "P342",
        "P351",
        "P352",
        "P353",
        "P360",
        "P361",
        "P362",
        "P363",
        "P364",
        "P370",
        "P371",
        "P372",
        "P373",
        "P375",
        "P376",
        "P377",
        "P378",
        "P380",
        "P381",
        "P390",
        "P391",
        "P401",
        "P402",
        "P403",
        "P404",
        "P405",
        "P406",
        "P407",
        "P410",
        "P411",
        "P412",
        "P413",
        "P420",
        "P501",
        "P502",
        "P503",
    }
)

HAZARD_STATEMENT_PHRASES: dict[str, str] = {
    "H200": "Explosivo; instável",
    "H201": "Explosivo; perigo de explosão em massa",
    "H202": "Explosivo; perigo grave de projeção",
    "H203": "Explosivo; perigo de incêndio, deslocamento de ar ou projeções",
    "H204": "Perigo de incêndio ou projeções",
    "H205": "Perigo de explosão em massa em caso de incêndio",
    "H206": (
        "Perigo de incêndio, onda expansiva ou projeção; maior risco de explosão "
        "se for reduzido o agente dessensibilizante"
    ),
    "H207": (
        "Perigo de incêndio ou projeção; maior risco de explosão se for reduzido "
        "o agente dessensibilizante"
    ),
    "H208": (
        "Perigo de incêndio; maior risco de explosão se for reduzido o agente dessensibilizante"
    ),
    "H220": "Gás extremamente inflamável",
    "H221": "Gás inflamável",
    "H222": "Aerossol extremamente inflamável",
    "H223": "Aerossol inflamável",
    "H224": "Líquido e vapores extremamente inflamáveis",
    "H225": "Líquido e vapores altamente inflamáveis",
    "H226": "Líquido e vapores inflamáveis",
    "H227": "Líquido combustível",
    "H228": "Sólido inflamável",
    "H229": "Recipiente pressurizado: pode romper se aquecido",
    "H230": "Pode reagir explosivamente mesmo na ausência de ar",
    "H231": (
        "Pode reagir explosivamente mesmo na ausência de ar em pressão e/ou temperatura elevada(s)"
    ),
    "H232": "Pode inflamar espontaneamente em contato com o ar",
    "H240": "Pode explodir sob ação do calor",
    "H241": "Pode explodir ou incendiar sob ação do calor",
    "H242": "Pode incendiar sob ação do calor",
    "H250": "Inflama-se espontaneamente em contato com o ar",
    "H251": "Sujeito a autoaquecimento, pode se inflamar",
    "H252": "Sujeito a autoaquecimento em grandes quantidades, pode se inflamar",
    "H260": (
        "Em contato com a água desprende gases inflamáveis que podem inflamar-se espontaneamente"
    ),
    "H261": "Em contato com a água desprende gases inflamáveis",
    "H270": "Pode provocar ou agravar um incêndio, comburente",
    "H271": "Pode provocar incêndio ou explosão, muito comburente",
    "H272": "Pode agravar um incêndio, comburente",
    "H280": "Contém gás sob pressão: pode explodir sob ação do calor",
    "H281": "Contém gás refrigerado: pode causar queimaduras ou lesões criogênicas",
    "H290": "Pode ser corrosivo para os metais",
    "H300": "Fatal se ingerido",
    "H301": "Tóxico se ingerido",
    "H302": "Nocivo se ingerido",
    "H303": "Pode ser nocivo se ingerido",
    "H304": "Pode ser fatal se ingerido e penetrar nas vias respiratórias",
    "H305": "Pode ser nocivo se ingerido e penetrar nas vias respiratórias",
    "H310": "Fatal em contato com a pele",
    "H311": "Tóxico em contato com a pele",
    "H312": "Nocivo em contato com a pele",
    "H313": "Pode ser nocivo em contato com a pele",
    "H314": "Provoca queimaduras graves à pele e lesões oculares graves",
    "H315": "Provoca irritação à pele",
    "H316": "Provoca irritação moderada à pele",
    "H317": "Pode provocar reações alérgicas na pele",
    "H318": "Provoca lesões oculares graves",
    "H319": "Provoca irritação ocular grave",
    "H320": "Provoca irritação ocular",
    "H330": "Fatal se inalado",
    "H331": "Tóxico se inalado",
    "H332": "Nocivo se inalado",
    "H333": "Pode ser nocivo se inalado",
    "H334": (
        "Quando inalado pode provocar sintomas alérgicos, de asma ou dificuldades respiratórias"
    ),
    "H335": "Pode provocar irritação das vias respiratórias",
    "H336": "Pode provocar sonolência ou vertigem",
    "H340": (
        "Pode provocar defeitos genéticos (indicar a via de exposição, se for "
        "conclusivamente comprovado que nenhuma outra via de exposição provoca o "
        "dano)"
    ),
    "H341": (
        "Suspeito de provocar defeitos genéticos (descrever a via de exposição, "
        "se for conclusivamente comprovado que nenhuma outra via de exposição "
        "provoca o dano)"
    ),
    "H350": (
        "Pode provocar câncer (indicar a via de exposição, se for conclusivamente "
        "comprovado que nenhuma outra via de exposição provoca o dano)"
    ),
    "H351": (
        "Suspeito de provocar câncer (descrever a via de exposição, se for "
        "conclusivamente comprovado que nenhuma outra via de exposição provoca o "
        "dano)"
    ),
    "H360": (
        "Pode prejudicar a fertilidade ou o feto (indicar o efeito específico, se "
        "conhecido) (indicar a via de exposição, se for conclusivamente "
        "comprovado que nenhuma outra via de exposição provoca o dano)"
    ),
    "H360F": "Pode prejudicar fertilidade",
    "H360D": "Pode prejudicar o feto",
    "H360FD": "Pode prejudicar a fertilidade. Pode prejudicar o feto",
    "H360Fd": "Pode prejudicar a fertilidade. Suspeita-se que prejudique o feto",
    "H360Df": "Pode prejudicar o feto. Suspeita-se que prejudique a fertilidade",
    "H361": (
        "Suspeita-se que prejudique a fertilidade ou o feto (indicar o efeito "
        "específico, se conhecido) (indicar a via de exposição, se for "
        "conclusivamente comprovado que nenhuma outra via de exposição provoca o "
        "dano)"
    ),
    "H361f": "Suspeita-se que prejudique a fertilidade",
    "H361d": "Suspeita-se que prejudique o feto",
    "H361fd": "Suspeita-se que prejudique a fertilidade. Suspeita-se que prejudique o feto",
    "H362": "Pode ser nocivo às crianças alimentadas com leite materno",
    "H370": (
        "Provoca danos aos órgãos (indicar todos os órgãos afetados, se "
        "conhecidos) se ... (indicar a via de exposição, se for conclusivamente "
        "comprovado que nenhuma outra via de exposição provoca o dano)"
    ),
    "H371": (
        "Pode provocar danos aos órgãos (indicar todos os órgãos afetados, se "
        "conhecidos) se ... (indicar a via de exposição, se for conclusivamente "
        "comprovado que nenhuma outra via de exposição provoca o dano)"
    ),
    "H372": (
        "Provoca danos aos órgãos (indicar todos os órgãos afetados, se "
        "conhecidos) por exposição repetida ou prolongada (indicar a via de "
        "exposição, se for conclusivamente comprovado que nenhuma outra via de "
        "exposição provoca o dano)"
    ),
    "H373": (
        "Pode provocar danos aos órgãos (indicar todos os órgãos afetados, se "
        "conhecidos) por exposição repetida ou prolongada (indicar a via de "
        "exposição, se for conclusivamente comprovado que nenhuma outra via de "
        "exposição provoca o dano)"
    ),
    "H300 + H310": "Fatal se ingerido ou em contato com a pele",
    "H300 + H330": "Fatal se ingerido ou se inalado",
    "H310 + H330": "Fatal em contato com a pele ou se inalado",
    "H300 + H310 + H330": "Fatal se ingerido, em contato com a pele ou se inalado",
    "H301 + H311": "Tóxico se ingerido ou em contato com a pele",
    "H301 + H331": "Tóxico se ingerido ou se inalado",
    "H311 + H331": "Tóxico em contato com a pele ou se inalado",
    "H301 + H311 + H331": "Tóxico se ingerido, em contato com a pele ou se inalado",
    "H302 + H312": "Nocivo se ingerido ou em contato com a pele",
    "H302 + H332": "Nocivo se ingerido ou se inalado",
    "H312 + H332": "Nocivo em contato com a pele ou se inalado",
    "H302 + H312 + H332": "Nocivo se ingerido, em contato com a pele ou se inalado",
    "H303 + H313": "Pode ser nocivo se ingerido ou em contato com a pele",
    "H303 + H333": "Pode ser nocivo se ingerido ou se inalado",
    "H313 + H333": "Pode ser nocivo em contato com a pele ou se inalado",
    "H303 + H313 + H333": "Pode ser nocivo se ingerido, em contato com a pele ou se inalado",
    "H315 + H320": "Provoca irritação à pele e irritação ocular",
    "H400": "Muito tóxico para os organismos aquáticos",
    "H401": "Tóxico para os organismos aquáticos",
    "H402": "Nocivo para os organismos aquáticos",
    "H410": "Muito tóxico para os organismos aquáticos, com efeitos prolongados",
    "H411": "Tóxico para os organismos aquáticos, com efeitos prolongados",
    "H412": "Nocivo para os organismos aquáticos, com efeitos prolongados",
    "H413": "Pode provocar efeitos nocivos prolongados para os organismos aquáticos",
    "H420": "Provoca danos à saúde pública e ao meio ambiente pela destruição da camada de ozônio",
}


PRECAUTIONARY_STATEMENT_PHRASES: dict[str, str] = {
    "P101": (
        "Se for necessário consultar um médico, tenha em mãos a embalagem ou o rótulo do produto."
    ),
    "P102": "Mantenha fora do alcance das crianças.",
    "P103": "Leia com atenção e siga todas as instruções.",
    "P201": "Obtenha instruções específicas antes da utilização.",
    "P202": (
        "Não manuseie o produto antes de ter lido e compreendido todas as precauções de segurança."
    ),
    "P210": (
        "Mantenha afastado do calor, superfícies quentes, faíscas, chamas abertas "
        "e outras fontes de ignição. Não fume."
    ),
    "P211": "Não pulverize sobre chama aberta ou outra fonte de ignição.",
    "P212": (
        "Evite o aquecimento em condições de isolamento ou a redução do agente de "
        "dessensibilização."
    ),
    "P220": "Mantenha afastado de vestimentas e outros materiais combustíveis.",
    "P222": "Não deixe entrar em contato com o ar.",
    "P223": "Não deixe entrar em contato com a água.",
    "P230": "Mantenha úmido com ...",
    "P231": "Manuseie e armazene em atmosfera de gás inerte/ ...",
    "P232": "Proteja da umidade.",
    "P233": "Mantenha o recipiente hermeticamente fechado.",
    "P234": "Conserve somente na embalagem original.",
    "P235": "Mantenha em local fresco",
    "P240": "Aterre o vaso contentor e o receptor do produto durante transferências.",
    "P241": "Utilize equipamento [elétrico/de ventilação/de iluminação...] à prova de explosão",
    "P242": "Utilize apenas ferramentas antifaiscantes.",
    "P243": "Tomar medidas de precaução contra descargas eletrostáticas.",
    "P244": "Mantenha válvulas e conexões isentas de óleo e graxa.",
    "P250": "Não submeta a abrasão/choque/ fricção/...",
    "P251": "Não perfure ou queime, mesmo após o uso.",
    "P260": "Não inale poeiras/fumos/gases/ névoas/vapores/aerossóis.",
    "P261": "Evite inalar poeiras/fumos/gases/ névoas/vapores/aerossóis.",
    "P262": "Evite contato com os olhos, com a pele ou com a roupa.",
    "P263": "Evite o contato durante a gravidez e amamentação.",
    "P264": "Lave ... cuidadosamente após o manuseio.",
    "P270": "Não coma, beba ou fume durante a utilização deste produto.",
    "P271": "Utilize apenas ao ar livre ou em locais bem ventilados.",
    "P272": "A roupa de trabalho contaminada não pode sair do local de trabalho.",
    "P273": "Evite a liberação para o meio ambiente.",
    "P280": (
        "Use luvas de proteção/roupa de proteção/proteção ocular/proteção "
        "facial/proteção auricular..."
    ),
    "P282": "Use luvas de proteção contra o frio e equipamento de proteção facial ou ocular.",
    "P283": "Use roupa resistente ao fogo ou retardante de chamas..",
    "P284": "[Em caso de ventilação inadequada], use equipamento de proteção respiratória.",
    "P301": "EM CASO DE INGESTÃO:",
    "P302": "EM CASO DE CONTATO COM A PELE:",
    "P303": "EM CASO DE CONTATO COM A PELE (OU O CABELO):",
    "P304": "EM CASO DE INALAÇÃO:",
    "P305": "EM CASO DE CONTATO COM OS OLHOS:",
    "P306": "EM CASO DE CONTATO COM A ROUPA:",
    "P308": "EM CASO DE exposição ou suspeita de exposição:",
    "P310": "Contate imediatamente um CENTRO DE INFORMAÇÃO TOXICOLÓGICA/ médico/...",
    "P311": "Contate um CENTRO DE INFORMAÇÃO TOXICOLÓGICA/ médico/...",
    "P312": "Em caso de mal-estar, contate um CENTRO DE INFORMAÇÃO TOXICOLÓGICA / médico/...",
    "P313": "Consulte um médico.",
    "P314": "Em caso de mal-estar, consulte um médico.",
    "P315": "Consulte imediatamente um médico.",
    "P320": "É urgente um tratamento específico (veja...neste rótulo).",
    "P321": "Tratamento específico (veja...neste rótulo).",
    "P330": "Enxague a boca.",
    "P331": "NÃO provoque vômito.",
    "P332": "Em caso de irritação cutânea:",
    "P333": "Em caso de irritação ou erupção cutânea:",
    "P334": "Mergulhe em água fria [ou aplique compressas úmidas].",
    "P335": "Remova da pele as partículas soltas.",
    "P336": "Descongele com água morna as áreas afetadas. Não esfregue a área afetada.",
    "P337": "Caso a irritação ocular persista:",
    "P338": "No caso de uso de lentes de contatos, remova- as, se for fácil. Continue enxaguando.",
    "P340": (
        "Remova a pessoa para local ventilado e a mantenha em repouso em uma "
        "posição que não dificulte a respiração."
    ),
    "P342": "Em caso de sintomas respiratórios:",
    "P351": "Enxague cuidadosamente com água durante vários minutos.",
    "P352": "Lave com água em abundância/...",
    "P353": "Enxague a pele com água [ou tome uma ducha].",
    "P360": (
        "Enxague imediatamente com água em abundância a roupa e a pele "
        "contaminadas, antes de se despir."
    ),
    "P361": "Retire imediatamente toda a roupa contaminada.",
    "P362": "Retire a roupa contaminada.",
    "P363": "Lave a roupa contaminada antes de usá-la novamente.",
    "P364": "Lave-a antes de usar novamente.",
    "P370": "Em caso de incêndio:",
    "P371": "Em caso de incêndio de grandes proporções:",
    "P372": "Risco de explosão.",
    "P373": "NÃO combata o fogo quando ele atingir explosivos.",
    "P375": "Combata o incêndio à distância, devido ao risco de explosão.",
    "P376": "Contenha o vazamento, se puder ser feito com segurança.",
    "P377": (
        "Vazamento de gás com chamas: não apague, a menos que se possa conter o "
        "vazamento com segurança."
    ),
    "P378": "Utilize ... para extinção.",
    "P380": "Abandone a área.",
    "P381": "Em caso de vazamento, elimine todas as fontes de ignição.",
    "P390": "Absorva o produto derramado, a fim de evitar danos materiais.",
    "P391": "Recolha o material derramado.",
    "P401": "Armazene...",
    "P402": "Armazene em local seco.",
    "P403": "Armazene em local bem ventilado.",
    "P404": "Armazene em recipiente fechado.",
    "P405": "Armazene em local fechado à chave.",
    "P406": (
        "Armazene em um recipiente resistente à corrosão/...Com um revestimento interno resistente."
    ),
    "P407": "Respeite as distâncias mínimas entre as pilhas/paletes.",
    "P410": "Mantenha ao abrigo da luz solar.",
    "P411": "Armazene a uma temperatura não superior a...°C.",
    "P412": "Não exponha a temperaturas superiores a 50 °C.",
    "P413": (
        "Armazene quantidades a granel superiores a ... kg, a uma temperatura não superior a...°C."
    ),
    "P420": "Armazene afastado de outros materiais.",
    "P501": "Descarte o conteúdo/ recipiente em...",
    "P502": "Solicite informações ao fabricante/ fornecedor sobre a recuperação/ reciclagem.",
    "P503": (
        "Solicite informações ao fabricante/ fornecedor/... sobre o descarte/ "
        "recuperação/reciclagem."
    ),
}
