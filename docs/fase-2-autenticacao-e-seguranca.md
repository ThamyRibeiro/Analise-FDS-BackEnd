# Fase 2 — Cadastro e login

## Estado

`concluida`

Implementação iniciada e concluída em 10/09/2026. Cadastro, login, persistência assíncrona, migração inicial, Argon2id, JWT RS256, cookie HttpOnly, CORS e limitação básica de tentativas foram implementados. Os 33 testes automatizados usam banco SQLite isolado, atingem 100% de cobertura e estão aprovados; lint e tipagem também passaram sem erros.

A validação final foi executada em PostgreSQL 17 real pelo Docker Compose. A migração `20260910_0001` foi aplicada, identificada como `head` e o Alembic confirmou que não existem operações de atualização pendentes. A API e o banco permaneceram saudáveis, o cadastro retornou `201`, o login retornou `200`, o usuário persistido foi recuperado corretamente e a senha foi confirmada apenas como hash. O cookie foi emitido com `HttpOnly`, `SameSite=lax` e validade de 7 dias. A conta criada para o teste foi removida ao final.

A imagem da API passou a incluir `alembic.ini` e o diretório de migrações, permitindo aplicar e verificar o esquema dentro da mesma rede usada no ambiente com containers.

Após a revisão final no editor, os aliases usados nas dependências FastAPI foram declarados explicitamente como tipos. As supressões genéricas `type: ignore` dos handlers e o `noqa` da configuração de migração foram eliminados. A revisão foi confirmada novamente por Ruff, mypy e pelos 34 testes automatizados, mantendo 100% de cobertura.

Esta fase bloqueia o recebimento de PDFs. Neste primeiro escopo foram implementados cadastro, login, emissão do token, listagem autenticada de usuários e os controles básicos necessários para proteger as futuras rotas de negócio.

## Escopo desta fase

- cadastrar usuário com e-mail e senha;
- autenticar usuário;
- listar os usuários cadastrados após autenticação;
- entregar um token JWT válido por 7 dias;
- proteger todas as rotas de negócio;
- proteger cadastro e login contra abuso;
- manter contratos compatíveis com Next.js e TypeScript.

Na entrega original desta fase não havia consulta do usuário atual ou logout. Para integração com o
frontend de produção, foram acrescentados posteriormente `GET /api/v1/auth/me` e
`POST /api/v1/auth/logout`. Troca de senha, recuperação de senha, papéis administrativos e refresh
token continuam fora do escopo. Quando o JWT vencer, o usuário deverá realizar login novamente.

## Persistência

O PostgreSQL armazenará:

- usuários;
- hash das senhas;
- estado ativo ou desativado dos usuários;
- regras versionadas da ABNT nas fases posteriores.

Não serão criadas tabelas de refresh token, sessões ou eventos de troca de senha. O banco também não armazenará PDFs, texto extraído, resultados ou histórico de análises.

## Senhas

- comprimento entre 3 e 128 caracteres, conforme decisão do responsável pelo produto;
- liberdade para utilizar quaisquer caracteres aceitos pelo sistema;
- hash obrigatório com Argon2id por meio de `pwdlib[argon2]`;
- senha nunca armazenada em texto puro nem criptografada de forma reversível;
- nenhuma exigência artificial de maiúscula, número ou símbolo;
- hash nunca retornado pela API nem enviado ao frontend;
- comparação feita exclusivamente pelo backend.

O frontend envia a senha original somente em cadastro e login. Em produção, esse tráfego será obrigatoriamente protegido por HTTPS.

## Token JWT

- validade fixa de 7 dias;
- sem renovação e sem refresh token;
- assinado com chave assimétrica e algoritmo `RS256`;
- algoritmos permitidos fixados no backend;
- armazenado pelo navegador em cookie `HttpOnly`;
- cookie `Secure` será obrigatório em produção;
- o frontend não salva o JWT em `localStorage` ou `sessionStorage`;
- ao expirar, a API retorna `401` e o usuário faz login novamente.

Claims obrigatórias:

- `sub`: UUID do usuário;
- `jti`: identificador único do JWT;
- `iss`: emissor esperado;
- `aud`: público esperado;
- `iat`: data de emissão;
- `nbf`: início da validade;
- `exp`: expiração;

O JWT não conterá senha, nome, conteúdo de documentos ou outros dados desnecessários. Seu conteúdo é assinado, mas não é secreto.

## Uso no navegador

No login, a API grava o JWT em cookie `HttpOnly`. O navegador envia esse cookie automaticamente nas chamadas feitas pelo frontend Next.js com `credentials: "include"`.

Isso permite que o login continue funcionando após atualizar a página sem expor o JWT ao JavaScript. Como a autenticação utiliza cookie, as futuras rotas que alterarem dados validarão a origem da requisição e terão proteção contra CSRF.

O endpoint de logout expira o cookie no navegador e responde `204` sem corpo. Como o projeto não mantém
sessões ou lista de revogação, ele não invalida no servidor uma cópia do JWT obtida fora do cookie. Um
usuário desativado no banco não poderá continuar usando a API mesmo com um JWT ainda dentro da validade.

## Modelo inicial de usuário

### `users`

- `id`: UUID, chave primária;
- `email`: normalizado e único;
- `password_hash`: hash Argon2id;
- `status`: `active` ou `disabled`;
- `created_at`;
- `updated_at`.

## Endpoints desta fase

### Públicos, com proteção contra abuso

- `POST /api/v1/auth/register`: cria uma conta ativa com e-mail e senha;
- `POST /api/v1/auth/login`: valida as credenciais e grava o JWT no cookie;
- `GET /api/v1/health`: verifica a disponibilidade sem revelar detalhes internos.

### Protegidos pelo JWT

- `GET /api/v1/auth/users`: lista somente o `id` e o `email` dos usuários cadastrados;
- `POST /api/v1/analyses`: representa as futuras rotas de análise, que serão implementadas após esta fase e exigirão autenticação válida.

## Proteções obrigatórias

- login inválido retorna mensagem genérica;
- registro não revela detalhes desnecessários de uma conta existente;
- e-mails são normalizados e possuem restrição única no banco;
- rate limiting configurável para cadastro e login;
- bloqueio progressivo contra força bruta, sem bloqueio permanente causado por terceiros;
- validação de assinatura, algoritmo, emissor, público e expiração do JWT;
- consulta do estado ativo do usuário nas rotas protegidas;
- respostas `401` para autenticação ausente ou inválida;
- CORS com origens explícitas por padrão e modo global configurável para ambientes de teste;
- validação de `Origin` e proteção CSRF nas operações autenticadas quando o modo global está inativo;
- ausência de senhas, JWTs, chaves e stack traces em logs e erros;
- chaves e segredos fora do Git.

O padrão seguro permite `http://localhost:3000`. Por decisão posterior do produto, a implantação de
piloto ativa `FDS_CORS_ALLOW_ALL=true`, que aceita qualquer origem HTTP/HTTPS e reflete a origem concreta
para manter compatibilidade com cookies. Essa flag também libera a validação de origem CSRF e deve ser
tratada como uma abertura intencional e reversível.

## Arquitetura do módulo

```text
app/modules/auth/
├── router.py
├── schemas.py
├── service.py
├── models.py
├── repository.py
├── dependencies.py
├── password.py
└── tokens.py
```

Os arquivos serão criados somente quando suas responsabilidades forem implementadas.

## Dependências planejadas

- SQLAlchemy 2;
- Alembic;
- driver PostgreSQL assíncrono;
- `pwdlib[argon2]`;
- `PyJWT[crypto]`;
- biblioteca de validação de endereço de e-mail.

## Testes obrigatórios

- cadastro válido, duplicado e inválido;
- login válido e inválido;
- hash e verificação de senha;
- JWT válido, adulterado, expirado e com claims ou algoritmo inválidos;
- cookie de autenticação emitido corretamente;
- usuário inexistente ou desativado;
- rate limiting, CORS, origem e CSRF;
- nenhuma credencial em logs ou erros;
- migrações aplicadas e revertidas em banco de teste;
- futuras rotas de negócio retornando `401` sem JWT;
- consumo pelo Next.js com `credentials: "include"`;
- schemas representáveis por tipos TypeScript.

## Critério de conclusão

A fase será concluída quando:

- migrações de usuários estiverem reproduzíveis;
- endpoints de cadastro e login estiverem implementados;
- listagem de usuários rejeitar requisições sem autenticação e nunca expuser hashes;
- cadastro e login funcionarem de ponta a ponta;
- todas as rotas protegidas rejeitarem acessos indevidos;
- controles de abuso estiverem testados;
- integração Web estiver comprovada;
- testes, lint, tipagem e cobertura forem aprovados;
- nenhuma falha crítica ou alta permanecer conhecida;
- nenhuma senha, chave ou JWT aparecer no código, Git, logs ou respostas indevidas.

## Decisões confirmadas

- senha entre 3 e 128 caracteres;
- senha armazenada somente como hash Argon2id;
- login com e-mail e senha;
- JWT válido por 7 dias;
- sem refresh token;
- após a expiração, o usuário realiza login novamente;
- JWT em cookie `HttpOnly`, sem `localStorage` ou `sessionStorage`;
- todas as rotas de negócio protegidas;
- sem MFA;
- cadastro ativo sem confirmação de e-mail nesta fase;
- domínios de produção serão definidos na preparação para produção.

## Itens fora do escopo atual

- troca de senha;
- fluxo “esqueci minha senha”;
- envio de e-mail para recuperação de senha;
- escolha e configuração do serviço de e-mail;
- confirmação de endereço de e-mail;
- alteração de e-mail do usuário;
- papéis e permissões de usuário e administrador;
- política e endpoints administrativos de exclusão de usuários;
- configuração dos domínios definitivos e cookies de produção.

Esses itens não bloqueiam a publicação. Por decisão explícita do responsável, troca e recuperação de
senha e envio de e-mail não entrarão na Fase 11 nem na versão atual do produto. Uma inclusão futura
exigirá nova decisão de escopo e uma fase própria de segurança.
