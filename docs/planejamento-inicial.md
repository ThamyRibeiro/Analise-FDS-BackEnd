# Planejamento inicial do backend — Validador de FDS conforme ABNT NBR 14725:2023

## 1. Visão do produto

Backend para receber uma Ficha com Dados de Segurança (FDS) em PDF, analisar sua estrutura e conteúdo em relação à ABNT NBR 14725:2023 e disponibilizar os resultados por API.

O resultado deve indicar, para cada requisito avaliado:

- status: conforme, não conforme, atenção/revisão humana ou não foi possível avaliar;
- requisito da norma utilizado;
- evidência encontrada na FDS, incluindo página e trecho;
- justificativa e nível de confiança da análise.

O produto será uma ferramenta de apoio à conformidade, e não um laudo técnico ou jurídico definitivo.

## Consumidor oficial da API

O frontend oficial será uma aplicação Web desenvolvida com Next.js e TypeScript. Toda decisão de endpoint, autenticação, cookie, CORS, upload, formato de erro e resposta deve ser utilizável pelo navegador e pelo ecossistema do Next.js.

Nenhuma fase pode ser concluída com uma solução que funcione apenas em scripts Python, Swagger ou clientes de API. A compatibilidade com o frontend Web deve possuir contrato e teste de integração. As regras obrigatórias estão em `docs/integracao-frontend-nextjs.md`.

## Processo obrigatório de desenvolvimento

O desenvolvimento deve seguir, em ordem, as fases definidas em `docs/fases-de-desenvolvimento.md`. Não será permitido avançar para uma nova fase antes de verificar as entregas e o critério de conclusão da fase atual.

Decisões e necessidades futuras podem ser registradas antecipadamente, mas sua implementação deve respeitar o roadmap. Qualquer exceção motivada por segurança, privacidade, conformidade legal ou bloqueio técnico deve ser justificada e documentada.

Estado atual do projeto: **Fase 2 — Cadastro e login, em andamento**.

## 2. Objetivo do MVP

Validar automaticamente requisitos estruturais e objetivos de uma FDS:

1. Receber PDF por upload.
2. Extrair texto de PDFs digitais; o suporte a OCR será acrescentado em uma fase posterior.
3. Identificar as 16 seções obrigatórias da FDS.
4. Conferir numeração, ordem e títulos das seções.
5. Validar uma primeira lista de campos obrigatórios por seção.
6. Retornar pela API os resultados, as evidências e os itens que exigem revisão humana.
7. Descartar o PDF e todo conteúdo extraído assim que a resposta for produzida.

## 3. Escopo inicial

### Incluído

- FDS em português.
- Norma-alvo: ABNT NBR 14725:2023.
- Análise de PDF digital e, quando viável, PDF escaneado.
- Checklist estrutural e regras determinísticas.
- Processamento efêmero, sem armazenar o PDF enviado ou o texto extraído.

### Fora do escopo do MVP

- Emissão de laudo, certificação ou aprovação técnica automática.
- Validação química especializada sem revisão de profissional habilitado.
- Suporte a outras normas, idiomas ou formatos de documento.
- Edição da FDS dentro da plataforma.

## 4. Arquitetura proposta do backend

O código será organizado por features/módulos. Cada funcionalidade manterá juntos seus contratos, casos de uso, domínio e persistência. A estrutura e as regras de dependência estão definidas em `docs/arquitetura-de-pastas.md`.

```text
FastAPI / Python (API)
             |
             +--> Processamento em memória
             |        PDF -> seções -> regras
             |        OCR e IA entram somente nas fases previstas
             |
             +--> PostgreSQL (usuários, autenticação, regras e configurações)
             |
             +--> Resposta JSON; descarte dos dados da FDS
```

Python com FastAPI é a recomendação inicial, por ter bom ecossistema para extração de PDFs, OCR, processamento de linguagem e IA.

Responsabilidades:

- autenticação e autorização;
- recebimento e validação segura do PDF;
- processamento do documento durante a requisição;
- execução do motor de regras;
- montagem do resultado e das evidências em memória;
- integração segura com OCR e modelos de IA, se utilizados.
- descarte do PDF, texto e imagens temporárias ao terminar ou falhar.

### Componentes sugeridos

- **API FastAPI:** recebe o PDF, valida a requisição e devolve o resultado da análise.
- **Orquestrador da análise:** coordena extração, identificação das seções e execução das regras dentro do ciclo da requisição.
- **Módulo de autenticação:** implementa cadastro, login com JWT, consulta do usuário autenticado e
  logout no navegador antes de permitir qualquer análise; troca de senha e permissões não fazem parte
  da versão atual.
- **Extrator de PDF:** extrai texto, páginas e coordenadas; OCR será adicionado somente na Fase 9.
- **Motor de regras:** executa regras versionadas e produz achados estruturados.
- **Adaptador de IA:** realiza apenas avaliações contextuais que exijam modelo de linguagem, com evidências obrigatórias.
- **Limpeza de dados:** garante o descarte do PDF, texto extraído e imagens geradas, inclusive em caso de erro.

### Banco de dados

PostgreSQL será usado inicialmente para usuários e hashes de senha. Papéis e eventos mínimos de segurança serão acrescentados em uma fase posterior. O banco também armazenará conjuntos de regras versionados e configurações quando essas fases forem implementadas. Cada regra armazenará seu requisito, critérios, status possíveis e explicação-base para que a API consiga informar se a FDS passou e, quando não passar, por que falhou. O PDF enviado, o texto extraído, as evidências, o resultado da análise e qualquer histórico de análise não serão gravados no banco.

O uso de `pgvector` não é necessário no MVP. Caso seja avaliado futuramente, não deverá ser utilizado para persistir conteúdo dos PDFs enviados pelos usuários.

## 5. Estratégia de análise

### Camada 1 — Regras determinísticas

Validações reproduzíveis e objetivas, por exemplo:

- presença das 16 seções;
- sequência e numeração das seções;
- títulos esperados e variações permitidas;
- presença de campos mínimos;
- campos vazios ou ausentes;
- identificação de produto, revisão, data e paginação quando aplicável.

### Camada 2 — Regras de consistência

Comparações entre informações do próprio documento, por exemplo:

- classificação e frases de perigo/precaução;
- composição, perigos e medidas de emergência;
- dados de transporte presentes e coerentes entre seções.

Essas verificações devem sinalizar possíveis inconsistências, não afirmar conclusão técnica sem base suficiente.

### Camada 3 — IA orientada por evidências

Usada somente quando uma regra não puder ser resolvida de modo determinístico. Toda resposta deve ser estruturada e vinculada a evidências:

```json
{
  "status": "atencao",
  "requisito": "Identificador versionado da regra",
  "pagina": 3,
  "trecho": "Texto encontrado na FDS",
  "justificativa": "Motivo objetivo para a classificação",
  "confianca": 0.82
}
```

Ausência de evidência nunca deve ser transformada em uma afirmação inventada de conformidade ou não conformidade.

## 6. Modelo inicial de dados permanentes

- `users`: contas, estado e hash Argon2id da senha; papéis serão adicionados posteriormente.
- `security_events`: estrutura futura para eventos mínimos de proteção, sem credenciais ou conteúdo de FDS.
- `rule_sets`: versões publicadas das regras implementadas.
- `rules`: regras individuais, origem e critérios de avaliação.
- `system_settings`: configurações técnicas que não contenham dados dos PDFs.

Não haverá tabelas de documentos, análises, achados, evidências ou histórico no MVP. Esses objetos existirão somente em memória durante a requisição e serão serializados diretamente na resposta JSON. O motivo de cada falha será produzido pela regra correspondente e retornado ao cliente junto com a evidência encontrada.

## 7. Fluxo de processamento no backend

1. Usuário registra sua conta com e-mail e senha.
2. Usuário realiza login e recebe um JWT em cookie `HttpOnly`, válido por 7 dias e sem refresh token.
   Pode consultar sua identidade e expirar o cookie por logout; não há troca de senha.
3. Cliente envia o PDF autenticado em uma requisição `multipart/form-data`.
4. API valida autenticação, formato, assinatura do arquivo e tamanho máximo.
5. Backend mantém os bytes e artefatos da FDS somente em memória durante o processamento.
6. Extrator obtém o texto por página; se não houver qualidade suficiente antes da Fase 9, a análise retorna como não avaliável.
7. Motor identifica seções e aplica regras determinísticas, de consistência e contextuais.
8. API monta a resposta JSON com o resumo, os achados e suas evidências.
9. Um bloco de limpeza descarta PDF, texto, imagens e demais dados intermediários, tanto em sucesso quanto em erro.
10. API envia a resposta ao cliente sem criar histórico da análise.

### Endpoints iniciais

- endpoints de cadastro e login definidos em `docs/fase-2-autenticacao-e-seguranca.md`;
- `POST /api/v1/analyses`: exige JWT, recebe um PDF e devolve o resultado completo da análise;
- `GET /api/v1/health`: informa se a API está disponível.

O endpoint de análise será inicialmente síncrono. Devem ser definidos limite de tamanho e tempo máximo para impedir uso excessivo de memória e requisições indefinidas.

## 8. Fases de entrega

O roadmap oficial e obrigatório está em `docs/fases-de-desenvolvimento.md`. A próxima fase é autenticação completa; recebimento e análise de PDFs permanecem bloqueados até a conclusão do seu gate de segurança.

## 9. Riscos e cuidados

- A ABNT NBR 14725:2023 possui direitos autorais: confirmar a licença antes de armazenar, indexar ou enviar o conteúdo a serviços externos de IA.
- PDFs escaneados exigem OCR e podem reduzir a confiabilidade da extração.
- Resultados químicos e regulatórios exigem revisão humana qualificada.
- FDS podem conter informação confidencial: nunca registrar em logs o arquivo, o texto extraído ou trechos da análise.
- O processamento em memória exige limites rígidos de tamanho, páginas, tempo e concorrência para evitar esgotamento de recursos.
- Bibliotecas e serviços externos de OCR ou IA também recebem dados; seu uso deve ser informado e compatível com a política de privacidade do produto.
- Regras devem ser versionadas para que cada resultado seja reproduzível e auditável.

## 10. Decisões a fechar durante o desenvolvimento

1. Definir quem valida tecnicamente as regras e os resultados.
2. Transformar os requisitos autorizados da norma em uma matriz de regras versionada.
3. Escolher provedores de OCR/IA conforme os requisitos de privacidade e retenção zero.
4. Definir limite de tamanho, volume mensal e tempo máximo de processamento dos PDFs.
5. Definir o contrato da API, autenticação e uma FDS de referência para testes de aceitação.

Essas decisões não impedem o início da estrutura do backend, da extração de texto e das primeiras validações estruturais.

## 11. Base documental e materiais necessários posteriormente

O projeto possui uma base documental local em `arquivos fds/`, composta por 11 exemplos de FDS/FISPQ e pela ABNT NBR 14725:2023 na subpasta `arquivos fds/regras/`.

O documento normativo é a fonte de referência para definir o que está correto ou incorreto. Seus requisitos autorizados serão convertidos em regras determinísticas, versionadas e rastreáveis. Os demais PDFs são entradas de referência usadas para desenvolver e comprovar a extração, a identificação estrutural e, nas fases posteriores, as validações de conteúdo e consistência.

O inventário, o papel de cada documento e os resultados preliminares da inspeção estão registrados em `docs/base-documental-fds.md`.

Os documentos disponíveis representam vários layouts e incluem casos atuais, legados e variantes. Entretanto, ainda não representam todos os formatos e situações que o sistema encontrará em produção.

### Documentos adicionais para testes

Posteriormente será necessário obter, com autorização de uso:

- FDS de outros fabricantes e com diferentes estilos de diagramação;
- FDS totalmente conformes, revisadas por profissional qualificado, para servirem como referência positiva;
- FDS com não conformidades conhecidas e documentadas, para testar cada regra individualmente;
- PDFs escaneados, inclinados, com baixa resolução ou páginas rotacionadas, para validar OCR;
- PDFs protegidos, corrompidos, muito grandes ou sem camada de texto, para testar erros e limites;
- documentos com campos vazios, seções ausentes, títulos alterados ou seções fora de ordem;
- versões futuras ou anteriores da norma, caso o produto venha a oferecer validação por versão.

Os documentos de teste devem ser anonimizados quando contiverem informações confidenciais. Como o corpus atual está versionado no Git, o repositório deve permanecer privado até que as permissões de uso e distribuição sejam confirmadas.

### Conhecimento técnico e regulatório

Antes de considerar a validação completa, será necessário:

- um profissional qualificado para interpretar requisitos químicos e regulatórios ambíguos;
- revisão humana da matriz de regras derivada da norma;
- definição do que pode ser classificado automaticamente como `conforme` ou `nao_conforme`;
- definição dos casos que devem retornar `atencao`, `revisao_humana` ou `nao_avaliavel`;
- exemplos confirmados para testar coerência entre classificação, frases de perigo, composição, transporte e demais seções;
- critérios objetivos de aceitação e um conjunto de resultados esperados para testes automatizados.

### Licença e uso da norma

O exemplar disponível da ABNT NBR 14725:2023 apresenta indicação de uso exclusivo/licenciado. Antes de disponibilizar comercialmente o sistema, será necessário confirmar:

- se o conteúdo pode ser transformado em regras utilizadas pelo produto;
- se trechos da norma podem aparecer nas respostas da API;
- se a norma pode ser indexada ou processada por serviços externos;
- se é permitida sua utilização para treinamento, busca semântica ou avaliação por modelos de IA;
- quais referências ao número, item e texto da norma podem ser exibidas ao usuário.

Até essa confirmação, o repositório que contém a norma deve permanecer privado, o documento não deve ser enviado a provedores externos e seu conteúdo integral não deve ser copiado para o banco de dados operacional.

### Privacidade e operação

Antes da publicação do produto, também será preciso definir:

- limite máximo de tamanho e quantidade de páginas por requisição;
- tempo máximo de processamento e comportamento em caso de timeout;
- quantidade de análises simultâneas permitidas;
- política de logs que impeça o registro do PDF e do texto extraído;
- política dos provedores de OCR e IA sobre retenção e uso dos dados;
- estratégia de testes que comprove o descarte dos dados após sucesso, erro ou cancelamento;
- aviso ao usuário de que o resultado apoia a revisão, mas não substitui laudo ou aprovação profissional.
