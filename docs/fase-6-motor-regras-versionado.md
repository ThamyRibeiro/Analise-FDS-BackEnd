# Fase 6 — Motor de regras versionado

## Estado

`concluida`

Implementação iniciada e concluída em 14/09/2026.

## Objetivo

Executar validações estruturais determinísticas, independentes da API e da biblioteca de PDF, utilizando definições permanentes e versionadas sem armazenar documentos ou resultados.

## Catálogo persistido

A migração `20260914_0002` cria:

- `rule_sets`, com versão, descrição, estado ativo e data de criação;
- `rule_definitions`, com chave composta por versão e identificador da regra;
- vínculo obrigatório entre definição e conjunto;
- posição única por conjunto e restrições para seção e ordenação.

O conjunto ativo inicial é `abnt-nbr-14725-2023-mvp.1`, com as regras `FDS-EST-001` a `FDS-EST-007`. Cada definição registra referência normativa, seção aplicável, descrição, tipo, critério objetivo, status permitidos, justificativa esperada, evidência necessária e indicação de revisão humana.

Somente definições e configurações permanentes são persistidas. PDF, texto, estrutura, evidências e resultados continuam efêmeros.

## Motor determinístico

Todas as regras implementam a mesma interface e recebem um contexto com documento extraído e estrutura detectada. O motor:

1. carrega exatamente um conjunto ativo pelo repositório;
2. confere que as definições persistidas correspondem aos avaliadores disponíveis;
3. confere que cada definição pertence à versão ativa;
4. executa as regras em ordem estável;
5. rejeita resultados com status não autorizado pela definição;
6. devolve a versão e os resultados sem gravá-los.

A mesma entrada, o mesmo catálogo e a mesma versão produzem objetos de resultado idênticos, comprovado por teste automatizado.

## Regras iniciais

- `FDS-EST-001`: presença das 16 seções;
- `FDS-EST-002`: unicidade das seções principais;
- `FDS-EST-003`: sequência completa e crescente;
- `FDS-EST-004`: correspondência da numeração impressa;
- `FDS-EST-005`: correspondência dos títulos padronizados;
- `FDS-EST-006`: conteúdo identificável por seção;
- `FDS-EST-007`: limites rastreáveis por página.

Extração insuficiente produz `nao_avaliavel`. Ausência, duplicidade e desordem comprovadas produzem `nao_conforme` nas regras autorizadas. Numeração alternativa e títulos semanticamente reconhecidos, mas ainda não aprovados como equivalentes, produzem `atencao`. As decisões químicas e contextuais continuam fora desta fase.

## Contrato temporário

Nenhum endpoint novo foi criado. `POST /api/v1/analyses` agora inclui:

```json
{
  "rule_set_version": "abnt-nbr-14725-2023-mvp.1",
  "rule_results": [
    {
      "rule_id": "FDS-EST-001",
      "status": "conforme",
      "section_number": null,
      "pages": [1, 3, 4],
      "justification": "As 16 seções obrigatórias foram identificadas."
    }
  ]
}
```

O exemplo mostra somente os novos campos. O contrato completo de resumo, achados e evidências será composto na Fase 7.

Se o banco não possuir exatamente um conjunto ativo, contiver enum inválido ou divergir dos avaliadores disponíveis, a API retorna `503 RULES_NOT_CONFIGURED` sem expor detalhes internos.

## Privacidade e segurança

- resultados não são gravados no PostgreSQL;
- justificativas contêm conclusões estruturais genéricas, não trechos do documento;
- páginas são retornadas como evidência de localização;
- conteúdo delimitado e cabeçalhos completos não são enviados aos logs;
- falhas de configuração retornam mensagem pública genérica;
- o timeout da análise abrange também o carregamento e a execução das regras.

## Evidências de conclusão

- sete definições persistidas no PostgreSQL pela migração;
- um conjunto ativo com versão estável;
- interface comum e motor independentes do transporte e do parser;
- testes unitários individuais para todos os status e desvios estruturais;
- teste de determinismo com duas execuções idênticas;
- rejeição de catálogo ausente, ambíguo, inválido ou incompatível;
- regressão dos resultados esperados para os 11 PDFs;
- OpenAPI e contrato TypeScript atualizados;
- 113 testes aprovados com 100% de cobertura de instruções e branches;
- Ruff e mypy aprovados sem supressões genéricas;
- fluxo real no Docker com sete resultados `conforme` para o Aradur;
- Alembic sem operações pendentes após alinhar constraints da migração e do ORM;
- API e PostgreSQL saudáveis no Docker Compose;
- usuário temporário removido e logs sem conteúdo do documento.

## Limitações conhecidas

- as regras atuais avaliam somente estrutura;
- `atencao` não equivale a não conformidade;
- equivalência regulatória de `n.0`, títulos regionais e documentos legados ainda exige revisão técnica;
- resumo, status geral e achados completos serão entregues na Fase 7;
- regras químicas e de consistência permanecem na Fase 8.

## Próxima fase

A Fase 7 transformará os resultados em uma resposta completa e explicável, com resumo, status geral, seções e achados ordenados, ainda sem persistir a análise.
