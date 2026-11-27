# Fase 4 — Extração de conteúdo

## Estado

`concluida`

Implementação iniciada e concluída em 14/09/2026.

## Objetivo

Transformar cada PDF validado em uma representação interna rastreável por página, medir objetivamente a qualidade do texto obtido e preservar a política de retenção zero.

## Representação interna

Cada documento extraído mantém somente durante a requisição:

- páginas numeradas a partir de 1;
- texto normalizado de cada página;
- blocos textuais na ordem informada pelo PDF;
- posição `x`, `y` e tamanho da fonte quando a matriz do PDF for válida;
- estado de cada página: `extracted`, `empty` ou `failed`;
- qualidade geral e avisos de extração.

As coordenadas são âncoras no sistema do PDF e não são apresentadas como caixas delimitadoras exatas. A Fase 5 poderá usá-las, junto com o texto e a página, para localizar evidências sem depender apenas de uma string global.

## Normalização

A normalização preserva o significado do conteúdo e executa somente:

- composição Unicode NFC;
- conversão de finais de linha para `LF`;
- troca de espaço não separável por espaço comum;
- remoção de caracteres nulos;
- remoção de espaços ao final das linhas e nas bordas do texto.

Não são removidos acentos, números, pontuação ou quebras internas relevantes.

## Classificação da qualidade

Uma página é considerada útil quando possui pelo menos 100 caracteres normalizados. Esse limiar foi definido após medir o corpus atual, no qual a página menos densa possui 383 caracteres extraídos.

- `boa`: todas as páginas possuem texto útil e nenhuma extração falhou;
- `parcial`: pelo menos 50% das páginas possuem texto útil;
- `insuficiente`: menos de 50% das páginas possuem texto útil.

Páginas vazias, páginas com pouco texto e falhas isoladas geram avisos explícitos. Um PDF inteiramente sem camada de texto recebe qualidade `insuficiente` e segue sem conclusão regulatória; OCR permanece reservado para a Fase 9. Se todas as páginas falharem por erro do parser, a API retorna `422 TEXT_EXTRACTION_FAILED`.

## Contrato temporário da API

O endpoint permanece `POST /api/v1/analyses`. O texto extraído não é devolvido nesta fase.

```json
{
  "api_version": "v1",
  "status": "validated",
  "document": {
    "size_bytes": 202560,
    "page_count": 10,
    "text_extraction_quality": "boa",
    "text_page_count": 10,
    "empty_page_count": 0,
    "failed_page_count": 0
  },
  "warnings": []
}
```

Avisos públicos possíveis:

- `PAGES_WITHOUT_TEXT`;
- `PAGES_WITH_LOW_TEXT`;
- `PAGE_TEXT_EXTRACTION_FAILED`;
- `TEXT_EXTRACTION_INSUFFICIENT`.

Cada aviso contém código, mensagem genérica e números das páginas afetadas, sem conteúdo do documento.

## Retenção zero

PDF, texto, blocos e coordenadas permanecem apenas em memória. A resposta expõe somente contadores, qualidade e avisos. Nenhum conteúdo é gravado no PostgreSQL, filesystem ou logs, e o buffer do upload continua sendo truncado e fechado ao término da requisição. Os loggers internos de `pypdf` e `fontTools` são desativados de forma direcionada para impedir que diagnósticos das bibliotecas incluam detalhes do documento.

## Evidências atuais

- extração real dos 11 PDFs de exemplo;
- todas as páginas do corpus classificadas como úteis;
- qualidade `boa` para os 11 documentos;
- normalização Unicode e de finais de linha testada;
- posições válidas e matrizes inválidas testadas;
- páginas vazias, escassas e com falha isolada testadas;
- falha total traduzida para erro público sem conteúdo sensível;
- 74 testes aprovados localmente;
- 100% de cobertura de instruções e branches;
- Ruff e mypy aprovados localmente.
- imagem Docker reconstruída com `fontTools`;
- API e PostgreSQL saudáveis no Docker Compose;
- fluxo real de cadastro, login e extração aprovado com uma FDS de 10 páginas;
- resposta real com qualidade `boa`, 10 páginas textuais, nenhuma página vazia ou falha e zero avisos;
- resposta e logs sem nome ou conteúdo do documento;
- logs internos de processamento de documentos desativados e testados;
- usuário temporário de validação removido;
- Alembic sem operações pendentes e sem persistência nova.

## Próxima fase

A Fase 5 implementará a localização, ordenação e delimitação das 16 seções, utilizando o texto, as páginas e as posições preservadas pela representação interna desta fase.
