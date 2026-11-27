# Fase 5 — Identificação das 16 seções

## Estado

`concluida`

Implementação iniciada e concluída em 14/09/2026.

## Objetivo

Reconhecer e delimitar a estrutura básica da FDS antes de executar qualquer regra de conformidade, mantendo evidência rastreável e retenção zero.

## Estratégia de detecção

O analisador percorre as linhas extraídas na ordem das páginas e somente aceita um cabeçalho quando existem simultaneamente:

- numeração principal de 1 a 16, incluindo a variante `n.0`;
- início de linha compatível com um título de seção;
- significado reconhecível entre os títulos e variantes documentadas;
- correspondência integral do título, depois de normalização exclusiva para detecção.

A normalização de detecção ignora caixa, acentos, espaços repetidos e separadores tipográficos. O texto original não é alterado: título, cabeçalho e número impresso são preservados na representação interna.

Subseções como `1.1` e frases como “consultar a seção 8” são rejeitadas. A numeração impressa e o significado do título são avaliados separadamente. Assim, um cabeçalho impresso como `2. Composição` é reconhecido semanticamente como a seção 3 e registra divergência de numeração.

## Representação interna

Cada seção detectada mantém somente durante a requisição:

- número canônico da seção;
- número exibido no documento;
- título e cabeçalho originais;
- página inicial e final;
- conteúdo delimitado até o próximo cabeçalho reconhecido.

O resultado estrutural calcula números ausentes e duplicados, ordem observada, divergências de numeração e seções sem conteúdo. Esses dados descrevem a estrutura encontrada; a classificação regulatória será responsabilidade do motor de regras da Fase 6.

## Contrato temporário da API

Nenhum endpoint novo foi criado. O endpoint autenticado permanece:

```text
POST /api/v1/analyses
```

A resposta da Fase 4 foi ampliada com `structure`:

```json
{
  "structure": {
    "detected_section_count": 16,
    "missing_sections": [],
    "duplicate_sections": [],
    "sections_in_order": true,
    "numbering_mismatch_count": 0,
    "empty_section_count": 0,
    "sections": [
      {
        "number": 1,
        "displayed_number": "1",
        "title": "IDENTIFICAÇÃO",
        "start_page": 1,
        "end_page": 1,
        "numbering_matches": true
      }
    ]
  }
}
```

O exemplo mostra apenas o novo objeto; os campos `api_version`, `status`, `document` e `warnings` continuam presentes. O conteúdo delimitado não é devolvido neste contrato temporário. A lista `sections` contém apenas evidência estrutural necessária para o cliente.

## Retenção zero

PDF, texto integral, blocos, cabeçalhos e conteúdos delimitados não são persistidos. Somente a localização estrutural selecionada para a resposta deixa o processo, e nenhum conteúdo do documento é enviado aos logs. O buffer continua sendo truncado e fechado ao final do caso de uso, inclusive em erros e timeout.

## Evidências de conclusão

- 16 seções reconhecidas em cada um dos 11 PDFs do corpus;
- dez documentos reconhecidos com sequência estrutural crescente;
- numeração `n.0` reconhecida sem perder o número original;
- variantes em português europeu do MIDA SAN reconhecidas;
- inversão semântica das seções 2 e 3 da FISPQ de ácido clorídrico detectada;
- duas divergências de numeração registradas nesse caso legado;
- páginas inicial e final e conteúdo delimitado para todas as ocorrências;
- casos artificiais de ausência, duplicidade, desordem e seção vazia aprovados;
- subseções, menções no corpo e títulos desconhecidos rejeitados;
- OpenAPI e contrato TypeScript atualizados;
- 96 testes aprovados com 100% de cobertura de instruções e branches;
- Ruff e mypy aprovados sem supressões genéricas.
- imagem Docker reconstruída e API e PostgreSQL saudáveis;
- fluxo real de cadastro, login e análise aprovado com uma FDS de 10 páginas;
- resposta real com 16 seções, ordem crescente, nenhuma ausência, duplicidade, divergência de numeração ou seção vazia;
- logs sem nome, título ou conteúdo do documento e usuário temporário removido.

## Limitações conhecidas

- a detecção atual cobre PDFs digitais em português e as variantes catalogadas;
- cabeçalhos fragmentados em várias linhas ou documentos sem camada textual permanecem não detectáveis;
- OCR continua reservado para a Fase 9;
- reconhecer uma seção não significa declarar seu título ou conteúdo conforme à norma;
- a redação e a decisão das regras ainda exigem o motor versionado e revisão técnica.

## Próxima fase

A Fase 6 criará o motor determinístico e versionado que consumirá este resultado estrutural, produzirá conclusões por regra e preservará a separação entre evidência e julgamento.
