# FDS Validator API

## Como rodar localmente

Instale as dependências:

```powershell
uv sync --dev --locked
```

O `.env` de desenvolvimento não é versionado. Se ele não estiver presente, recrie-o a partir do
exemplo e mantenha somente valores locais nele:

```powershell
Copy-Item .env.example .env
```

Inicie o PostgreSQL:

```powershell
docker compose up -d db
```

Gere as chaves locais do JWT. A pasta `secrets/`, incluindo a chave privada, não é versionada:

```powershell
uv run python scripts/generate_jwt_keys.py
```

Aplique as migrações:

```powershell
uv run alembic upgrade head
```

Inicie a API:

```powershell
uv run uvicorn app.main:app --reload
```

A API estará disponível em:

```text
http://127.0.0.1:8000
```

Documentação Swagger:

```text
http://127.0.0.1:8000/docs
```

Endpoint de verificação:

```text
http://127.0.0.1:8000/api/v1/health
http://127.0.0.1:8000/api/v1/health/ready  # também verifica o PostgreSQL
```

Endpoints da Fase 2:

```text
POST http://127.0.0.1:8000/api/v1/auth/register
POST http://127.0.0.1:8000/api/v1/auth/login
GET  http://127.0.0.1:8000/api/v1/auth/me     # exige o cookie JWT do login
POST http://127.0.0.1:8000/api/v1/auth/logout # expira o cookie; resposta 204
GET  http://127.0.0.1:8000/api/v1/auth/users  # exige o cookie JWT do login
```

Endpoint de análise:

```text
POST http://127.0.0.1:8000/api/v1/analyses
```

A análise ativa é integralmente determinística. A assistência por IA está desabilitada e sem chave de
provedor; portanto, o envio de uma FDS não realiza chamadas externas nem gera custo de IA. A fundação
experimental foi preservada atrás de uma configuração inativa para futura retomada patrocinada pelo
cliente.

O upload aceita um único PDF de até 50 MiB e 100 páginas. A API valida, extrai, identifica as 16 seções e executa sete regras estruturais, 16 regras de conteúdo, cinco regras detalhadas e 11 regras de consistência. Em PDFs digitalizados, somente as páginas sem texto confiável passam por OCR local em memória; a resposta informa uso e confiança, e baixa confiança impede conclusões definitivas. O motor valida códigos e redações de frases H/P, proíbe códigos de pictogramas GHS e cruza classificação, rotulagem, composição, primeiros socorros e transporte. O parecer inclui status geral, resumo, achados, campos e evidências por página. O contrato também expõe `ai_assistance`, sempre desativado no escopo atual. Documento, imagens intermediárias e resultados existem somente durante a requisição; apenas o catálogo permanente de regras fica no PostgreSQL.

O resumo informa `conformity_percent = 100 × conforme / total`, arredondado a uma casa decimal. É a proporção de regras conformes, não uma nota de aprovação da FDS. A versão local `mvp.7` classifica como `nao_conforme` títulos com diferença de conteúdo confirmada e detalha página, título encontrado e título esperado em cada ocorrência. A versão publicada muda somente após implantação e migração.

Cada achado informa o problema, a correção sugerida, o conteúdo encontrado, o conteúdo esperado e a
referência ABNT. Quando o trecho é localizável, a resposta inclui coordenadas normalizadas para
destacá-lo na página. `POST /api/v1/analyses/review-pdf` recebe a mesma FDS e devolve uma nova cópia
em memória com os trechos destacados em amarelo e um relatório de revisão anexado ao final.

## Candidato de produção

O perfil de produção foi dimensionado para uma VM com 1 GB de RAM e um núcleo. Copie
`production.env.example` para um arquivo local seguro, substitua senha, URL do banco e origem do
frontend e execute:

```powershell
docker compose -p analise-fds --env-file production.env -f compose.production.yaml up -d --build
```

Esse perfil executa uma análise pesada por vez, limita API e PostgreSQL a 512 MiB no total, aplica as
migrações antes de iniciar, usa cookie `Secure`, desabilita Swagger e IA, publica a API somente em
`127.0.0.1:FDS_HOST_PORT` para uso atrás de proxy HTTPS local e executa o processo como usuário sem
privilégios. O nome `analise-fds` isola containers, rede e volume de outros projetos Docker na mesma VM.
A porta deve ser escolhida somente após verificar as portas já ocupadas. Troca e recuperação de senha
não fazem parte do produto atual.

A implantação atual usa `FDS_CORS_ALLOW_ALL=true` para aceitar frontends HTTP/HTTPS em localhost,
previews e produção. Como a autenticação usa cookies, a resposta reflete a origem recebida em vez de
enviar literalmente `Access-Control-Allow-Origin: *`, combinação que navegadores recusam quando há
credenciais. Essa abertura também amplia o risco de CSRF e deve ser desativada quando os domínios
definitivos forem conhecidos.

### Atualizar a API na VM

Na VM Oracle atual, o projeto fica em `/home/ubuntu/Projeto-FDS`, usa o nome Docker `analise-fds`, a
porta local `8001` e o domínio `fds.137-131-247-103.nip.io`. O arquivo `production.env` e a pasta
`secrets/` nunca devem ser substituídos pelo pacote de código.

A API publicada responde em:

```text
https://fds.137-131-247-103.nip.io
https://fds.137-131-247-103.nip.io/api/v1/health/ready
```

No PowerShell da máquina de desenvolvimento, gere um pacote sem ambientes, segredos, PDFs ou arquivos
de execução e envie-o com a chave SSH mantida fora do repositório:

```powershell
Set-Location C:\Users\kaiqu\Documents\Analise-FDS-BackEnd
$pacote = Join-Path $env:TEMP "Projeto-FDS-update.tar.gz"
tar -czf $pacote --exclude=.git --exclude=.venv --exclude=.env --exclude=production.env --exclude=secrets --exclude="arquivos fds" --exclude=uploads --exclude=storage --exclude=reports --exclude=tmp --exclude=__pycache__ .
pscp -i C:\Users\kaiqu\Documents\senha-vm.ppk -P 22 $pacote ubuntu@137.131.247.103:/home/ubuntu/Projeto-FDS/update.tar.gz
```

Antes de atualizar, confira os recursos existentes e preserve o projeto financeiro:

```bash
sudo docker ps
sudo ss -ltnp
cd /home/ubuntu/Projeto-FDS
sudo docker compose -p analise-fds --env-file production.env -f compose.production.yaml ps
```

Crie uma imagem de rollback, extraia o pacote novo sem configurações sensíveis, valide e atualize apenas
os containers do FDS:

```bash
cd /home/ubuntu/Projeto-FDS
sudo docker image tag analise-fds-api:latest "analise-fds-api:rollback-$(date +%Y%m%d-%H%M%S)"
tar -xzf update.tar.gz
sudo docker compose -p analise-fds --env-file production.env -f compose.production.yaml config --quiet
sudo docker compose -p analise-fds --env-file production.env -f compose.production.yaml up -d --build
curl --fail http://127.0.0.1:8001/api/v1/health/ready
sudo docker compose -p analise-fds --env-file production.env -f compose.production.yaml ps
```

Depois, valide o Nginx sem reiniciar containers de outros projetos:

```bash
sudo nginx -t
curl --fail https://fds.137-131-247-103.nip.io/api/v1/health/ready
```

Se a atualização falhar, consulte somente os logs do FDS e recoloque a última imagem de rollback como
`analise-fds-api:latest` antes de executar novamente o `up -d`, sem usar `down -v`:

```bash
sudo docker compose -p analise-fds --env-file production.env -f compose.production.yaml logs --tail=200 api migrate
sudo docker image tag analise-fds-api:rollback-AAAAMMDD-HHMMSS analise-fds-api:latest
sudo docker compose -p analise-fds --env-file production.env -f compose.production.yaml up -d --no-build
```

Nunca execute `docker compose down` sem `-p analise-fds`, nunca use `down -v` e nunca altere
`app_financeiro_api`, `app_financeiro_db`, `app-financeiro_pgdata` ou o site Nginx `app-financeiro`.

## Documentação do projeto

- Roadmap: `docs/fases-de-desenvolvimento.md`.
- Base documental de FDS e fonte normativa: `docs/base-documental-fds.md`.
- Matriz inicial de regras: `docs/fase-0-matriz-regras.md`.
- Fase atual: `docs/fase-12-piloto-e-lancamento.md`.
- Política de versionamento: `docs/politica-versionamento-arquivos.md`.

Para encerrar, pressione `Ctrl+C` no terminal.
