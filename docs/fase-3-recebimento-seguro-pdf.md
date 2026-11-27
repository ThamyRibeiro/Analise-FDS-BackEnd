# Fase 3 — Recebimento seguro e efêmero do PDF

## Estado

`concluida`

Implementação iniciada e concluída em 11/09/2026. A API recebe uma única FDS em PDF, valida o documento inteiramente em memória e elimina o buffer ao terminar, inclusive em falha, timeout ou cancelamento.

## Endpoint

`POST /api/v1/analyses`

- exige o cookie JWT válido criado pelo login;
- recebe `multipart/form-data` com exatamente um campo `file`;
- aceita somente extensão `.pdf` e `Content-Type: application/pdf`;
- não aceita campos adicionais nem múltiplos arquivos;
- limita o arquivo a 50 MiB, equivalentes a `52.428.800` bytes;
- limita o documento a 100 páginas;
- limita a validação a 60 segundos.

Resposta temporária desta fase:

```json
{
  "api_version": "v1",
  "status": "validated",
  "document": {
    "size_bytes": 496473,
    "page_count": 10
  }
}
```

A resposta não contém nome do arquivo, conteúdo, texto extraído, usuário ou resultado regulatório. A análise das regras ainda não ocorre; ela será construída nas fases posteriores.

## Validações implementadas

- formato válido de `multipart/form-data` e presença do `boundary`;
- tamanho declarado pelo `Content-Length`, quando disponível;
- tamanho real recebido, contado durante o streaming;
- extensão e tipo de conteúdo do arquivo;
- assinatura inicial `%PDF-`;
- estrutura do PDF lida em modo estrito;
- rejeição de PDF vazio, corrompido ou sem páginas;
- rejeição de PDF criptografado ou protegido por senha;
- limite máximo de páginas;
- timeout da inspeção estrutural.

## Erros públicos

| HTTP | Código | Situação |
| --- | --- | --- |
| `400` | `INVALID_MULTIPART` | corpo multipart ausente, incompleto ou inválido |
| `400` | `MULTIPLE_FILES_NOT_ALLOWED` | mais de um arquivo enviado |
| `413` | `PDF_TOO_LARGE` | PDF maior que 50 MiB |
| `415` | `UNSUPPORTED_MEDIA_TYPE` | extensão, MIME ou assinatura incompatível |
| `422` | `INVALID_PDF` | estrutura corrompida, vazia ou sem páginas |
| `422` | `ENCRYPTED_PDF` | documento criptografado |
| `422` | `PAGE_LIMIT_EXCEEDED` | documento maior que 100 páginas |
| `504` | `ANALYSIS_TIMEOUT` | validação maior que 60 segundos |

## Retenção zero

O corpo é consumido em streaming e o limite é aplicado a cada fragmento antes de continuar a gravação. O arquivo aceito fica somente em um `BytesIO`; não é criado arquivo temporário nem utilizado `UploadFile` com spool em disco.

Ao encerrar a requisição, o buffer é truncado e fechado em bloco de limpeza obrigatório. O mesmo procedimento ocorre em erro de parser, entrada rejeitada, timeout e cancelamento. Não existe tabela de análises, documentos ou resultados e nenhum nome, byte ou texto do PDF é registrado pelos logs da aplicação.

O teto elevado de 50 MiB implica consumo relevante de memória por requisição concorrente. Os testes de carga e o dimensionamento definitivo de concorrência continuam reservados para a Fase 11.

## Evidências de conclusão

- 62 testes automatizados aprovados;
- 100% de cobertura de instruções e branches em `app`;
- Ruff de formatação e lint aprovado;
- mypy em modo estrito aprovado;
- OpenAPI contém o upload binário protegido;
- testes comprovam descarte em sucesso, falha, timeout e cancelamento;
- teste impede o uso acidental de arquivo temporário;
- todos os 12 PDFs do corpus foram abertos em modo estrito pelo parser;
- teste real no Docker aceitou uma FDS de 10 páginas;
- teste real no Docker recusou `52.428.801` bytes com `413 PDF_TOO_LARGE`;
- logs do Docker exibiram somente método, rota e status, sem o nome marcador do arquivo;
- PostgreSQL contém somente `users` e `alembic_version`, sem persistência de PDF ou análise;
- Alembic confirmou ausência de migration pendente;
- usuários criados exclusivamente para a validação foram removidos.

## Próxima fase

A Fase 4 implementará a extração rastreável de texto por página, indicadores de qualidade e avisos de páginas sem camada textual. Ela deverá preservar a política de retenção zero já estabelecida.
