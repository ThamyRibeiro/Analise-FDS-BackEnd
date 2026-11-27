# Arquitetura de pastas

## Decisão

O backend seguirá uma arquitetura orientada a features/módulos. Essa decisão é obrigatória para todo o desenvolvimento e faz parte do gate de qualidade da Fase 1.

Não serão criadas pastas globais como `controllers`, `services`, `repositories` ou `schemas` para reunir arquivos de todas as funcionalidades. Cada módulo manterá próximos o contrato HTTP, a aplicação, o domínio e a persistência relacionados à sua própria feature.

## Estrutura base

```text
app/
├── main.py
├── modules/
│   ├── health/
│   │   ├── router.py
│   │   └── schemas.py
│   ├── auth/                     # cadastro e login na Fase 2
│   │   ├── router.py
│   │   ├── schemas.py
│   │   ├── service.py
│   │   ├── domain.py
│   │   ├── models.py
│   │   ├── repository.py
│   │   ├── dependencies.py
│   │   ├── password.py
│   │   └── tokens.py
│   ├── analyses/                 # a partir da Fase 3
│   │   ├── router.py
│   │   ├── schemas.py
│   │   ├── service.py
│   │   ├── domain.py
│   │   ├── report.py
│   │   ├── multipart.py
│   │   └── processing/
│   │       ├── pdf.py
│   │       ├── ocr.py            # implementado na Fase 9
│   │       ├── sections.py       # a partir da Fase 5
│   │       ├── quality.py
│   │       └── text.py
│   ├── rules/                    # implementado na Fase 6
│   │   ├── catalog.py
│   │   ├── content.py
│   │   ├── domain.py
│   │   ├── models.py
│   │   ├── repository.py
│   │   └── service.py
│   └── ai/                       # assistência opcional da Fase 10
│       ├── domain.py
│       ├── provider.py
│       ├── openai_compatible.py
│       ├── factory.py
│       ├── service.py
│       └── evaluation.py
└── shared/
    ├── config.py
    ├── errors.py
    └── logging.py

tests/
├── modules/
│   ├── health/
│   ├── auth/
│   ├── analyses/
│   ├── rules/
│   └── ai/
└── shared/
```

As pastas futuras mostradas no exemplo não devem ser criadas vazias. Elas serão adicionadas somente na fase em que a funcionalidade for implementada.

## Responsabilidades

### `main.py`

É a raiz de composição da aplicação. Cria o FastAPI, registra infraestrutura compartilhada e conecta os routers públicos dos módulos. Não contém regra de negócio.

### `modules/`

Contém as features do produto. Cada módulo deve ser compreensível e testável de forma isolada.

Um módulo pode conter, quando necessário:

- `router.py`: transporte HTTP e códigos de resposta;
- `schemas.py`: modelos públicos de entrada e saída;
- `service.py`: casos de uso e orquestração;
- `domain.py`: entidades, valores e regras puras do domínio;
- `repository.py`: contrato de persistência do módulo;
- `models.py`: modelos específicos do banco;
- subpastas técnicas que existam apenas dentro daquela feature.

Esses arquivos não são obrigatórios em todos os módulos. A estrutura deve crescer conforme a necessidade real, sem criar abstrações vazias.

### `shared/`

Contém somente capacidades realmente utilizadas por mais de um módulo, como configuração, erros públicos e logging.

Uma implementação não deve ser colocada em `shared` apenas porque talvez seja reutilizada no futuro. Primeiro ela permanece no módulo proprietário; só é movida quando a reutilização for comprovada.

## Módulos planejados

### `health`

Verificação técnica da disponibilidade da API. Implementado na Fase 1.

### `analyses`

Responsável pelo ciclo efêmero da FDS: recebimento, validação, extração, identificação de seções, execução das regras e montagem da resposta. Será construído gradualmente entre as Fases 3 e 8.

O módulo não poderá persistir PDF, texto, evidência, resultado ou histórico.

Na Fase 3, `multipart.py` implementou a leitura limitada diretamente para memória. Na Fase 4, `processing/pdf.py` valida e extrai cada página, `processing/text.py` normaliza o conteúdo e `processing/quality.py` classifica a qualidade e produz avisos. Na Fase 5, `processing/sections.py` reconhece títulos, delimita o conteúdo e calcula indicadores estruturais sem executar regras de conformidade. Na Fase 7, `report.py` passou a compor o status geral, o resumo e os achados explicáveis. O serviço garante o timeout e o descarte do buffer em qualquer saída do caso de uso.

### `auth`

Responsável por cadastro, login com JWT, consulta do usuário autenticado, logout no navegador e proteção
das rotas de negócio. Não há refresh token, troca ou recuperação de senha na versão atual.

O módulo armazenará usuários e estado de autenticação no PostgreSQL, mas nunca armazenará conteúdo ou resultado de FDS.

### `rules`

Responsável pelas definições versionadas das regras, seus critérios, explicações-base e avaliadores determinísticos. Implementado na Fase 6 com catálogo permanente no PostgreSQL e motor puro independente de FastAPI, SQLAlchemy e `pypdf`. Na Fase 8, `content.py` passou a declarar os tópicos mínimos e equivalências lexicais controladas de cada seção.

Esse módulo não armazena resultados de análises. O módulo `analyses` carrega o conjunto ativo por uma interface pública, executa as regras sobre a estrutura efêmera e inclui a versão e os resultados na resposta atual.

### `ai`

Responsável apenas pela assistência contextual opcional da Fase 10. Define um contrato de
provedor, limita e marca o contexto como não confiável, valida a saída estruturada, confere a
evidência contra os trechos enviados e mede tokens, custo e latência. O adaptador HTTP permanece
desabilitado sem configuração e aprovação explícitas. O benchmark lê casos rotulados localmente
e retorna somente métricas agregadas; não persiste evidências ou respostas.

## Regras de dependência

- `main.py` pode importar os routers públicos dos módulos e itens de `shared`.
- Um router chama o serviço do seu próprio módulo; não implementa regra de negócio.
- O serviço coordena domínio e interfaces de infraestrutura.
- O domínio não importa FastAPI, banco de dados ou bibliotecas de PDF.
- Um módulo não importa detalhes internos de outro módulo.
- Integrações entre módulos usam interfaces públicas e tipos explicitamente expostos.
- `shared` não importa nenhum módulo de negócio.
- Nenhum módulo cria dependência circular.

## Testes

A pasta `tests` espelha a organização de `app`.

- regras puras recebem testes unitários próximos ao módulo correspondente;
- routers recebem testes de integração HTTP;
- repositórios recebem testes de integração com banco;
- o pipeline completo da análise recebe testes de ponta a ponta sem persistir o documento.

## Critério de revisão arquitetural

Toda nova funcionalidade deve responder antes de ser criada:

1. A qual módulo de negócio ela pertence?
2. Ela é uma regra de domínio, caso de uso, transporte ou infraestrutura?
3. A dependência aponta na direção permitida?
4. Há algum dado da FDS sendo persistido ou registrado indevidamente?
5. Os testes estão no módulo equivalente?

Se não houver uma resposta clara, a alteração não está pronta para ser integrada.
