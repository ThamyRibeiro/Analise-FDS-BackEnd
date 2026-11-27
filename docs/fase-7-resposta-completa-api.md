# Fase 7 — Resposta completa da API

## Estado

`concluida`

Implementação iniciada e concluída em 14/09/2026.

## Objetivo

Transformar os resultados estruturais versionados em um parecer efêmero, explicável e suficiente para o frontend, sem salvar estado da análise.

## Contrato implementado

Nenhum endpoint novo foi criado. `POST /api/v1/analyses` passa a devolver:

- `api_version` e `rule_set_version`;
- `overall_status`, calculado pela maior prioridade encontrada;
- `summary`, com total e contagem dos cinco status possíveis;
- características não sensíveis do documento;
- `sections`, com título, numeração e limites por página;
- `findings`, um achado explicável para cada regra executada;
- avisos de extração em `warnings`.

Os campos temporários `status`, `structure` e `rule_results` das Fases 5 e 6 foram removidos. Essa migração planejada ocorre antes do MVP público e está registrada no contrato do frontend.

## Status geral

A prioridade é determinística:

1. `nao_conforme`;
2. `revisao_humana`;
3. `atencao`;
4. `nao_avaliavel`, quando todas as regras não puderem ser avaliadas;
5. `conforme`, quando todas forem conformes.

Uma combinação de conformidades com regras não avaliáveis recebe `atencao`, pois o documento não pode ser apresentado como totalmente conforme nem como totalmente não avaliável.

## Achados e evidências

Cada achado contém:

- identificador, status e seção aplicável;
- descrição do requisito carregada do catálogo versionado;
- referência à ABNT NBR 14725:2023 cadastrada para a regra;
- mensagem produzida pelo avaliador;
- cabeçalhos estruturais encontrados, com página e `bounding_box` nulo enquanto não houver coordenadas confiáveis;
- confiança `1.0` para conclusões determinísticas e nula para regras não avaliáveis.

Somente o cabeçalho detectado pode ser usado como trecho de evidência nesta fase. O conteúdo integral delimitado não é devolvido. Cada trecho é limitado a 300 caracteres, evidências repetidas são removidas e os achados são ordenados por seção, gravidade e identificador.

## Privacidade e segurança

- nenhum relatório, achado ou evidência é persistido;
- nome do arquivo, PDF, texto integral e usuário não aparecem na resposta;
- o relatório é produzido novamente a partir do estado efêmero da mesma requisição;
- nenhum conteúdo do documento é enviado aos logs;
- erros de processamento continuam separados dos status regulatórios.

## Evidências de conclusão

- cálculo de todas as prioridades do status geral;
- contagem consistente dos cinco status;
- ordenação estável por gravidade;
- metadados normativos obtidos do catálogo ativo;
- cabeçalhos como evidência sem exposição do conteúdo da seção;
- limite e deduplicação dos trechos;
- OpenAPI com o contrato completo;
- regressão dos 11 PDFs do corpus;
- 121 testes aprovados com 100% de cobertura de instruções e branches;
- Ruff e mypy aprovados sem avisos ou supressões.
- imagem da API reconstruída e saudável no Docker Compose;
- migração no PostgreSQL em `head` e Alembic sem operações pendentes;
- Desengordurante Nob Lux processado com 16 seções, sete achados conformes e nenhum aviso;
- banco contendo somente `users`, `rule_sets`, `rule_definitions` e controle do Alembic;
- usuário temporário removido e logs sem nome ou conteúdo do documento.

## Limitações

O parecer atual cobre apenas as sete regras estruturais. `conforme` significa conformidade com essas regras e não certifica o conteúdo químico ou a conformidade integral da FDS. Regras de conteúdo e consistência pertencem à Fase 8 e dependem de revisão técnica.

## Próxima fase

A Fase 8 ampliará o catálogo com regras de conteúdo e consistência entre seções. Nenhuma conclusão química deve ser automatizada sem critério objetivo e revisão técnica.
