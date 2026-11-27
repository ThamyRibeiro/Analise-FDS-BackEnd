# Base documental de FDS e regras de análise

## Objetivo

A pasta `arquivos fds/` contém o corpus local que será utilizado no desenvolvimento e na validação da API. Os documentos têm duas funções diferentes:

- os PDFs diretamente em `arquivos fds/` são exemplos de entrada que a API deverá receber, extrair e analisar;
- o PDF em `arquivos fds/regras/` é a fonte normativa de referência para definir o que deve ser verificado e como interpretar a estrutura e o conteúdo de uma FDS.

Esta pasta é uma base documental de desenvolvimento. Ela não altera a política de retenção zero: PDFs enviados por usuários em produção, textos extraídos, evidências e resultados continuarão existindo somente durante a requisição e não serão adicionados a essa base.

## Papel da fonte normativa

O documento `arquivos fds/regras/669939043-ABNT-NBR-14725-2023-Produtos-Quimicos-In_260910_084144.PDF` contém a ABNT NBR 14725:2023. O arquivo possui 542 páginas no PDF, incluindo páginas preliminares, e possui camada de texto.

Para o escopo de FDS, os pontos centrais identificados são:

- Seção 7: comunicação de perigos por meio da FDS;
- item 7.3: conteúdo e modelo geral da FDS;
- Tabela 53: informações mínimas aplicáveis a cada seção;
- Anexo A, normativo: instruções para elaboração e preenchimento das seções;
- Anexo B: modelo orientativo de FDS.

A norma determina a existência de 16 seções, com títulos-padrão, numeração e sequência definidos. O Anexo A detalha o conteúdo esperado e estabelece requisitos gerais de apresentação, preenchimento, identificação do produto, paginação, versão, idioma e legibilidade.

O PDF da norma é a referência de origem, mas não será consultado diretamente a cada requisição da API. Os requisitos autorizados devem ser transformados em regras estruturadas e versionadas, com:

- identificador estável;
- versão do conjunto de regras;
- referência ao item aplicável da norma;
- critério objetivo de avaliação;
- evidência necessária;
- resultados possíveis;
- justificativa-base;
- indicação de revisão humana quando a decisão não puder ser automática.

A ordem de autoridade adotada pelo projeto é:

1. fonte normativa autorizada em `arquivos fds/regras/`;
2. conjunto de regras versionado derivado da fonte normativa e tecnicamente revisado;
3. documentos de exemplo usados para comprovar o comportamento esperado.

Os exemplos não definem, isoladamente, o que está certo ou errado. Eles exercitam as regras derivadas da norma e fornecem casos positivos, negativos, legados e variantes.

## Inventário dos documentos de exemplo

Todos os 11 PDFs analisados estão sem criptografia, abaixo de 50 MiB, possuem no máximo 29 páginas e apresentam camada de texto utilizável. Nenhum deles exige OCR para a primeira estratégia de extração.

Na Fase 9, o corpus continuou como regressão da extração nativa e foi complementado por um caso sintético determinístico, sem dados reais adicionais, contendo páginas rasterizadas normal, inclinada e rotacionada. Esse caso valida OCR local em memória, confiança mínima e descarte de imagens intermediárias.

### Aradur 2965

- Arquivo: `Aradur 2965_260910_084439.PDF`.
- 29 páginas.
- FDS versão 3.0, revisão de 14/04/2025.
- As 16 seções foram localizadas em ordem crescente.
- Os títulos principais são muito próximos dos títulos-padrão atuais.
- Possui conteúdo toxicológico e ecológico extenso.
- Papel esperado: caso positivo extenso para detecção, delimitação de seções, paginação e volume de texto.

### Desengordurante Nob Lux

- Arquivo: `DESENGORDURANTE NOB LUX (Português-BR)_260910_084321.PDF`.
- 16 páginas.
- FDS versão 1, revisão de 29/09/2025.
- As 16 seções foram localizadas em ordem crescente.
- Contém diversos subtítulos numerados, como `1.1`, `2.1` e `2.2`.
- Papel esperado: comprovar que subtítulos e números encontrados no conteúdo não sejam confundidos com títulos de seções principais.

### MIDA SAN 328 EC

- Arquivo: `FDS - MIDA SAN 328 EC_rev0226_260910_084400.PDF`.
- 15 páginas.
- FDS versão 1.0, emissão de 11/02/2026.
- As 16 seções estão presentes e em sequência.
- Usa variantes de português europeu, como `SECÇÃO`, `componentes`, `fugas acidentais`, `manuseamento`, `controlo` e `eliminação`.
- Papel esperado: testar a separação entre detecção tolerante de uma seção e avaliação estrita do título-padrão brasileiro.

### Procytrat FA 10

- Arquivo: `FDS Procytrat FA10  rev 01-2025_260910_084226.PDF`.
- 10 páginas.
- Revisão 001-2025, data de 04/02/2025.
- As 16 seções estão presentes e em sequência.
- Usa numeração de `1.0` a `16.0` e apresenta variações nos títulos.
- Papel esperado: caso principal para a regra sobre numeração alternativa e preservação do texto original como evidência.

### Procyclean 520

- Arquivo: `FDS_Procyclean 520 rev 001-25_260910_084212.PDF`.
- 11 páginas.
- Revisão 001-2025, data de 04/02/2025.
- As 16 seções estão presentes e em sequência.
- Usa numeração de `1.0` a `16.0`.
- Contém classificação ambiental e indicação distinta para transporte.
- Papel esperado: testar numeração alternativa e, em fase posterior, consistência entre perigo e transporte.

### Procyfloc 500

- Arquivo: `FDS_Procyfloc 500 rev01 2025_260910_084238.PDF`.
- 10 páginas.
- Revisão 001-2025, data de 04/02/2025.
- As 16 seções estão presentes e em sequência.
- Usa numeração de `1.0` a `16.0`.
- O documento diferencia classificação ambiental e condição de transporte.
- Papel esperado: testar estrutura alternativa e regras futuras de consistência.

### Ácido sulfúrico técnico 98%

- Arquivo: `FDS-002-ACIDO-SULFURICO-TECNICO-98__260910_084347.PDF`.
- 9 páginas.
- Revisão 20, data de 09/10/2023.
- As 16 seções estão claramente delimitadas e em sequência.
- Apresenta pictogramas, frases de perigo, composição e dados de transporte de uma substância corrosiva.
- Papel esperado: caso positivo compacto para FDS de substância perigosa.

### Ácido clorídrico

- Arquivo: `FISPQ ÁCIDO CLORÍDRICO_260910_084308.PDF`.
- 4 páginas.
- FISPQ com revisão de abril de 2009.
- Usa o nome antigo `Ficha de Informações de Segurança de Produtos Químicos`.
- A seção 2 contém composição e a seção 3 contém identificação de perigos, invertendo a sequência atual esperada.
- O conteúdo é consideravelmente mais resumido do que nos documentos atuais.
- Papel esperado: caso negativo real para ordem, títulos, nomenclatura antiga e possível insuficiência de conteúdo.

### Pretinho Nob Lux

- Arquivo: `FISPQ PRETINHO - Nob Lux - PDF_260910_084255.PDF`.
- 9 páginas.
- FISPQ com última revisão em 17/12/2018.
- As 16 seções foram identificadas em sequência.
- Usa nomenclatura e títulos anteriores à edição de 2023.
- Declara o produto como não perigoso, embora apresente orientações de segurança.
- Papel esperado: documento legado estruturalmente reconhecível, útil para não confundir detecção com conformidade normativa atual.

### Esmalte Impala Bailarina Cremoso Na Ponta do Pé

- Arquivo: `Segue em anexo a FSD do esmalte cremoso Na Ponta d_260910_084413.PDF`.
- 11 páginas.
- FDS versão 00, data de 13/01/2025.
- As 16 seções estão presentes e em sequência.
- É uma mistura com múltiplos ingredientes e classes de perigo.
- Papel esperado: caso positivo para estrutura e caso futuro para consistência entre composição, inflamabilidade, perigos e transporte.

### Xileno

- Arquivo: `XILENO - 58030012_58030013 - ONU3295 - RGCP-BRA-20_260910_084426.PDF`.
- 10 páginas.
- FDS versão 01, data de 16/10/2023.
- As 16 seções estão presentes e em sequência.
- Apresenta várias classificações de perigo e informações de transporte.
- Papel esperado: caso positivo para substância inflamável e perigosa, além de regras futuras de conteúdo e consistência.

## Classes de teste representadas

O corpus atual fornece quatro grupos principais:

1. FDS atuais com 16 seções e títulos próximos do padrão: Aradur, Desengordurante, Ácido sulfúrico, Esmalte e Xileno.
2. FDS com numeração alternativa `n.0`: Procytrat, Procyclean e Procyfloc.
3. FDS com títulos e vocabulário regionalmente diferentes: MIDA SAN.
4. FISPQ legadas: Pretinho Nob Lux e Ácido clorídrico, sendo a segunda um caso negativo de ordem.

Esse conjunto cobre substâncias, misturas, produtos de baixa e alta periculosidade, documentos compactos e extensos e diferentes estilos de diagramação.

## Resultados estruturais preliminares

Os resultados abaixo são observações para orientar testes. Eles não constituem validação regulatória definitiva:

- dez documentos apresentam as 16 seções em ordem detectável;
- a FISPQ de ácido clorídrico contém 16 seções, mas troca a posição e o significado das seções 2 e 3 em relação ao padrão atual;
- três documentos da Procytek usam números terminados em `.0`;
- o MIDA SAN usa títulos em português europeu que são semanticamente reconhecíveis, mas divergem dos títulos-padrão brasileiros;
- as FISPQ antigas devem ser reconhecidas como documentos legados, sem serem automaticamente classificadas como conformes à edição de 2023;
- todos os exemplos reais possuem texto extraível; os cenários escaneado, protegido, corrompido, acima do limite e sem camada de texto são cobertos por documentos sintéticos determinísticos nos testes.

## Resultado da extração na Fase 4

Em 14/09/2026, os 11 documentos de exemplo foram processados pelo extrator da API. Todas as páginas apresentaram camada de texto útil, nenhum erro por página foi registrado e todos os documentos receberam qualidade `boa`. O menor volume observado foi de 383 caracteres normalizados em uma página, usado como evidência para definir o limiar inicial de 100 caracteres por página útil.

Essa medição valida a primeira estratégia para PDFs digitais do corpus. Ela não comprova fidelidade visual de tabelas complexas nem cobertura de PDFs escaneados; esses casos permanecem destinados à avaliação de coordenadas nas fases estruturais e ao OCR na Fase 9.

## Resultado da identificação estrutural na Fase 5

Em 14/09/2026, o analisador identificou as 16 seções em todos os 11 documentos. Os dez documentos estruturalmente sequenciais foram reconhecidos em ordem, incluindo a numeração `n.0` da Procytek e as variantes em português europeu do MIDA SAN.

Na FISPQ de ácido clorídrico, o título de composição impresso como seção 2 foi reconhecido semanticamente como seção 3, e o título de perigos impresso como seção 3 foi reconhecido como seção 2. O resultado registra as 16 seções, ordem estrutural incompatível e duas divergências entre o número impresso e o significado do título. Isso comprova que o detector não considera apenas a sequência visual dos números.

Cada ocorrência preserva o título e a numeração encontrados, as páginas inicial e final e o conteúdo delimitado somente em memória. Casos artificiais cobrem seções ausentes, duplicadas, desordenadas, vazias, subtítulos e menções no corpo que não podem ser confundidas com cabeçalhos.

## Resultado das regras estruturais na Fase 6

O conjunto `abnt-nbr-14725-2023-mvp.1` executou as sete regras sobre os 11 documentos:

- Aradur, Desengordurante Nob Lux, Ácido sulfúrico, Esmalte Impala e Xileno retornaram as sete regras como `conforme`;
- MIDA SAN retornou `atencao` em `FDS-EST-005` pelas variantes de título;
- Procytrat, Procyclean e Procyfloc retornaram `atencao` em `FDS-EST-004` pela numeração `n.0` e em `FDS-EST-005` pelas variantes de título;
- Pretinho Nob Lux retornou `atencao` em `FDS-EST-005` por títulos legados;
- Ácido clorídrico retornou `nao_conforme` em `FDS-EST-003` pela ordem semântica, além de `atencao` em `FDS-EST-004` e `FDS-EST-005`.

Esses resultados são estruturais e não certificam conteúdo químico ou conformidade integral da FDS.

## Resultado da resposta completa na Fase 7

Os resultados da Fase 6 passaram a ser apresentados como parecer estrutural efêmero. Cada resposta contém a versão do conjunto, status geral, contagem por status, seções detectadas e sete achados explicáveis. Cada achado associa a conclusão à descrição persistida da regra, à referência normativa, à justificativa e aos cabeçalhos usados como evidência por página.

No corpus, os cinco documentos com todas as regras conformes recebem status geral `conforme`; documentos com variantes recebem `atencao`; e a FISPQ de ácido clorídrico recebe `nao_conforme`. Os resultados continuam limitados à estrutura e não representam certificação química ou regulatória integral.

## Linha de base de conteúdo da Fase 8

A versão concluída `abnt-nbr-14725-2023-mvp.6` identifica tópicos mínimos nas 16 seções, diferencia declarações não disponíveis, verifica referências explícitas e detalha rotulagem GHS, primeiros socorros, EPIs e transporte. Também valida os códigos H/P e suas redações normativas, proíbe códigos textuais de pictogramas e cruza classificação, declaração de não periculosidade, vias de exposição, composição e transporte. A ausência de rótulo reconhecido recebe `nao_identificado` e eleva a regra a `atencao`; relações químicas sem evidência suficiente são encaminhadas a `revisao_humana`.

No Desengordurante Nob Lux, a versão `mvp.6` retorna 39 achados: 35 conformes e quatro em atenção, sem não conformidade, revisão humana ou falha de avaliação. As regras cruzadas validam referências internas, códigos H/P, classes de perigo, declaração de periculosidade, primeiros socorros, composição e transporte. As divergências fixas encontradas em frases P permanecem em atenção para conferência. O resultado foi reproduzido no endpoint real com PostgreSQL e Docker e está congelado como regressão técnica, sem constituir aprovação profissional do documento.

## Uso durante as fases do projeto

- Fase 3: validar upload, assinatura PDF, tamanho, criptografia e retenção zero.
- Fase 4: medir qualidade da extração e rastreabilidade por página.
- Fase 5: localizar, ordenar e delimitar as 16 seções.
- Fase 6: executar regras versionadas derivadas da norma.
- Fase 7: gerar respostas completas e explicáveis, concluída.
- Fase 8: informações mínimas e consistências objetivas concluídas na versão `mvp.6`.
- Fase 9: concluída com PDFs sintéticos escaneados, inclinados e rotacionados, além dos casos negativos de leitura.

Cada arquivo deverá possuir um resultado esperado versionado antes de ser usado como teste de regressão. Mudanças nesses resultados exigirão justificativa e revisão.

## Limites da análise realizada

A inspeção atual confirmou estrutura, texto extraível, paginação, títulos e características gerais. Ela não certifica que os dados químicos, toxicológicos, ambientais ou de transporte estejam corretos. Conclusões dessa natureza dependem da transformação controlada da norma em regras e, quando necessário, da revisão de profissional qualificado.

## Licença, privacidade e versionamento

O exemplar da ABNT NBR 14725:2023 apresenta indicação de uso exclusivo/licenciado. Antes de publicar, redistribuir, indexar ou enviar o documento a serviços externos, deve ser confirmada a autorização aplicável.

Os PDFs estão atualmente dentro do repositório e versionados no Git. Portanto:

- o repositório não deve ser tornado público enquanto a autorização de distribuição não estiver confirmada;
- a norma não deve ser enviada integralmente a provedores externos de IA;
- trechos protegidos não devem ser copiados para documentação pública ou respostas da API sem autorização;
- deve ser decidida uma política de armazenamento para o corpus de desenvolvimento, separada da política de uploads de produção;
- documentos de exemplo que contenham dados confidenciais devem ser anonimizados ou mantidos em armazenamento privado.
