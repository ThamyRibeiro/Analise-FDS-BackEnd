# Fase 0 — Matriz inicial de regras estruturais

## Estado

`concluida`

Versão planejada: `abnt-nbr-14725-2023-mvp.1`.

Esta matriz contém as primeiras regras determinísticas do MVP. A redação implementada deve ser revisada antes de ser considerada interpretação regulatória definitiva.

## Fonte e rastreabilidade normativa

A fonte de referência está em `arquivos fds/regras/` e corresponde à ABNT NBR 14725:2023. Para a análise de FDS, foram identificados como pontos principais a Seção 7, o item 7.3, a Tabela 53 e os Anexos A e B.

O PDF normativo define a origem dos critérios, mas não será usado como mecanismo de decisão em tempo de requisição. Cada requisito autorizado será transformado em uma regra estruturada e versionada. A implementação deverá registrar, no mínimo, o identificador da regra, a versão do conjunto e a referência ao item normativo utilizado.

Os PDFs em `arquivos fds/` são casos de teste. Eles não podem ser usados como única fonte para declarar conformidade. O inventário e as observações de cada exemplo estão em `docs/base-documental-fds.md`.

| ID | Requisito resumido | Tipo | Evidência | Resultado esperado |
|---|---|---|---|---|
| `FDS-EST-001` | A FDS deve apresentar as 16 seções obrigatórias | Determinística | Títulos detectados com página | Conforme se todas forem detectadas; não conforme se alguma estiver ausente; não avaliável se a extração for insuficiente |
| `FDS-EST-002` | Cada número de seção de 1 a 16 deve aparecer uma única vez como seção principal | Determinística | Número, título e página de cada seção | Conforme quando não houver número ausente ou duplicado |
| `FDS-EST-003` | As seções devem aparecer na sequência de 1 a 16 | Determinística | Ordem e página dos títulos | Conforme quando a ordem for crescente e completa |
| `FDS-EST-004` | A numeração deve corresponder à numeração padronizada | Determinística com revisão inicial | Número textual encontrado e número esperado | Não conforme apenas após validação técnica sobre variações como `1.0`; até lá, atenção |
| `FDS-EST-005` | Os títulos devem corresponder aos títulos padronizados | Determinística com normalização controlada | Título encontrado, título esperado e página | Conforme para diferenças apenas tipográficas autorizadas; atenção ou não conforme para alteração de conteúdo, conforme matriz revisada |
| `FDS-EST-006` | Cada seção deve possuir conteúdo identificável | Determinística | Limites da seção e quantidade de texto útil | Conforme quando houver conteúdo; atenção quando o conteúdo for vazio ou não puder ser delimitado |
| `FDS-EST-007` | O início e o fim de cada seção devem ser rastreáveis por página | Técnica | Página inicial, página final e confiança | Conforme quando todas forem delimitadas; não avaliável quando a extração impedir a localização |

## Títulos de referência

1. Identificação
2. Identificação de perigos
3. Composição e informações sobre os ingredientes
4. Medidas de primeiros-socorros
5. Medidas de combate a incêndio
6. Medidas de controle para derramamento ou vazamento
7. Manuseio e armazenamento
8. Controle de exposição e proteção individual
9. Propriedades físicas e químicas
10. Estabilidade e reatividade
11. Informações toxicológicas
12. Informações ecológicas
13. Considerações sobre destinação final
14. Informações sobre transporte
15. Informações sobre regulamentações
16. Outras informações

## Normalização permitida para detecção

A detecção pode ignorar diferenças que não alterem o conteúdo:

- maiúsculas e minúsculas;
- espaços repetidos;
- quebras de linha;
- diferenças de codificação de caracteres;
- sinais gráficos usados apenas como separadores entre número e título.

Detectar um título com normalização não significa automaticamente considerá-lo conforme. O sistema deve preservar o texto original para que uma regra separada avalie a conformidade do título.

## Regras ainda não autorizadas para conclusão automática

- correção química da classificação de perigo;
- coerência de códigos H e P;
- adequação da composição declarada;
- correção de dados toxicológicos ou ecológicos;
- adequação regulatória de transporte;
- suficiência técnica de medidas de emergência.

Esses casos devem aguardar fases posteriores e revisão por profissional qualificado.

## Condições para concluir esta matriz

- Confirmar a interpretação das variações de numeração, como `1.0` em vez de `1`.
- Definir quais variações de títulos são apenas tipográficas.
- Revisar cada regra com base nos itens autorizados da norma.
- Aprovar casos positivos, negativos e não avaliáveis para cada regra.

## Casos reais já identificados para evolução da matriz

- Numeração alternativa `1.0` a `16.0`: Procytrat FA 10, Procyclean 520 e Procyfloc 500.
- Títulos e vocabulário em português europeu: MIDA SAN 328 EC.
- Nomenclatura legada `FISPQ`: Pretinho Nob Lux e Ácido Clorídrico.
- Ordem incompatível com o padrão atual: Ácido Clorídrico, com composição na seção 2 e identificação de perigos na seção 3.
- Estruturas atuais próximas do padrão: Aradur 2965, Desengordurante Nob Lux, Ácido Sulfúrico Técnico 98%, Esmalte Impala e Xileno.

Esses casos deverão gerar testes separados para detecção, conformidade do título, conformidade da numeração, ordem e qualidade do conteúdo.

## Implementação inicial na Fase 6

As regras `FDS-EST-001` a `FDS-EST-007` foram implementadas no conjunto `abnt-nbr-14725-2023-mvp.1`. As definições permanentes ficam no PostgreSQL e os avaliadores determinísticos ficam no código, isolados da API e do parser de PDF.

Enquanto não houver revisão técnica definitiva das variantes, `FDS-EST-004` retorna `atencao` para numeração `n.0` ou incompatível, e `FDS-EST-005` retorna `atencao` para títulos semanticamente reconhecidos que não diferem apenas na tipografia autorizada. Nenhuma dessas variantes é promovida automaticamente a `nao_conforme`.

Atualização de 19/09/2026: na versão `mvp.7`, `FDS-EST-005` classifica como `nao_conforme` o título identificado cujo conteúdo difere do título padronizado após normalização tipográfica. Cada ocorrência informa página, título encontrado e título esperado. `FDS-EST-004` permanece em `atencao` para numeração alternativa; campos não identificados também permanecem em `atencao` quando a extração não comprova uma ausência.
