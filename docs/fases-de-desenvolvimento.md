# Fases de desenvolvimento do backend

## Validador de FDS conforme ABNT NBR 14725:2023

Este documento define a ordem de desenvolvimento do backend e os critérios mínimos de qualidade para avançar entre as fases.

O sistema receberá uma FDS em PDF, fará a análise durante a requisição, retornará o resultado pela API e descartará o arquivo e todo conteúdo extraído. O PDF, o texto, as evidências e o resultado não serão armazenados no backend.

## Regra de execução do projeto

As fases deste documento são obrigatórias e devem ser executadas na ordem definida. Uma fase somente pode ser iniciada depois que as entregas e o critério de conclusão da fase anterior forem verificados.

Se uma necessidade de uma fase futura for descoberta antecipadamente, ela deve ser registrada, mas não deve provocar a implementação fora de ordem. Exceções só podem ocorrer quando forem necessárias para corrigir segurança, privacidade, conformidade legal ou um bloqueio técnico comprovado, e devem ser documentadas antes da mudança.

O estado de cada fase deve ser registrado como `nao_iniciada`, `em_andamento`, `bloqueada` ou `concluida`. Uma fase não será marcada como `concluida` enquanto existirem entregas obrigatórias ou critérios de qualidade pendentes.

Além dos comandos automatizados, todo arquivo alterado deve ser revisado no editor. Avisos amarelos de tipo, importação, assinatura, código inalcançável ou possível erro não podem ser ignorados silenciosamente: devem ser corrigidos ou receber uma justificativa técnica específica e documentada. Uma fase não será considerada concluída enquanto houver aviso relevante sem análise.

Estado atual: **Fase 12 — piloto e lançamento — em andamento**.

A versão candidata já está publicada na VM real. O encerramento depende do piloto e da comparação dos
resultados com a revisão do profissional de química, além do esclarecimento jurídico da licença da
norma.

Fase 0 concluída em 23/08/2026. Foram aprovados o contrato inicial, os limites operacionais, os status, a retenção zero, a matriz estrutural e os critérios de aceitação. Também foi confirmado que não haverá histórico de documentos ou análises.

Fase 1 concluída em 23/08/2026. A aplicação executa localmente e todos os controles automáticos de qualidade foram aprovados. Por decisão de escopo, containerização e preparação de ambiente de produção foram transferidas para a Fase 11.

Fase 2 concluída em 10/09/2026. Cadastro e login foram validados de ponta a ponta com PostgreSQL 17 no Docker Compose, migração Alembic reproduzível, senha em Argon2id e JWT RS256 em cookie `HttpOnly`. Ao fim da revisão, os 34 testes automatizados atingiram 100% de cobertura; lint e tipagem foram aprovados.

Fase 3 concluída em 11/09/2026. O endpoint autenticado de upload valida em memória extensão, MIME, assinatura, estrutura, criptografia, tamanho máximo de 50 MiB, quantidade de páginas e timeout, sem persistir conteúdo. Os 62 testes automatizados atingiram 100% de cobertura; o fluxo também foi aprovado no Docker com uma FDS real e com um arquivo acima do limite.

Fase 4 concluída em 14/09/2026. A extração por página, a normalização controlada, a rastreabilidade dos blocos, os indicadores de qualidade e os avisos de extração foram aprovados com todo o corpus. Os 74 testes atingiram 100% de cobertura, e o fluxo real no Docker retornou qualidade `boa` sem expor ou persistir o texto.

Fase 5 concluída em 14/09/2026. O analisador estrutural reconhece as 16 seções por significado, preserva título e numeração originais, delimita conteúdo por página e identifica ausência, duplicidade, desordem e incompatibilidade entre número e título. Os 11 documentos do corpus e casos artificiais foram aprovados; os 96 testes atingiram 100% de cobertura.

Fase 6 concluída em 14/09/2026. O catálogo `abnt-nbr-14725-2023-mvp.1` e suas sete definições estruturais foram persistidos por migração no PostgreSQL. O motor determinístico executa cada regra por uma interface comum, valida a configuração carregada e produz resultados efêmeros com versão, status, páginas e justificativa. Os 113 testes atingiram 100% de cobertura.

Fase 7 concluída em 14/09/2026. O contrato temporário foi substituído por status geral, resumo, seções e achados explicáveis com requisito, referência normativa, evidência por página e confiança aplicável. O fluxo real foi aprovado no Docker com PostgreSQL e o Desengordurante Nob Lux; os 121 testes atingiram 100% de cobertura, com lint, formatação, tipagem e Alembic aprovados.

Fase 8 concluída em 15/09/2026. O catálogo `abnt-nbr-14725-2023-mvp.6` possui sete regras estruturais, 16 regras gerais de conteúdo, cinco regras detalhadas e 11 regras cruzadas. Além dos campos mínimos, o motor compara códigos e redações H/P, cruza classificação, rotulagem, composição, primeiros socorros e transporte e encaminha incertezas químicas para revisão humana. Os 183 testes atingiram 100% de cobertura; lint, formatação, tipagem, migrações e o fluxo real com PostgreSQL no Docker foram aprovados. O PDF normativo continua como fonte de verdade e a validação profissional permanece parte do uso responsável e da melhoria contínua, sem ser substituída pela API.

Fase 9 concluída em 15/09/2026. O pipeline detecta páginas sem texto confiável, renderiza somente essas páginas em memória e executa Tesseract em português com orientação automática. A API expõe métricas de uso e confiança do OCR e classifica o documento como insuficiente quando a confiança fica abaixo do limite, impedindo conclusões regulatórias definitivas. PDFs rasterizados normais, inclinados e rotacionados foram aprovados no Docker sem arquivos intermediários; PDFs protegidos, corrompidos e acima de 100 páginas permanecem cobertos. A suíte coletou 198 casos: 197 foram aprovados no host com 100% de cobertura e o caso condicionado ao Tesseract foi aprovado separadamente no Docker; Ruff, formatação e mypy também foram aprovados.

Fase 10 concluída em 15/09/2026 por alteração de escopo aprovada pelo responsável. A assistência por
IA deixou de fazer parte da versão atual e passou a ser uma melhoria futura patrocinada pelo cliente.
A fundação independente de provedor seleciona somente `FDS-CRZ-007` e
`FDS-CRZ-010` quando o resultado determinístico já exige revisão humana, limita o contexto a evidências
mínimas e não confiáveis, exige saída estruturada e rejeita regra, status, confiança ou evidência inválidos.
O código experimental e `ai_assistance` permanecem no contrato, mas `FDS_AI_ENABLED=false` e o `.env`
não contém endpoint, modelo ou chave. Assim, nenhuma chamada externa é feita e o parecer determinístico
continua soberano. A implementação preservada não é requisito nem bloqueio das fases seguintes e somente
será retomada com patrocínio explícito do cliente, autorização de dados e benchmark profissional.

Fase 11 iniciada em 15/09/2026. A preparação para uma VM de 1 GB de RAM e um núcleo mantém uma única
análise pesada por vez, aplica rate limiting por usuário, timeout, headers de segurança, logs métricos sem
conteúdo da FDS e readiness com verificação do PostgreSQL. A configuração de produção usa usuário sem
privilégios, filesystem somente leitura, capacidades removidas e limites de CPU, memória e processos.
Troca de senha, recuperação de senha e envio de e-mail não fazem parte do produto atual por decisão
explícita do responsável; o escopo de autenticação permanece cadastro e login.

Fase 11 concluída em 15/09/2026. O perfil de produção foi validado com usuário sem privilégios,
readiness do PostgreSQL, filesystem somente leitura, headers de segurança e limites totais de 512 MiB
para API e banco. Testes reais mediram PDFs entre 173.860 e 1.527.889 bytes, com a API entre 74 e 87 MiB
após as execuções; a concorrência recusou a segunda análise pesada com `503`. A vulnerabilidade encontrada
no pytest foi corrigida, a nova auditoria não encontrou vulnerabilidades conhecidas e os 269 testes
atingiram 100% de cobertura, com Ruff e mypy aprovados.

Fase 12 iniciada em 15/09/2026. A versão candidata foi implantada em
`/home/ubuntu/Projeto-FDS`, isolada pelo projeto Docker `analise-fds`, com PostgreSQL próprio sem porta
publicada e API em `127.0.0.1:8001`. O Nginx publica somente o domínio
`https://fds.137-131-247-103.nip.io`, com certificado Let's Encrypt e redirecionamento HTTP para HTTPS.
Readiness, autenticação e análise real de PDF foram aprovadas. Os containers e recursos do projeto
financeiro existente não foram alterados. O piloto químico e a verificação jurídica continuam
pendentes, portanto a fase permanece em andamento.

O detalhamento da fase atual está registrado em `docs/fase-12-piloto-e-lancamento.md`. O encerramento
da fase anterior permanece documentado em `docs/fase-11-seguranca-desempenho-confiabilidade.md`.

## Princípios do projeto

- Qualidade e rastreabilidade têm prioridade sobre velocidade de entrega.
- Toda conclusão deve estar associada a uma regra e a uma evidência da FDS.
- Ausência de evidência não pode ser transformada em conclusão inventada.
- Regras determinísticas devem ser preferidas sempre que possível.
- IA será complementar e não será usada para substituir regras objetivas.
- Casos incertos devem ser identificados como revisão humana ou não avaliáveis.
- A mesma entrada, processada pela mesma versão, deve gerar o mesmo resultado determinístico.
- Nenhum dado do PDF pode permanecer no banco, filesystem ou logs após a requisição.
- O sistema será uma ferramenta de apoio, não um laudo ou aprovação profissional automática.
- O consumidor oficial da API será um frontend Web em Next.js com TypeScript; toda entrega deve ser compatível com navegador, CORS, cookies e contratos JSON tipáveis.

## Fase 0 — Requisitos e critérios de aceitação

### Objetivo

Definir de forma verificável o que a primeira versão da API deve receber, analisar e retornar.

### Atividades

- Definir o contrato inicial da requisição e da resposta.
- Definir limites iniciais de tamanho, páginas e tempo de processamento.
- Definir os status `conforme`, `nao_conforme`, `atencao`, `revisao_humana` e `nao_avaliavel`.
- Definir quais dados nunca podem ser armazenados ou registrados em logs.
- Criar a primeira matriz de regras estruturais.
- Estabelecer os resultados esperados para o corpus de FDS de referência disponível.
- Definir formato padronizado para erros de validação e processamento.

### Entregas

- Contrato inicial da API.
- Matriz inicial de regras estruturais.
- Casos e critérios de aceitação do MVP.

### Critério de conclusão

É possível descrever objetivamente o que a primeira versão aceita, rejeita e retorna, incluindo os principais casos de erro.

## Fase 1 — Fundação técnica do backend

### Objetivo

Criar uma base reproduzível, testável e preparada para crescimento.

### Atividades

- Criar o projeto Python com FastAPI.
- Organizar a aplicação por features/módulos, conforme `docs/arquitetura-de-pastas.md`.
- Configurar ambientes e variáveis; por decisão do responsável, o `.env` é uma exceção versionada somente no repositório privado.
- Implementar tratamento padronizado de erros.
- Configurar logs estruturados sem conteúdo das FDS.
- Configurar testes automatizados.
- Configurar formatação, lint e verificação de tipos.
- Criar o endpoint `GET /api/v1/health`.
- Configurar integração contínua.

### Entregas

- Aplicação executável localmente.
- Primeiro endpoint da API.
- Pipeline automatizado de qualidade.

### Critério de conclusão

O projeto inicia de forma reproduzível e testes, lint, formatação e tipagem passam automaticamente.

## Fase 2 — Cadastro e login

### Objetivo

Criar a camada inicial de identidade, com cadastro e login, antes de expor qualquer funcionalidade de análise de documentos.

### Atividades

- Configurar PostgreSQL, SQLAlchemy e migrações com Alembic.
- Criar usuários com identificador UUID e e-mail único normalizado.
- Armazenar senhas somente como hash Argon2id.
- Implementar cadastro e login.
- Implementar listagem autenticada dos usuários, expondo somente identificador e e-mail.
- Implementar JWT válido por 7 dias em cookie `HttpOnly`.
- Não implementar refresh token; após a expiração, o usuário realiza login novamente.
- Proteger todas as rotas de negócio com autenticação obrigatória.
- Configurar CORS com lista explícita de origens.
- Aplicar limitação de tentativas em registro e login.
- Impedir enumeração de contas por mensagens ou tempo de resposta.
- Garantir que senhas, tokens e segredos nunca apareçam em logs.
- Criar testes unitários, integração com PostgreSQL e testes de abuso.

### Entregas

- Módulo `auth` inicial e organizado por feature.
- Modelos e migrações de usuários.
- Autenticação JWT por cookie integrada ao OpenAPI.
- Endpoints de cadastro, login e listagem autenticada de usuários documentados.
- Matriz de acesso público e autenticado.
- Testes de segurança e cobertura aprovados.

### Critério de conclusão

Cadastro e login funcionam de ponta a ponta; rotas protegidas rejeitam tokens ausentes, expirados ou inválidos; nenhuma credencial é armazenada ou registrada em texto puro.

O detalhamento obrigatório desta fase está em `docs/fase-2-autenticacao-e-seguranca.md`.

## Fase 3 — Recebimento seguro e efêmero do PDF

### Objetivo

Receber o documento sem persistir seu conteúdo.

### Atividades

- Criar o endpoint `POST /api/v1/analyses` com `multipart/form-data`.
- Validar extensão, tipo de conteúdo e assinatura real do arquivo.
- Aplicar limite de tamanho antes de carregar o documento por completo.
- Rejeitar arquivos inválidos, incompatíveis, corrompidos ou criptografados.
- Manter o conteúdo somente em memória durante a análise.
- Garantir limpeza em caso de sucesso, erro, timeout ou cancelamento.
- Impedir que nome, bytes ou texto do PDF apareçam em logs indevidos.

### Entregas

- Endpoint capaz de receber e validar uma FDS.
- Política técnica de retenção zero implementada e testada.

### Critério de conclusão

Testes demonstram que arquivos e textos não permanecem no banco, filesystem ou logs após a requisição.

## Fase 4 — Extração de conteúdo

### Objetivo

Transformar o PDF em uma representação interna rastreável por página.

### Atividades

- Extrair texto página por página.
- Normalizar caracteres sem modificar o significado do conteúdo.
- Preservar a página e, quando possível, as coordenadas de cada bloco.
- Detectar páginas vazias ou sem camada de texto.
- Calcular indicadores de qualidade da extração.
- Tratar PDFs malformados sem derrubar a aplicação.
- Separar claramente avisos de extração e erros fatais.

### Estrutura interna esperada

```text
Documento
  └── páginas
      └── blocos de texto
          └── linhas e coordenadas
```

### Entregas

- Extrator de texto desacoplado da API.
- Representação interna do documento.
- Testes com o corpus de FDS de referência catalogado.

### Critério de conclusão

As FDS digitais catalogadas são extraídas integralmente e cada trecho utilizado na análise pode ser associado à página correta.

## Fase 5 — Identificação das 16 seções

### Objetivo

Compreender a estrutura básica da FDS antes de validar seu conteúdo.

### Atividades

- Localizar as 16 seções.
- Reconhecer títulos e variações tipográficas permitidas.
- Conferir numeração e sequência.
- Detectar seções ausentes, duplicadas ou fora de ordem.
- Delimitar o conteúdo pertencente a cada seção.
- Registrar a página inicial e final de cada seção.
- Evitar que simples menções a uma seção sejam confundidas com seu título.

### Entregas

- Analisador estrutural das seções.
- Resultado estruturado com localização e conteúdo.
- Casos artificiais para seções ausentes, duplicadas e desordenadas.

### Critério de conclusão

Os testes reconhecem corretamente as seções das FDS catalogadas e identificam os problemas estruturais dos casos reais e artificiais.

## Fase 6 — Motor de regras versionado

### Objetivo

Executar validações independentes da API e da biblioteca de extração de PDF.

### Estrutura mínima de cada regra

- identificador único;
- versão do conjunto de regras;
- item correspondente da norma;
- seção aplicável;
- descrição do requisito;
- tipo da validação;
- critério objetivo;
- status possíveis;
- justificativa esperada;
- evidência necessária;
- indicação de revisão humana.

### Atividades

- Definir a interface comum das regras.
- Implementar inicialmente apenas regras determinísticas.
- Registrar a versão das regras em toda resposta.
- Isolar regras regulatórias da infraestrutura da API.
- Permitir testes individuais para cada regra.
- Preparar PostgreSQL apenas para regras e configurações permanentes, sem dados das FDS.

### Entregas

- Motor de regras determinístico e versionado.
- Primeiro conjunto de regras estruturais.
- Testes unitários por regra.

### Critério de conclusão

A mesma entrada e a mesma versão das regras produzem sempre o mesmo resultado.

## Fase 7 — Resposta completa da API

### Objetivo

Entregar ao cliente um resultado explicável e suficiente para apresentação no frontend.

### Contrato inicial esperado

```json
{
  "rule_set_version": "2023.1",
  "summary": {},
  "sections": [],
  "findings": [],
  "warnings": []
}
```

### Dados mínimos de um achado

- status;
- identificador e descrição da regra;
- item correspondente da norma;
- seção da FDS;
- página;
- trecho encontrado;
- justificativa;
- confiança, quando aplicável.

### Atividades

- Padronizar o resumo da análise.
- Ordenar achados por seção e gravidade.
- Diferenciar erros de processamento de não conformidades.
- Incluir avisos de baixa qualidade da extração.
- Garantir que nenhum estado precise ser salvo para produzir a resposta.

### Entregas

- `POST /api/v1/analyses` funcional de ponta a ponta.
- Especificação OpenAPI atualizada.
- Exemplos documentados de sucesso e erro.

### Critério de conclusão

Um cliente consegue explicar cada resultado utilizando somente os dados retornados pela API.

## Fase 8 — Regras de conteúdo e consistência

### Objetivo

Ampliar a análise além da presença e ordem das seções.

### Atividades

- Validar campos obrigatórios de cada seção.
- Diferenciar campo ausente, vazio, não aplicável, não disponível e não identificado.
- Comparar classificação e frases de perigo.
- Avaliar consistência entre composição, perigos e primeiros socorros.
- Validar informações relacionadas ao transporte.
- Criar regras cruzadas entre seções.
- Encaminhar situações ambíguas para revisão humana.
- Preparar evidências e estados de revisão humana para validação pelo profissional qualificado durante o uso.

### Entregas

- Conjunto ampliado de regras por seção.
- Regras de consistência entre seções.
- Base de testes com resultados esperados e revisados.

### Critério de conclusão

As regras objetivas foram revisadas contra a fonte normativa, possuem casos positivos, negativos e inconclusivos automatizados e encaminham decisões químicas não determinísticas ao profissional qualificado.

## Fase 9 — OCR e PDFs difíceis

### Objetivo

Analisar documentos sem camada de texto ou com baixa qualidade visual.

### Atividades

- Detectar automaticamente quando OCR é necessário.
- Processar somente as páginas que precisam de OCR.
- Tratar páginas rotacionadas, inclinadas ou com baixa resolução.
- Medir a confiança do texto reconhecido.
- Impedir conclusões definitivas baseadas em extração pouco confiável.
- Testar PDFs escaneados, protegidos, corrompidos e com muitas páginas.
- Confirmar que imagens intermediárias também sejam descartadas.

### Entregas

- Camada opcional de OCR.
- Métricas de confiança da extração.
- Casos de teste representando PDFs difíceis.

### Critério de conclusão

O conjunto de PDFs difíceis atinge a qualidade mínima definida e todas as falhas ou incertezas são informadas claramente.

## Fase 10 — IA assistida

### Objetivo

Avaliar requisitos contextuais que não possam ser resolvidos de maneira segura por regras determinísticas.

### Atividades

- Selecionar somente regras elegíveis para IA.
- Enviar apenas o contexto mínimo necessário.
- Exigir saída estruturada e validada.
- Exigir evidência, página, justificativa e confiança.
- Proteger o sistema contra instruções maliciosas presentes no PDF.
- Retornar resultado inconclusivo quando não houver evidência suficiente.
- Avaliar precisão, custo, latência e privacidade.
- Confirmar política de retenção zero do provedor.
- Não enviar a norma completa para serviços externos sem autorização.

### Entregas

- Adaptador de IA desacoplado do motor principal.
- Conjunto de avaliações reproduzíveis.
- Comparação documentada entre resultado automático e revisão humana.

### Critério de conclusão

As avaliações demonstram que a IA melhora resultados contextuais sem inventar evidências ou reduzir a rastreabilidade.

## Fase 11 — Segurança, desempenho e confiabilidade

### Objetivo

Preparar o serviço para uso real e concorrente.

### Atividades

- Revisar e validar os arquivos-base Dockerfile e Compose para o ambiente de produção.
- Executar a aplicação em container com usuário sem privilégios e healthcheck.
- Executar testes de carga e concorrência.
- Medir consumo de memória por tamanho e quantidade de páginas.
- Aplicar limites de tempo, memória e requisições.
- Proteger o parser contra PDFs maliciosos.
- Analisar vulnerabilidades das dependências.
- Validar e ajustar o rate limiting para o ambiente real.
- Auditar autenticação, autorização, rotação de chaves e invalidação de JWTs.
- Manter fora do escopo troca e recuperação de senha e envio de e-mail, conforme decisão do produto.
- Executar testes de invasão direcionados ao módulo de autenticação.
- Coletar métricas sem conteúdo sensível.
- Testar falhas de serviços externos.
- Comprovar retenção zero em sucesso, erro, timeout e cancelamento.

### Entregas

- Relatório de desempenho e limites operacionais.
- Controles de segurança e privacidade.
- Versão candidata a produção.

### Critério de conclusão

Os requisitos mensuráveis de segurança, privacidade, desempenho e estabilidade foram atingidos e não há falhas críticas conhecidas.

## Fase 12 — Piloto e lançamento

### Objetivo

Validar o sistema com documentos reais antes da disponibilização ampla.

### Atividades

- Testar FDS de diferentes fabricantes e layouts.
- Comparar os resultados com revisão humana qualificada.
- Medir falsos positivos, falsos negativos e casos inconclusivos.
- Corrigir regras com base em evidências.
- Documentar limitações conhecidas.
- Preparar versionamento, publicação e rollback.
- Confirmar juridicamente a licença de uso da norma.
- Definir o aviso de que o resultado não substitui aprovação profissional.

### Entregas

- Relatório do piloto.
- Regras ajustadas e versionadas.
- Documentação operacional e de limitações.
- Primeira versão de produção.

### Critério de conclusão

Os resultados técnicos são aceitáveis, as regras foram revisadas, o uso da norma foi esclarecido e não existem problemas críticos abertos.

## Qualidade obrigatória em todas as fases

Uma funcionalidade só pode ser considerada concluída quando possuir, conforme aplicável:

- testes unitários;
- testes de integração;
- testes de regressão com resultados esperados;
- tipagem sem erros;
- lint e formatação aprovados;
- documentação do comportamento público;
- tratamento explícito de erros;
- revisão de segurança e privacidade;
- comprovação de que dados do PDF não foram persistidos;
- rastreabilidade entre requisito, regra, resultado e evidência.
- contrato compatível com o frontend Next.js e exemplo de consumo em TypeScript.

Falhas de qualidade não devem ser acumuladas para uma fase futura quando fizerem parte do comportamento implementado na fase atual.

## Estratégia geral de testes

### Testes unitários

Aplicados a normalização de texto, identificação de seções, regras individuais, cálculo dos resumos e validação de contratos.

### Testes de integração

Aplicados ao endpoint completo, parser de PDF, banco de regras, tratamento de erros e integrações externas.

### Testes de regressão

Cada FDS aprovada para testes terá um resultado esperado versionado. Alterações intencionais nos resultados deverão ser revisadas antes de atualizar os arquivos de referência.

### Testes de segurança

Incluem arquivos disfarçados, PDFs malformados, conteúdo excessivo, nomes maliciosos, tentativa de injeção por texto e verificação de vazamento em logs.

### Testes de privacidade

Devem comprovar que PDF, texto, imagens, evidências e resultados não permanecem após a conclusão, falha, timeout ou cancelamento.

### Testes de desempenho

Devem medir tempo e memória por arquivo, quantidade de páginas, concorrência e utilização de OCR ou IA.

## Marcos de entrega

### Marco 1 — Base executável

Concluído ao final da Fase 1. O backend executa com controles automáticos de qualidade.

### Marco 2 — Cadastro e login

Concluído ao final da Fase 2. Usuários podem criar uma conta, realizar login e acessar futuras rotas de negócio com autenticação válida.

### Marco 3 — Pipeline seguro de PDF

Concluído ao final da Fase 4. A API recebe, valida, extrai e descarta o documento.

### Marco 4 — MVP funcional

Concluído ao final da Fase 7. O usuário envia uma FDS e recebe uma análise estrutural explicável das 16 seções.

### Marco 5 — Validação regulatória ampliada

Concluído ao final da Fase 8. O sistema avalia campos obrigatórios e consistência, com regras revisadas.

### Marco 6 — Cobertura de documentos difíceis

Concluído ao final da Fase 9. O sistema trata PDFs escaneados e informa limitações de leitura.

### Marco 7 — Avaliação contextual

Concluído ao final da Fase 10, somente se a IA demonstrar benefício mensurável e uso autorizado.

### Marco 8 — Produção

Concluído ao final da Fase 12, após segurança, piloto, revisão técnica e esclarecimento da licença.

## Próximo passo

Executar o piloto com o profissional de química, registrar o resultado esperado para FDS de fabricantes
e layouts distintos, medir divergências e esclarecer juridicamente a licença de uso da norma antes de
marcar a Fase 12 como concluída.
