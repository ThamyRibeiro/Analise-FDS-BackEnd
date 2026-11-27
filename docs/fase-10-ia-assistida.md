# Fase 10 — IA assistida

## Estado

Estado: `concluida` em 15/09/2026 por alteração de escopo.

A integração foi desativada depois que o console do provedor apresentou consumo tarifável. A IA foi
retirada do escopo da versão atual e deixou de ser requisito para as fases seguintes. O projeto opera
somente com o motor determinístico: não há chave de provedor no `.env`, nenhuma FDS é enviada a serviço
de IA e nenhuma chamada externa de IA é realizada. A fundação permanece preservada para uma futura
avaliação patrocinada pelo cliente.

A fundação segura, a integração com o pipeline e um adaptador HTTP compatível com o contrato de
Chat Completions foram implementados. A IA permanece desabilitada por padrão, mas seu estado e
suas métricas agora fazem parte da resposta pública em `ai_assistance`. A ativação depende da
seleção explícita de um provedor, confirmação contratual de retenção zero e de um conjunto de
casos revisados por profissional de química para medir precisão real.

## Escopo inicial elegível

Somente resultados que o motor determinístico já classificou como `revisao_humana` podem ser
encaminhados à assistência. O primeiro allowlist contém:

- `FDS-CRZ-007`: compatibilidade contextual entre classes declaradas e códigos H;
- `FDS-CRZ-010`: rastreabilidade contextual entre perigos e informações de composição.

Regras estruturais, campos objetivos, códigos H/P, contradições explícitas e qualquer resultado
já conclusivo não são enviados. O adaptador também não executa quando a extração do documento é
`insuficiente`.

## Controles implementados

- interface assíncrona `AiProvider`, sem dependência do motor de regras ou de um fornecedor;
- adaptador configurável para endpoint compatível com Chat Completions e JSON Schema estrito;
- entrada separada em requisito, critério e `untrusted_evidence`, deixando explícito que texto do
  PDF é dado não confiável e nunca instrução;
- contexto máximo configurável, limitado a oito evidências de 300 caracteres e 4.000 caracteres
  no total por padrão;
- nenhuma cópia da norma integral, do PDF ou de seções completas no pedido ao adaptador;
- saída estruturada com campos extras proibidos, página, evidência, justificativa, status e
  confiança obrigatórios;
- status sugerido restrito aos status permitidos pela definição versionada da regra;
- evidência aceita somente quando é substring verificável do trecho e da página enviados;
- rejeição explícita de candidato sem evidência, regra trocada, status proibido, evidência
  inventada, justificativa vazia, baixa confiança e falha do provedor;
- falhas registradas apenas por código, sem texto do documento ou mensagem sensível da exceção;
- respostas HTTP transitórias (`429`, `500`, `502`, `503` e `504`) recebem até três tentativas
  curtas, respeitando `Retry-After` com espera limitada;
- o resultado é uma sugestão separada e não altera o resultado determinístico;
- a aplicação recusa iniciar com IA ativa sem endpoint, modelo e três confirmações explícitas de
  política de dados;
- endpoint HTTP é permitido somente fora de produção; produção exige HTTPS;
- tokens de entrada e saída, latência e custo estimado são retornados sem registrar o conteúdo.

## Configuração segura

```dotenv
FDS_AI_ENABLED=false
FDS_AI_MAX_CONTEXT_CHARS=4000
FDS_AI_MIN_CONFIDENCE=0.8
FDS_AI_PROVIDER_NAME=openai-compatible
FDS_AI_ENDPOINT=
FDS_AI_API_KEY=
FDS_AI_MODEL=
FDS_AI_TIMEOUT_SECONDS=20
FDS_AI_RETENTION_ZERO_CONFIRMED=false
FDS_AI_NO_TRAINING_CONFIRMED=false
FDS_AI_DATA_PROCESSING_APPROVED=false
```

A Groq e o modelo `qwen/qwen3.8-27b` foram usados somente durante a validação experimental. A integração
operacional foi desligada, e endpoint, modelo e chave foram removidos do `.env`. Nenhuma credencial de
provedor de IA deve ser versionada. Uma futura reativação exige patrocínio explícito do cliente, nova
autorização de tratamento de dados e repetição do benchmark profissional.

Os preços opcionais `FDS_AI_INPUT_COST_PER_MILLION_TOKENS` e
`FDS_AI_OUTPUT_COST_PER_MILLION_TOKENS` permitem estimar custo quando o provedor informa uso. Eles
devem ser adicionados somente com os valores reais do modelo escolhido.

## Avaliação reproduzível

A fundação inclui cálculo explícito de:

- quantidade de casos revisados;
- avaliações aceitas após os controles de segurança;
- status iguais à revisão humana;
- acurácia sobre todos os casos revisados, contando também casos sem resposta aceita;
- cobertura de respostas aceitas, rejeições, latência média e custo estimado.

O formato reproduzível está em `evaluations/cases.example.json`, e a execução é feita por:

```powershell
.venv\Scripts\python.exe scripts\evaluate_ai.py caminho\casos-revisados.json
```

O relatório imprime apenas métricas agregadas. Evidências e respostas individuais não são
persistidas nem impressas.

## Metas para aprovação

A IA somente pode ser ativada para uso real quando um benchmark independente atender
simultaneamente a todas as metas abaixo:

- ao menos 60 casos revisados, sendo no mínimo 30 de cada regra elegível e incluindo documentos
  nativos e submetidos a OCR;
- acurácia mínima de 95% sobre todos os casos, contando rejeições como erro;
- cobertura mínima de 80% e taxa de resolução contextual maior que a do motor determinístico;
- zero evidência inventada aceita e 100% das evidências aceitas localizáveis na página informada;
- latência p95 máxima de 8 segundos por avaliação contextual;
- custo estimado máximo de US$ 0,02 por caso, com preços reais do modelo configurados;
- nenhuma alteração ou regressão nos resultados determinísticos;
- retenção zero, não treinamento e região de processamento comprovados e aprovados.

Se qualquer meta falhar, `FDS_AI_ENABLED` permanece `false` e o resultado continua
`revisao_humana`.

Os testes atuais comprovam o contrato e os controles com dados sintéticos, incluindo texto que
simula instrução maliciosa. Eles não comprovam ganho químico e não podem ser usados para declarar
a fase concluída.

## Validação técnica

Executada em 15/09/2026:

- Ruff de formatação e lint sem avisos;
- mypy sem problemas em 84 arquivos-fonte;
- suíte completa com 259 testes aprovados e 1 teste de integração OCR ignorado quando o
  Tesseract local não está disponível;
- cobertura total de 100%, incluindo desvios condicionais;
- imagem Docker reconstruída, API e PostgreSQL saudáveis;
- `GET /api/v1/health` respondendo normalmente após a reconstrução;
- fluxo real autenticado no Docker com o PDF Procytrat, 39 regras,
  `ai_assistance.enabled=true`, `attempted=2` e nenhum `provider_failure`;
- `.env` sem chave de provedor e com `FDS_AI_ENABLED=false` após a suspensão comercial da integração.

## Gate para retomada

Antes de reativar a IA, ainda são necessários:

1. comparar os resultados contra casos revisados pelo profissional de química;
2. confirmar que a norma não será enviada e que somente os trechos mínimos autorizados serão usados;
3. obter casos rotulados pelo profissional de química para `FDS-CRZ-007` e `FDS-CRZ-010`;
4. preencher a base profissional, executar o benchmark com o provedor escolhido e somente então
   decidir pela aprovação definitiva para produção.

Até esses itens serem atendidos e o cliente patrocinar o provedor, o parecer determinístico continua
soberano e a assistência permanece desabilitada. Casos contextuais continuam marcados como
`revisao_humana`, sem tentativa de obter sugestão externa.

## Correção de acionamento e regressão

O teste real com diferentes leiautes revelou que `FDS-CRZ-007` e `FDS-CRZ-010` podiam chegar a
`revisao_humana` sem evidências, fazendo a assistência permanecer em `attempted=0`. As duas regras
agora preservam trechos mínimos das Seções 2 e 3 para a avaliação contextual.

A proteção contra regressão inclui:

- casos parametrizados com classificações, códigos H e composições apresentados em formatos e
  páginas diferentes;
- garantia de uma a oito evidências para `FDS-CRZ-007` em revisão;
- garantia de evidências do perigo e da composição para `FDS-CRZ-010` em revisão;
- rejeição explícita `missing_evidence` se um candidato voltar a chegar sem contexto;
- testes isolados do `.env` operacional, impedindo ativação externa acidental na suíte;
- `User-Agent` próprio para evitar o bloqueio do cliente Python pela proteção HTTP da Groq;
- até três tentativas curtas para limites e indisponibilidades transitórias do provedor.

Após a correção, o fluxo real no Docker com o Procytrat produziu `enabled=true`, `attempted=2` e
nenhum `provider_failure`. Respostas com confiança insuficiente ou evidência não reproduzida pelo
modelo continuam rejeitadas de forma explícita, sem alterar o parecer determinístico.

## Priorização de evidências contextuais

Os testes reais com Procyclean 520 e Aradur 2965 mostraram que limitar o contexto apenas pela ordem
do texto podia omitir justamente a evidência que originou a revisão. A seleção passou a ser
específica para cada cruzamento:

- `FDS-CRZ-007` coloca primeiro as frases dos códigos H cuja classe não foi confirmada, impedindo
  que muitas linhas de classificação ocultem o perigo pendente;
- `FDS-CRZ-010` reconstrói registros de ingredientes quebrados pelo leiaute do PDF e prioriza os
  trechos que reúnem identidade, CAS, classificação e concentração;
- cabeçalhos e descrições genéricas permanecem apenas como contexto de reserva;
- o prompt informa que células de tabela podem estar repartidas em várias linhas e proíbe tratar
  cabeçalho isolado como comprovação de composição.

O limite de oito evidências e 300 caracteres por evidência foi preservado. O corte de confiança
continua em `0.8`; ele não deve ser reduzido para mascarar contexto insuficiente. Testes de regressão
garantem a prioridade do código H pendente e de registros completos de ingredientes.

O Procytrat FA10 revelou ainda uma tabela cuja ordem interna dos objetos do PDF diverge da ordem
visual. Para esse caso, `FDS-CRZ-007` passou a reconstruir somente as linhas visuais das tabelas de
classificação da Seção 2 usando posição vertical e horizontal. A correção é deliberadamente local à
regra e não altera a detecção global das 16 seções. O corpus completo é usado como regressão para
garantir que os demais leiautes preservem seus resultados.

Falhas temporárias de rede também passam pelas três tentativas já previstas. A política agora cobre
erros de conexão e timeout, além dos códigos HTTP transitórios, e permite respeitar `Retry-After` por
até cinco segundos. Erros permanentes continuam falhando imediatamente e nenhuma falha do provedor
altera o parecer determinístico.

## Suspensão comercial da integração

Em 15/09/2026, a IA foi retirada do runtime ativo após a constatação de consumo tarifável no console
do provedor. A chave, o endpoint e o modelo foram removidos do `.env`, todas as confirmações de envio
foram revertidas e `FDS_AI_ENABLED=false` foi aplicado ao container. A verificação dentro do próprio
container confirmou `service_created=false`; a API permaneceu saudável. Ruff, mypy e os 259 testes
foram aprovados, com 100% de cobertura e um teste OCR condicionado ao Tesseract local ignorado.

O código da fundação não gera custo enquanto desabilitado e foi mantido apenas para evitar retrabalho
caso o cliente patrocine a retomada. A reativação não é automática e deverá obedecer ao gate deste
documento.
