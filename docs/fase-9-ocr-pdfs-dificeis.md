# Fase 9 — OCR e PDFs difíceis

## Resultado

Estado: `concluida` em 15/09/2026.

A API agora reconhece texto de PDFs digitalizados sem alterar o endpoint existente
`POST /api/v1/analyses`. O OCR é acionado automaticamente apenas nas páginas vazias, com
falha de extração nativa ou com menos de 100 caracteres úteis. Páginas que já possuem uma
camada de texto suficiente não são rasterizadas.

## Pipeline implementado

1. O `pypdf` tenta a extração nativa e preserva os blocos e coordenadas disponíveis.
2. Somente as páginas fracas são renderizadas em memória pelo `pypdfium2`, por padrão a
   300 DPI.
3. A imagem é convertida para tons de cinza, recebe contraste automático e nitidez.
4. O PNG é enviado ao Tesseract por `stdin`; o TSV com texto e confiança volta por `stdout`.
5. O modo de segmentação com detecção de orientação trata páginas rotacionadas e tolera
   pequenas inclinações. A renderização em 300 DPI melhora a leitura de imagens de resolução
   inferior.
6. Imagem, bitmap, página e documento são fechados em blocos `finally`. Não há arquivo de
   imagem intermediário, diretório de upload nem persistência do texto reconhecido.

O runtime Docker inclui Tesseract 5, os dados de orientação e os idiomas português e inglês.
O idioma usado pela aplicação é configurável e permanece `por` por padrão.

## Confiança e segurança das conclusões

A confiança de cada página é a média dos níveis informados pelo Tesseract, ponderada pelo
tamanho das palavras reconhecidas. A resposta expõe somente métricas agregadas:

- `ocr_attempted_page_count`: páginas encaminhadas ao OCR;
- `ocr_page_count`: páginas em que o OCR produziu texto;
- `low_confidence_ocr_page_count`: páginas abaixo do limite configurado;
- `ocr_average_confidence`: confiança média entre zero e um, ou `null` quando não houve OCR.

O limite padrão é `0.75`. Se qualquer página reconhecida ficar abaixo dele, a qualidade global
é `insuficiente`; assim o motor não transforma texto incerto em conclusão regulatória
definitiva. As incertezas são explicadas pelos avisos `OCR_APPLIED`, `OCR_LOW_CONFIDENCE` e
`OCR_PAGE_FAILED`. Os avisos anteriores de página vazia, texto escasso ou falha nativa foram
mantidos para compatibilidade e rastreabilidade.

## Configuração

```dotenv
FDS_OCR_ENABLED=true
FDS_OCR_DPI=300
FDS_OCR_LANGUAGE=por
FDS_OCR_PAGE_TIMEOUT_SECONDS=20
FDS_OCR_MIN_CONFIDENCE=0.75
```

O timeout por página complementa o timeout global da análise. Desativar OCR é uma opção
operacional; nessa situação, PDFs sem camada de texto continuam sendo retornados como não
avaliáveis, nunca como conformes por ausência de evidência.

## Verificações concluídas

- testes unitários para TSV, confiança, seleção de páginas, falha do renderizador, falha e
  indisponibilidade do Tesseract, OCR desativado e bloqueio por baixa confiança;
- teste de integração real com PDF rasterizado normal, inclinado em 2 graus e rotacionado em
  90 graus, sem criação de arquivos temporários;
- casos já existentes para PDF protegido, corrompido e acima do limite de 100 páginas;
- CI preparado com Tesseract e pacote de idioma português;
- imagem Docker reconstruída com Tesseract 5.5.0 e idiomas `por`, `eng` e `osd`;
- teste direto no container: três de três páginas reconhecidas, qualidade `boa`, confiança
  média `0.922` e nenhuma página de baixa confiança;
- fluxo real de cadastro, login e upload pelo endpoint: `200 OK`, uma página OCR, qualidade
  `boa`, confiança `0.9143` e aviso `OCR_APPLIED`;
- conta e scripts descartáveis removidos após a validação;
- 198 casos coletados: 197 aprovados no host com cobertura total de 100% e o caso de integração
  condicionado ao Tesseract aprovado separadamente no Docker; Ruff, formatação e mypy sem
  avisos relevantes.

Os 11 PDFs reais do corpus continuam sendo a regressão da extração nativa. Como todos possuem
camada de texto, o cenário OCR é gerado de forma determinística no teste para não versionar uma
cópia redundante ou dados adicionais.

## Limite de responsabilidade

OCR reduz o trabalho manual, mas não torna legível um conteúdo ausente ou visualmente
irrecuperável. A API informa baixa confiança e bloqueia conclusões definitivas; o profissional
de química continua responsável por revisar esses casos e pela decisão técnica final.

## Próxima fase

A próxima etapa é a **Fase 10 — IA assistida**, condicionada a benefício mensurável e uso
autorizado somente nas regras contextuais que o motor determinístico não consegue resolver com
segurança.
