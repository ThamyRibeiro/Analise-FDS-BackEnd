# Fase 0 — Contrato inicial da API

## Estado

`concluida`

Este contrato descreve o comportamento esperado do MVP. Ele será transformado em especificação OpenAPI durante a Fase 1 e implementado nas fases seguintes.

## Endpoint de saúde

### `GET /api/v1/health`

Resposta esperada: `200 OK`.

```json
{
  "status": "ok",
  "service": "fds-validator-api",
  "version": "0.1.0"
}
```

O endpoint não acessa nem retorna informações de documentos.

## Endpoint de análise

### `POST /api/v1/analyses`

Recebe uma única FDS e retorna o resultado completo na mesma requisição. A análise não cria identificador persistente e não pode ser consultada posteriormente.

### Requisição

- Content-Type: `multipart/form-data`.
- Campo obrigatório: `file`.
- Tipo aceito: PDF com assinatura `%PDF-` válida.
- Quantidade: exatamente um arquivo por requisição.
- Tamanho máximo inicial: 50 MiB.
- Quantidade máxima inicial: 100 páginas.
- Tempo máximo inicial da análise: 60 segundos.
- PDF protegido por senha: rejeitado no MVP.

Os limites serão configuráveis, mas mudanças devem ser acompanhadas de testes de memória e desempenho.

### Resposta de sucesso

Status: `200 OK`.

```json
{
  "api_version": "v1",
  "rule_set_version": "abnt-nbr-14725-2023-mvp.1",
  "overall_status": "atencao",
  "summary": {
    "total": 4,
    "conforme": 2,
    "nao_conforme": 0,
    "atencao": 2,
    "revisao_humana": 0,
    "nao_avaliavel": 0
  },
  "document": {
    "size_bytes": 202560,
    "page_count": 10,
    "text_extraction_quality": "boa",
    "text_page_count": 10,
    "empty_page_count": 0,
    "failed_page_count": 0,
    "ocr_attempted_page_count": 0,
    "ocr_page_count": 0,
    "low_confidence_ocr_page_count": 0,
    "ocr_average_confidence": null
  },
  "sections": [],
  "findings": [
    {
      "rule_id": "FDS-EST-001",
      "status": "conforme",
      "section_number": null,
      "requirement": "A FDS deve conter as 16 seções obrigatórias.",
      "normative_reference": "ABNT NBR 14725:2023, seção 4.2, Tabela 1",
      "message": "As 16 seções foram identificadas.",
      "correction": null,
      "evidence": [
        {
          "page": 1,
          "text": "Trecho encontrado no documento",
          "source_text": "Trecho encontrado no documento",
          "found": "Trecho encontrado no documento",
          "expected": null,
          "correction": null,
          "bounding_box": null
        }
      ],
      "confidence": 1.0
    }
  ],
  "warnings": [],
  "ai_assistance": {
    "enabled": false,
    "attempted": 0,
    "accepted": 0,
    "estimated_cost_usd": null,
    "assessments": [],
    "rejections": []
  }
}
```

Nas evidências, `bounding_box` usa `[x, y, largura, altura]`, valores normalizados entre 0 e 1 e
origem no canto superior esquerdo. `found` mostra o conteúdo efetivamente encontrado, `expected`
mostra o valor normativo quando houver comparação objetiva e `correction` descreve a troca pontual.

### `POST /api/v1/analyses/review-pdf`

Recebe o mesmo `multipart/form-data` e aplica os mesmos limites, autenticação e códigos de erro de
`POST /api/v1/analyses`. Retorna `application/pdf`: uma cópia do documento original com as evidências
localizadas destacadas em amarelo e páginas adicionais de relatório. O relatório apresenta o erro, a
correção sugerida e a referência ABNT. Todo o processamento é efêmero e o PDF gerado não é persistido.

O campo `document` contém apenas características calculadas para a resposta atual. Nome do arquivo, hash, texto integral e identificadores do usuário não devem ser retornados por padrão.

Durante a Fase 5, o contrato temporário também expõe `structure`, com contadores de seções, ausências, duplicidades, ordem, divergências de numeração e a localização dos títulos detectados. O conteúdo integral delimitado permanece somente na representação interna até a montagem da resposta completa prevista para a Fase 7.

Na Fase 6, a resposta temporária passou a incluir `rule_set_version` e `rule_results`. Cada resultado informa regra, status, seção aplicável, páginas e justificativa. Resumo, status geral e evidências completas permanecem reservados para a Fase 7.

Na Fase 7, o contrato completo substituiu os campos temporários `status`, `structure` e `rule_results` por `overall_status`, `summary`, `sections` e `findings`. Essa é uma migração planejada dentro da API `v1`, ainda anterior ao MVP público. Os consumidores devem usar o tipo documentado em `docs/integracao-frontend-nextjs.md`.

Na Fase 8, cada achado de conteúdo passa a incluir `fields`. Cada campo informa identificador, rótulo, estado (`presente`, `vazio`, `nao_aplicavel`, `nao_disponivel`, `ausente` ou `nao_identificado`), página e trecho de evidência quando disponível.

Na Fase 9, `document` passou a informar quantas páginas foram enviadas ao OCR, quantas foram reconhecidas, quantas ficaram abaixo do limite de confiança e a confiança média. Baixa confiança torna a qualidade global `insuficiente` e impede conclusões definitivas.

Na Fase 10, `ai_assistance` passou a informar se a assistência contextual está habilitada, quantas
regras foram tentadas e aceitas e as métricas rastreáveis de cada sugestão. A sugestão não altera
`overall_status`, `summary` ou o status determinístico de qualquer achado. A integração permanece
desabilitada até a aprovação do provedor e do benchmark profissional.

## Status de avaliação

### `conforme`

Há evidência suficiente de que o requisito objetivo foi atendido.

### `nao_conforme`

Há evidência suficiente de que um requisito objetivo não foi atendido.

### `atencao`

Foi encontrada uma variação, possível inconsistência ou condição que deve ser destacada, mas que ainda não permite concluir não conformidade.

### `revisao_humana`

O requisito depende de interpretação técnica ou regulatória que não deve ser decidida automaticamente.

### `nao_avaliavel`

O sistema não conseguiu obter evidência confiável para avaliar o requisito, por exemplo devido à qualidade da extração.

## Cálculo do status geral

O status geral representa a prioridade mais crítica encontrada:

1. `nao_conforme`, quando existir ao menos uma não conformidade confirmada;
2. `revisao_humana`, quando não houver não conformidade, mas existir revisão obrigatória;
3. `atencao`, quando houver apenas alertas e conformidades;
4. `nao_avaliavel`, quando não for possível avaliar nenhum requisito de forma conclusiva;
5. `conforme`, quando todos os requisitos aplicáveis forem avaliados como conformes e não houver alertas.

O status geral não representa certificação da FDS.

## Resposta padronizada de erro

```json
{
  "error": {
    "code": "PDF_TOO_LARGE",
    "message": "O PDF excede o limite permitido.",
    "details": {
      "max_size_bytes": 52428800
    },
    "request_id": "identificador-tecnico-sem-dados-do-documento"
  }
}
```

### Erros iniciais

| HTTP | Código | Situação |
|---|---|---|
| 400 | `INVALID_MULTIPART` | Requisição de upload inválida |
| 400 | `MULTIPLE_FILES_NOT_ALLOWED` | Mais de um arquivo enviado |
| 413 | `PDF_TOO_LARGE` | Arquivo acima de 50 MiB |
| 415 | `UNSUPPORTED_MEDIA_TYPE` | Conteúdo não é PDF |
| 422 | `INVALID_PDF` | Estrutura PDF inválida ou corrompida |
| 422 | `ENCRYPTED_PDF` | PDF exige senha |
| 422 | `PAGE_LIMIT_EXCEEDED` | Documento possui mais de 100 páginas |
| 422 | `TEXT_EXTRACTION_FAILED` | Não foi possível extrair conteúdo no escopo atual |
| 503 | `RULES_NOT_CONFIGURED` | Catálogo ativo ausente, ambíguo ou inválido |
| 504 | `ANALYSIS_TIMEOUT` | Análise ultrapassou 60 segundos |
| 500 | `INTERNAL_ERROR` | Erro interno não previsto |

Erros internos não podem retornar stack trace, texto extraído ou detalhes sensíveis.

## Retenção zero

- O corpo do PDF permanece somente em memória durante a requisição.
- O parser multipart deve ser configurado para não transferir o upload para arquivo temporário em disco dentro do limite aceito.
- PDF, texto, blocos, imagens e evidências não são gravados no PostgreSQL.
- O conteúdo não pode ser enviado a logs, métricas, rastreamento ou monitoramento de erros.
- A limpeza deve ocorrer em bloco garantido, inclusive em erro, timeout ou cancelamento.
- O MVP não terá endpoints de histórico, consulta por ID ou reprocessamento.
- O PostgreSQL armazenará regras versionadas, configurações, usuários e estado necessário de autenticação; cada regra fornecerá os critérios e a explicação-base utilizada no resultado.
- Quando uma regra não for atendida, a resposta deve informar o motivo e a evidência correspondente sem persistir esse resultado.

## Itens que serão implementados em fases posteriores

- Fase 1: modelos do contrato e documentação OpenAPI.
- Fase 2: cadastro de usuários e login com JWT; consulta do usuário autenticado e logout no navegador
  foram adicionados na integração de produção, enquanto troca de senha e permissões permanecem fora do
  escopo atual.
- Fase 3: upload, validações de segurança e retenção zero.
- Fase 4: extração por página, normalização, rastreabilidade e qualidade.
- Fase 5: identificação e delimitação das seções.
- Fases 6 a 8: regras e achados.
- Fase 9: OCR.
- Fase 10: IA assistida, somente se aprovada.
