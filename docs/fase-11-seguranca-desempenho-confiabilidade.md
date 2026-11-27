# Fase 11 — Segurança, desempenho e confiabilidade

## Estado

`concluida` em 15/09/2026.

A versão candidata foi preparada para uma VM com 1 GB de RAM e um núcleo. A IA permanece fora do
escopo e totalmente desativada. Por decisão explícita do responsável, troca de senha, recuperação de
senha e envio de e-mail também não fazem parte desta fase nem da versão atual.

## Limites operacionais

- um PDF por requisição, com no máximo 50 MiB e 100 páginas;
- timeout global de análise de 60 segundos e timeout OCR de 20 segundos por página;
- no máximo uma análise pesada em execução por instância;
- cinco solicitações de análise por usuário a cada 60 segundos;
- dez tentativas de cadastro ou login por IP a cada 60 segundos;
- API limitada a 384 MiB, `0.80` CPU e 128 processos/threads no Compose de produção;
- PostgreSQL limitado a 128 MiB, `0.20` CPU e 64 processos;
- um worker Uvicorn, no máximo duas conexões concorrentes, keep-alive de 5 segundos e reciclagem após
  1.000 requisições.

Os limitadores são locais à instância e foram escolhidos para o único processo previsto nessa VM. Se
o serviço passar a ter réplicas, o rate limiting deverá migrar para armazenamento compartilhado.

## Container candidato a produção

O `Dockerfile` usa build em duas etapas e executa como `app` (`uid=100`), sem privilégios. A imagem
possui healthcheck de readiness. O `compose.production.yaml` acrescenta:

- filesystem da API somente leitura e `/tmp` temporário limitado a 128 MiB;
- remoção de todas as capabilities Linux e `no-new-privileges`;
- limites de memória, CPU e PIDs;
- PostgreSQL sem porta publicada;
- API publicada somente em `127.0.0.1:FDS_HOST_PORT`, obrigatoriamente escolhida após inventariar as
  portas da VM, para proxy HTTPS local;
- migração Alembic obrigatória e bem-sucedida antes da API;
- Swagger desabilitado, cookie `Secure`, IA desabilitada e política de origem configurável.

O arquivo `production.env.example` contém apenas exemplos. Credenciais reais não devem ser
versionadas. O proxy reverso deve fornecer HTTPS, tamanho máximo de corpo coerente com 50 MiB e timeout
superior ao limite de análise.

Em uma VM compartilhada, o deploy deve usar `docker compose -p analise-fds` para criar rede, containers
e volume PostgreSQL exclusivos. Antes da primeira alteração, devem ser inventariados containers, portas,
redes, volumes, bancos e arquivos habilitados do Nginx. É proibido reutilizar, remover, reiniciar ou
alterar o banco, volume, upstream, certificado ou container de outro projeto. O Nginx deve receber um
novo arquivo de servidor, validado com `nginx -t` antes de qualquer reload gracioso.

## Segurança da aplicação

- parser PDF em modo estrito, assinatura `%PDF-`, MIME, extensão, criptografia, quantidade de páginas,
  tamanho transmitido e overhead multipart validados;
- buffer mantido em memória, zerado e fechado em sucesso, erro, timeout e cancelamento;
- OCR local e imagens intermediárias sem arquivos temporários;
- `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, política de
  permissões, `Referrer-Policy` e identificador aleatório por resposta;
- HSTS em produção;
- métricas estruturadas somente com request ID, método, rota, status e duração, sem nome ou conteúdo
  da FDS;
- erro de readiness `503` quando o PostgreSQL não aceita conexão.

## Auditoria de autenticação

- senhas somente em Argon2id;
- JWT RS256 com algoritmo fixo e claims `sub`, `jti`, `iss`, `aud`, `iat`, `nbf` e `exp` obrigatórias;
- cookie `HttpOnly`, `SameSite=lax` e obrigatoriamente `Secure` em produção;
- CORS por lista explícita e validação de `Origin` por padrão. Durante o piloto, a decisão do produto
  ativa `FDS_CORS_ALLOW_ALL=true`, liberando qualquer origem HTTP/HTTPS e a respectiva validação CSRF;
- usuário desativado perde o acesso mesmo com JWT ainda válido;
- troca do par de chaves e reinício invalidam globalmente todos os JWTs anteriores;
- login inválido não revela se a conta existe e cadastro/login possuem rate limiting.

Há logout com expiração do cookie e consulta do usuário autenticado para integração com o frontend.
Não há refresh token, troca ou recuperação de senha. A invalidação individual de JWT no servidor não é
oferecida porque não existe tabela de sessão; essa é uma decisão de escopo aceita para a versão atual.

## Medições reproduzíveis

As medições foram feitas no Docker Desktop com PostgreSQL real, uma análise por vez e IA desativada.
Elas não representam a velocidade final da VM, mas validam os limites e fornecem uma linha de base:

| Documento | Tamanho | Páginas | Resultado | Latência observada |
| --- | ---: | ---: | --- | ---: |
| Procyfloc 500 | 173.860 bytes | 10 | HTTP 200 | 614 ms |
| Aradur 2965, três execuções | 565.097 bytes | 29 | 3 × HTTP 200 | 1.340–1.593 ms; p95 1.593 ms |
| Xileno | 1.527.889 bytes | 10 | HTTP 200 | 1.176 ms |

A API consumia aproximadamente 74 MiB em repouso, 83 MiB após a série com Aradur e 87 MiB após os
três tamanhos; o PostgreSQL permaneceu entre 41 e 42 MiB. Esses valores são observações após as
execuções, não picos garantidos. O teto de 384 MiB do container é a proteção autoritativa.

Com duas requisições simultâneas do Aradur, uma retornou `200` em 1.396 ms e a segunda foi recusada com
`503` em 23 ms. Isso comprova que duas análises pesadas não ocupam memória ao mesmo tempo. O script
reproduzível está em `scripts/load_test.py` e usa credenciais somente por variáveis de ambiente.

## Dependências e verificações

A primeira auditoria detectou uma vulnerabilidade conhecida no `pytest 8.4.2`, restrito ao ambiente de
desenvolvimento. O projeto e o lockfile foram atualizados para `pytest 9.1.1`. A auditoria repetida com
`pip-audit 2.10.1` não encontrou vulnerabilidades conhecidas nas dependências instaladas; o pacote local
`fds-validator-api` é corretamente ignorado porque não está publicado no PyPI. O CI passou a repetir a
auditoria em cada push e pull request.

O envio da SBOM da imagem ao serviço externo Docker Scout não foi autorizado e, portanto, não foi
realizado. Isso não substitui a auditoria Python aprovada; antes de uma publicação pública, o ambiente de
deploy deve executar um scanner de imagem aprovado pela organização.

Validação final:

- Ruff de formatação e lint sem avisos;
- mypy sem problemas em 95 arquivos-fonte;
- 269 testes aprovados, um teste OCR condicionado ao Tesseract local ignorado e 100% de cobertura;
- Compose de produção renderizado sem erro;
- imagem reconstruída, API e PostgreSQL saudáveis;
- readiness conectada ao PostgreSQL e headers de segurança confirmados;
- processo da API confirmado como usuário `app`, sem header `Server`;
- testes reais de tamanho, repetição e concorrência aprovados;
- conta sintética usada na carga removida após o teste.

## Conclusão

Os controles mensuráveis da Fase 11 foram atendidos e não há falha crítica conhecida. O serviço está
pronto para avançar à Fase 12, onde o piloto deverá validar resultados regulatórios com o profissional de
química, domínio HTTPS definitivo, comportamento na VM real e requisitos jurídicos da norma.
