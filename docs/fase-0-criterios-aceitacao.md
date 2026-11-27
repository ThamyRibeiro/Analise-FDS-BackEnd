# Fase 0 — Critérios de aceitação do MVP

## Estado

`concluida`

## Escopo da primeira entrega funcional

Ao final da Fase 7, o backend deverá receber uma FDS digital em PDF e retornar uma análise estrutural das 16 seções. OCR, validação química avançada e IA não fazem parte desse primeiro marco funcional.

## Cenários de aceitação da API

### CA-API-001 — PDF digital válido

Dado um PDF dentro dos limites e sem criptografia, quando o cliente solicitar a análise, então a API deve retornar `200`, versão das regras, resumo, seções, achados e avisos.

### CA-API-002 — Conteúdo que não é PDF

Dado um arquivo renomeado com extensão `.pdf`, mas sem assinatura e estrutura de PDF, a API deve retornar `415` sem tentar analisá-lo.

### CA-API-003 — Arquivo acima do limite

Dado um upload acima de 50 MiB, a API deve interromper a leitura e retornar `413`.

### CA-API-004 — PDF criptografado

Dado um PDF que exija senha, a API deve retornar `422` com código `ENCRYPTED_PDF`.

### CA-API-005 — Limite de páginas

Dado um PDF com mais de 100 páginas, a API deve retornar `422` com código `PAGE_LIMIT_EXCEEDED`.

### CA-API-006 — Timeout

Se a análise ultrapassar 60 segundos, ela deve ser interrompida, os dados devem ser descartados e a API deve retornar erro padronizado.

### CA-API-007 — Retenção zero

Depois de sucesso, erro, timeout ou cancelamento, não deve existir PDF, texto, imagem, evidência ou resultado salvo em banco, filesystem ou logs.

## Cenários de aceitação estrutural

### CA-EST-001 — Dezesseis seções completas

Dado um documento com as 16 seções em ordem, o sistema deve identificar os números de 1 a 16 e associar cada título à sua página.

### CA-EST-002 — Seção ausente

Dado um documento sem uma das seções, o sistema deve retornar achado para `FDS-EST-001` indicando o número ausente e a ausência de evidência.

### CA-EST-003 — Seção duplicada

Dado um documento com um título principal repetido, o sistema deve retornar achado para `FDS-EST-002` com as páginas das duas ocorrências.

### CA-EST-004 — Ordem incorreta

Dado um documento em que a seção 5 apareça antes da seção 4, o sistema deve retornar achado para `FDS-EST-003` com a sequência observada.

### CA-EST-005 — Menção não é título

Dado um texto como “consultar a seção 8” dentro de outra seção, o sistema não deve interpretar a menção como início da seção 8.

### CA-EST-006 — Extração insuficiente

Se o texto não permitir localizar as seções com confiança, o sistema deve retornar `nao_avaliavel` ou aviso de extração, sem afirmar ausência das seções.

## Base documental disponível

O catálogo completo está em `docs/base-documental-fds.md`. A base contém 11 exemplos e a fonte normativa em `arquivos fds/regras/`.

A ABNT NBR 14725:2023 é a referência de origem para os critérios da análise. As regras executadas pela API devem ser derivadas dessa fonte, versionadas, testáveis e associadas ao item normativo aplicável. Os exemplos de FDS não substituem a norma e não definem conformidade apenas por comparação visual.

## Resultados-base dos documentos disponíveis

### FDS Procytrat FA 10

- PDF digital com 10 páginas e camada de texto.
- As seções de 1 a 16 devem ser detectadas.
- A ordem das seções deve ser reconhecida como crescente.
- Variações de numeração e títulos devem ser preservadas como evidência.
- A classificação final dessas variações fica pendente de revisão da matriz de regras.

### FDS Procyclean 520

- PDF digital com 11 páginas e camada de texto.
- As seções de 1 a 16 devem ser detectadas.
- A ordem das seções deve ser reconhecida como crescente.
- Variações de numeração e títulos devem ser preservadas como evidência.
- A classificação final dessas variações fica pendente de revisão da matriz de regras.

### Demais resultados estruturais preliminares

- Aradur 2965, Desengordurante Nob Lux, Ácido Sulfúrico Técnico 98%, Esmalte Impala e Xileno apresentam as 16 seções em ordem e com títulos próximos do padrão.
- Procyfloc 500 apresenta as 16 seções em ordem, usando a mesma variação de numeração `.0` encontrada nos outros documentos da Procytek.
- MIDA SAN 328 EC apresenta as 16 seções em ordem, mas utiliza português europeu e títulos semanticamente equivalentes que divergem da redação-padrão brasileira.
- FISPQ Pretinho Nob Lux apresenta as 16 seções em ordem, mas é um documento legado anterior à edição de 2023.
- FISPQ Ácido Clorídrico, revisão de 2009, apresenta composição como seção 2 e identificação de perigos como seção 3, constituindo um caso negativo real de sequência e títulos.
- Todos os 11 exemplos possuem camada de texto e estão dentro dos limites iniciais de tamanho e páginas.
- Ainda devem ser acrescentados casos sem camada de texto, criptografados, corrompidos, acima dos limites e com seções ausentes ou duplicadas.

Os PDFs devem ser usados somente em testes autorizados. Como estão versionados no Git, o repositório deve permanecer privado até a confirmação das licenças e permissões aplicáveis.

## Critérios não funcionais iniciais

- Nenhum dado sensível do documento em logs.
- Erros públicos sem stack trace.
- Respostas JSON compatíveis com o contrato versionado.
- Regras determinísticas com testes unitários.
- Endpoint completo com testes de integração.
- Verificação de tipos, lint e formatação aprovados.
- Dependências fixadas e verificadas.
- Documentação atualizada na mesma alteração do comportamento.

## Gate da Fase 0

A Fase 0 poderá ser marcada como concluída quando:

- o contrato inicial da API estiver aprovado;
- os limites iniciais estiverem aprovados;
- os significados dos status estiverem aprovados;
- a política de retenção zero estiver aprovada;
- a matriz estrutural inicial estiver aprovada;
- os resultados-base das FDS de referência iniciais estiverem aprovados;
- os principais cenários de sucesso e erro estiverem descritos.

Gate aprovado em 23/08/2026 com as duas FDS disponíveis naquele momento. O corpus foi posteriormente ampliado e está catalogado em `docs/base-documental-fds.md`. Foi confirmado que não haverá histórico de análises. Posteriormente, o escopo de persistência foi ampliado para incluir usuários e estado de autenticação, além das regras. A Fase 1 foi autorizada e concluída.
