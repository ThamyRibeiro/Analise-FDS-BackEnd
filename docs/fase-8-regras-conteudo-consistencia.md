# Fase 8 — Regras de conteúdo e consistência

## Estado

`concluida`

Implementação iniciada em 14/09/2026 e concluída em 15/09/2026.

## Fonte e escopo

A Tabela 53, o Anexo A normativo e os Anexos D e E da ABNT NBR 14725:2023 são a fonte de verdade das regras. O PDF normativo permanece no corpus privado e não é consultado durante a requisição. O banco guarda somente definições versionadas e referências; PDF, texto, evidências e resultados continuam efêmeros.

O sistema automatiza critérios objetivos e reduz a conferência manual. Ele não inventa conclusão quando a evidência é insuficiente: nesses casos retorna `revisao_humana` ou `nao_avaliavel`. A validação do profissional de química permanece como etapa de uso e melhoria contínua, não como alegação de certificação automática da FDS.

## Catálogo concluído

O catálogo ativo é `abnt-nbr-14725-2023-mvp.6`, criado pela migração `20260915_0007`. As versões anteriores são preservadas e ficam inativas. O conjunto possui 39 regras:

- sete regras estruturais;
- 16 regras gerais de conteúdo, uma por seção;
- cinco regras detalhadas;
- 11 regras de consistência cruzada;
- 98 verificações de campos gerais e detalhados.

Cada definição registra identificador estável, posição, seção aplicável, referência normativa, critério objetivo, evidência exigida, status possíveis e necessidade de revisão humana.

## Regras de conteúdo detalhado

- `FDS-DET-001`: elementos de rotulagem da Seção 2;
- `FDS-DET-002`: primeiros socorros por inalação, pele, olhos e ingestão;
- `FDS-DET-003`: proteção de olhos/face, pele, respiração e perigos térmicos;
- `FDS-DET-004`: regulamentações e modais terrestre, hidroviário e aéreo;
- `FDS-DET-005`: número ONU, nome de embarque, classe, número de risco, grupo de embalagem, perigo ambiental, precauções especiais e transporte a granel.

Os campos distinguem `presente`, `vazio`, `nao_aplicavel`, `nao_disponivel`, `ausente` e `nao_identificado`. Um conteúdo narrativo que não corresponda a rótulo controlado gera atenção, sem ser transformado automaticamente em ausência ou não conformidade.

## Regras de consistência cruzada

- `FDS-CRZ-001`: validade das referências explícitas entre seções;
- `FDS-CRZ-002`: códigos H usados devem existir no Anexo D;
- `FDS-CRZ-003`: códigos P usados devem existir no Anexo E;
- `FDS-CRZ-004`: códigos textuais de pictograma `GHS01` a `GHS09` são proibidos na FDS;
- `FDS-CRZ-005`: código H e frase de perigo devem preservar a redação normativa fixa;
- `FDS-CRZ-006`: código P e frase de precaução devem preservar a redação normativa fixa;
- `FDS-CRZ-007`: classificação declarada e classes representadas pelos códigos H devem ser compatíveis;
- `FDS-CRZ-008`: declaração explícita de produto não classificado não pode coexistir com elementos de perigo;
- `FDS-CRZ-009`: perigos por via de exposição devem possuir primeiros socorros correspondentes;
- `FDS-CRZ-010`: perigos devem possuir rastreabilidade mínima na composição, com identidade, CAS e concentração;
- `FDS-CRZ-011`: a declaração de transporte deve ser coerente com número ONU e dados essenciais.

A ausência dos códigos opcionais H ou P não é uma falha. Código inexistente ou código textual de pictograma produz `nao_conforme`. Variação da redação normativa, dado essencial incompleto ou via de primeiros socorros não confirmada produz `atencao`. Relações químicas que o texto extraído não confirma com segurança produzem `revisao_humana`. Contradições explícitas produzem `nao_conforme`.

## Validação concluída

- 183 testes aprovados e cobertura total de 100%, incluindo ramos positivos, negativos, inconclusivos e os 11 PDFs reais;
- Ruff, formatação e mypy aprovados sem avisos relevantes ou supressões silenciosas;
- catálogo `mvp.6` validado em SQLite por upgrade, downgrade e novo upgrade;
- PostgreSQL 17 no Docker em `20260915_0007 (head)`, sem operações Alembic pendentes;
- 39 definições ativas no PostgreSQL, posições de 1 a 39 e `FDS-CRZ-011` como última regra;
- cadastro, login por cookie `HttpOnly` e upload real aprovados; a conta descartável foi removida ao final;
- Desengordurante Nob Lux processado com 16 páginas, 39 achados, 35 conformes e quatro em atenção;
- nenhuma revisão humana nesse documento; as atenções são rastreáveis e incluem as divergências objetivas de redação P;
- resultados esperados de todo o corpus congelados como regressão;
- nenhum documento, texto extraído, evidência ou resultado persistido.

## Limite de responsabilidade

A conclusão desta fase significa que o software cobre o escopo objetivo planejado e explica quando depende do químico. Não significa que a API emita laudo, aprove uma FDS ou substitua responsabilidade profissional. Novos exemplos e decisões do profissional podem ampliar sinônimos e regras em versões posteriores sem reabrir a implementação concluída da `mvp.6`.

## Próxima fase

A próxima fase é a **Fase 9 — OCR e documentos difíceis**, dedicada a PDFs escaneados, páginas sem camada de texto e qualidade de extração insuficiente.
