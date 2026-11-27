# Fase 12 — Piloto e lançamento

## Estado

`em_andamento` desde 15/09/2026.

A versão candidata está no ar para o piloto. A implantação técnica não conclui sozinha esta fase: a
assertividade regulatória ainda precisa ser comparada com a revisão do profissional de química e a
licença de uso da norma precisa ser esclarecida.

Em 19/09/2026 foi preparada localmente a versão `mvp.7`, ainda não publicada. Ela classifica como `nao_conforme` títulos cujo conteúdo difere do título padronizado, detalha todas as ocorrências e expõe a proporção de regras conformes. A revisão profissional do piloto segue necessária para avaliar os demais casos em `atencao` e `revisao_humana`.

## Ambiente publicado

- diretório na VM: `/home/ubuntu/Projeto-FDS`;
- URL: `https://fds.137-131-247-103.nip.io`;
- readiness: `GET /api/v1/health/ready`;
- projeto Docker exclusivo: `analise-fds`;
- API publicada apenas em `127.0.0.1:8001` e exposta pelo Nginx;
- PostgreSQL próprio, acessível somente pela rede Docker do FDS;
- certificado Let's Encrypt válido até 14/12/2026, com renovação automática;
- IA desativada e sem chamada ou custo de provedor externo;
- Swagger desativado em produção.
- CORS temporariamente aberto a qualquer origem HTTP/HTTPS para testes em localhost e previews da
  Vercel, controlado por `FDS_CORS_ALLOW_ALL=true` e registrado como configuração a restringir antes do
  lançamento definitivo.

O projeto financeiro preexistente manteve seus containers, banco, volume, rede, porta e site Nginx sem
reinicialização ou alteração. As instruções de atualização e rollback estão no `README.md`.

## Verificação da implantação

Em 15/09/2026 foram aprovados:

- readiness externa por HTTPS e conexão com o PostgreSQL;
- redirecionamento HTTP `301` para HTTPS;
- processo da API como usuário sem privilégios `uid=100`;
- ambiente `production`, cookie seguro, documentação e IA desativadas;
- cadastro `201`, login `200` e listagem autenticada `200`;
- consulta autenticada do usuário e logout com expiração do cookie, integrados ao frontend;
- Swagger em `/docs` indisponível com `404`;
- análise real do Desengordurante Nob Lux com HTTP `200`, 16 páginas, 39 achados e conjunto de regras
  `abnt-nbr-14725-2023-mvp.6`;
- remoção da conta sintética usada no teste;
- API e banco FDS saudáveis, consumindo aproximadamente 81 MiB e 34 MiB após o teste;
- VM com aproximadamente 319 MiB disponíveis depois da implantação.

## Pendências para conclusão

- selecionar FDS variadas para o piloto sem transformar o corpus em aprovação automática;
- obter a revisão independente do profissional de química para cada resultado esperado;
- medir falsos positivos, falsos negativos, atenção, revisão humana e itens não avaliáveis;
- corrigir somente divergências sustentadas por evidência e versionar qualquer mudança nas regras;
- consolidar limitações conhecidas e aviso de que a API não substitui aprovação profissional;
- esclarecer juridicamente a licença e as condições de uso da ABNT NBR 14725:2023;
- decidir o domínio definitivo do produto, caso o endereço `nip.io` seja apenas temporário;
- desativar `FDS_CORS_ALLOW_ALL` e cadastrar somente as origens definitivas antes do lançamento amplo;
- executar a aceitação final e o ensaio de rollback antes do lançamento amplo.

## Critério de conclusão

A fase somente será marcada como `concluida` quando o piloto profissional demonstrar resultados
aceitáveis, as limitações estiverem documentadas, a licença da norma estiver esclarecida e não houver
problema crítico aberto.
