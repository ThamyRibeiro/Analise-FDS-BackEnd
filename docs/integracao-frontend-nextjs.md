# Integração obrigatória com Next.js e TypeScript

## Decisão permanente do projeto

O consumidor oficial da API será um frontend Web desenvolvido com Next.js e TypeScript.

Toda funcionalidade do backend deve ser projetada para uso real pelo navegador. Swagger é uma ferramenta de documentação e teste, mas não é o consumidor final e não prova sozinho que uma fase é compatível com o frontend.

## Regras obrigatórias

- APIs públicas usam JSON, exceto upload de PDF em `multipart/form-data`.
- Campos e erros possuem nomes estáveis e documentados no OpenAPI.
- Datas usam ISO 8601 em UTC.
- Códigos HTTP distinguem sucesso, validação, autenticação, autorização e falha interna.
- CORS permite somente origens configuradas.
- Cookies usados pela autenticação devem funcionar com `fetch` e políticas modernas de navegador.
- Nenhuma resposta expõe hash de senha, JWT, token de recuperação ou detalhes internos.
- Contratos devem ser representáveis por tipos TypeScript.
- Mudança incompatível exige nova versão de API ou migração documentada.

## Fluxo de senha

O frontend nunca calcula hash.

```text
Next.js recebe a senha no formulário
        ↓ HTTPS
FastAPI recebe a senha
        ↓
Argon2id gera ou verifica o hash
        ↓
PostgreSQL armazena somente o hash
```

No cadastro e login, o frontend envia:

```json
{
  "email": "usuario@exemplo.com",
  "password": "senha-do-usuario"
}
```

O backend nunca devolve `password` ou `password_hash`.

Nesta fase, o cadastro cria a conta ativa imediatamente. Confirmação de endereço, recuperação de senha por e-mail e serviço de envio de e-mail foram adiados e não bloqueiam a autenticação inicial.

## Fluxo do token JWT

No login, a API:

1. valida e-mail e senha;
2. cria um JWT válido por 7 dias;
3. grava o JWT em cookie HttpOnly;
4. devolve os dados seguros do usuário.

Resposta planejada:

```json
{
  "expires_in": 604800,
  "user": {
    "id": "uuid",
    "email": "usuario@exemplo.com"
  }
}
```

O frontend não lê nem armazena o JWT. O navegador enviará o cookie nas rotas protegidas com:

```typescript
credentials: "include"
```

A listagem de usuários usa `GET /api/v1/auth/users`, exige esse cookie e retorna somente `id` e `email`. Uma chamada sem cookie válido recebe `401`.

## Expiração, restauração da sessão e logout

O JWT vale 7 dias e não existe refresh token. O cookie persiste após recarregar a página. Quando o JWT expirar, a API responderá `401` e o frontend direcionará o usuário para o login.

O frontend restaura os dados seguros do usuário com:

```text
GET /api/v1/auth/me
```

Esse endpoint exige o cookie válido e retorna `id` e `email`. Cookie ausente, expirado, inválido ou de
usuário desativado resulta em `401 INVALID_AUTHENTICATION`.

## Login no navegador

Chamadas autenticadas e a chamada de login que recebe o cookie devem usar:

```typescript
credentials: "include"
```

O logout é feito por:

```text
POST /api/v1/auth/logout
```

A resposta é `204` sem corpo e expira o cookie `fds_access_token`. O endpoint é idempotente: também
responde `204` se o cookie estiver ausente ou já tiver expirado. Como não existe tabela de sessões nem
lista de revogação, o logout remove a credencial do navegador, mas não cria invalidação individual do
JWT no servidor. Troca e recuperação de senha continuam fora do escopo.

## CORS

Origem inicial de desenvolvimento:

```text
http://localhost:3000
```

A API deverá:

- permitir somente origens configuradas;
- permitir `Content-Type` e os headers estritamente necessários;
- aceitar credenciais para os endpoints com cookie;
- responder corretamente a preflight `OPTIONS`;
- rejeitar origens não autorizadas.

Não será usado `*` junto com credenciais.

Temporariamente, a implantação aceita qualquer origem HTTP/HTTPS com
`FDS_CORS_ALLOW_ALL=true`, incluindo localhost em qualquer porta e previews da Vercel. O middleware
reflete a origem concreta no header, pois navegadores não aceitam o valor literal `*` junto de cookies.
Nesse modo, a validação de origem CSRF também fica aberta para origens HTTP/HTTPS; a flag deverá voltar
a `false` e a lista explícita deverá ser restaurada quando os domínios definitivos forem conhecidos.

## Upload de PDF

O Next.js envia a FDS diretamente em `FormData`. O arquivo deve ser PDF, ter no máximo 50 MiB e 100 páginas:

```typescript
const formData = new FormData();
formData.append("file", file);

const response = await fetch(`${apiUrl}/api/v1/analyses`, {
  method: "POST",
  credentials: "include",
  body: formData,
});

if (!response.ok) {
  const failure: ApiError = await response.json();
  throw new Error(failure.error.code);
}

const result: AnalysisResponse = await response.json();
```

O frontend não deve definir manualmente o header `Content-Type` do `FormData`; o navegador adiciona o boundary correto.

Contrato completo da Fase 7:

```typescript
type RuleStatus =
  | "conforme"
  | "nao_conforme"
  | "atencao"
  | "revisao_humana"
  | "nao_avaliavel";

type RuleFieldStatus =
  | "presente"
  | "vazio"
  | "nao_aplicavel"
  | "nao_disponivel"
  | "ausente"
  | "nao_identificado";

type AnalysisResponse = {
  api_version: "v1";
  rule_set_version: string;
  overall_status: RuleStatus;
  summary: {
    total: number;
    conformity_percent: number;
    conforme: number;
    nao_conforme: number;
    atencao: number;
    revisao_humana: number;
    nao_avaliavel: number;
  };
  document: {
    size_bytes: number;
    page_count: number;
    text_extraction_quality: "boa" | "parcial" | "insuficiente";
    text_page_count: number;
    empty_page_count: number;
    failed_page_count: number;
    ocr_attempted_page_count: number;
    ocr_page_count: number;
    low_confidence_ocr_page_count: number;
    ocr_average_confidence: number | null;
  };
  sections: Array<{
    number: number;
    displayed_number: string;
    title: string;
    start_page: number;
    end_page: number;
    numbering_matches: boolean;
  }>;
  findings: Array<{
    rule_id: string;
    status: RuleStatus;
    section_number: number | null;
    requirement: string;
    normative_reference: string;
    message: string;
    correction: string | null;
    evidence: Array<{
      page: number;
      text: string;
      source_text: string;
      found: string;
      expected: string | null;
      correction: string | null;
      bounding_box: [number, number, number, number] | null;
    }>;
    fields: Array<{
      field_id: string;
      label: string;
      status: RuleFieldStatus;
      page: number | null;
      evidence: string | null;
      correction: string | null;
      bounding_box: [number, number, number, number] | null;
    }>;
    confidence: number | null;
  }>;
  warnings: Array<{
    code: string;
    message: string;
    pages: number[];
  }>;
  ai_assistance: {
    enabled: boolean;
    attempted: number;
    accepted: number;
    estimated_cost_usd: number | null;
    assessments: Array<{
      rule_id: string;
      suggested_status: RuleStatus;
      justification: string;
      evidence: Array<{
        page: number;
        text: string;
        source_text: string;
        found: string;
        expected: null;
        correction: null;
        bounding_box: null;
      }>;
      confidence: number;
      provider: string;
      model: string;
      duration_ms: number;
      input_tokens: number | null;
      output_tokens: number | null;
      estimated_cost_usd: number | null;
    }>;
    rejections: Array<{
      rule_id: string;
      duration_ms: number;
      code:
        | "missing_evidence"
        | "provider_failure"
        | "invalid_rule"
        | "invalid_status"
        | "invalid_evidence"
        | "invalid_justification"
        | "low_confidence";
    }>;
  };
};
```

Esta versão substitui o contrato temporário da Fase 6: `status`, `structure` e `rule_results` não existem mais. O frontend deve migrar para `overall_status`, `summary`, `sections` e `findings` antes de integrar o MVP.

O frontend pode também rejeitar arquivos maiores para melhorar a experiência, mas a validação autoritativa permanece no backend. A resposta não contém nome nem conteúdo integral das seções; contém somente os trechos necessários como evidência. Campos `vazio`, `ausente` ou `nao_identificado`, `overall_status` diferente de `conforme`, qualidade `parcial` ou `insuficiente` e qualquer item de `warnings` devem ser destacados sem sugerir certificação profissional.

Cada achado já chega explicado pelo backend: `message` descreve o problema, `correction` informa a
ação sugerida, `normative_reference` informa a base ABNT e cada evidência separa `found` do valor
`expected`. `source_text` é o texto usado para localizar a evidência no arquivo. Quando
`bounding_box` estiver preenchido, seus quatro números representam `[x, y, largura, altura]` em
coordenadas normalizadas de 0 a 1, com origem no canto superior esquerdo da página. O frontend pode
usar essas coordenadas para desenhar a marcação sem tentar interpretar novamente a regra.

`status: "conforme"` implica obrigatoriamente `correction: null`. O frontend não deve renderizar
“Correção sugerida” quando o valor for nulo. Correções aparecem somente quando existe algo a ajustar,
conferir ou revisar.

## PDF revisado para download

O backend também pode devolver uma cópia anotada da FDS, seguida de um relatório legível:

```typescript
const formData = new FormData();
formData.append("file", file);

const response = await fetch(`${apiUrl}/api/v1/analyses/review-pdf`, {
  method: "POST",
  body: formData,
  credentials: "include",
});

if (!response.ok) throw await response.json();
const reviewedPdf = await response.blob();
```

A resposta tem `Content-Type: application/pdf`, `Content-Disposition` com o nome
`fds-revisada.pdf` e `Cache-Control: no-store`. O documento original não é alterado: o backend gera
uma nova cópia em memória, destaca em amarelo as evidências localizadas e acrescenta o relatório com
“O que foi identificado”, “Correção sugerida” e “Base ABNT”. Como não há persistência, o arquivo deve
ser enviado novamente a esse endpoint; não existe identificador de análise armazenado.

`ai_assistance` é sempre retornado, mas a IA foi retirada do escopo atual: `enabled` será `false` e
as listas permanecerão vazias. O frontend não deve aguardar nem depender de sugestões externas.

## Erros compatíveis com TypeScript

Formato público estável:

```typescript
type ApiError = {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown>;
  };
};
```

Senhas, tokens, stack traces e detalhes do banco nunca fazem parte de `details`.

Para `POST /api/v1/analyses`, o frontend também deve tratar:

- `429 RATE_LIMIT_EXCEEDED`: aguardar a janela antes de tentar novamente;
- `503 ANALYSIS_CAPACITY_EXCEEDED`: informar que outra análise está em andamento e permitir nova
  tentativa em instantes;
- `503 SERVICE_NOT_READY`: não enviar documentos enquanto a readiness do serviço estiver indisponível.

## Next.js Client Components e servidor

O fluxo básico funcionará diretamente no navegador por Client Components. Se futuramente o frontend precisar autenticar Server Components ou executar chamadas no servidor do Next.js, será criada uma camada BFF com Route Handlers, sem alterar o contrato público do FastAPI de forma incompatível.

Essa decisão deve ser tomada antes de implementar renderização autenticada no servidor. O backend não deve presumir que todos os requests partirão exclusivamente do browser ou exclusivamente do servidor Next.js.

## Gate de compatibilidade

Uma fase que altera a API somente pode ser concluída quando:

- OpenAPI estiver atualizado;
- houver exemplo de consumo em TypeScript;
- CORS e cookies forem testados como navegador;
- respostas forem tipáveis;
- erros forem estáveis;
- nenhuma exigência do backend for impossível ou insegura para o frontend Next.js.
