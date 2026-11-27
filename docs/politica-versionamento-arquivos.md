# Política de versionamento de arquivos

## Variáveis de ambiente e segredos

Por decisão do responsável pelo projeto, o arquivo `.env` pode ser versionado neste repositório privado
para transportar apenas a configuração local segura. Ele não pode conter tokens, chaves ou credenciais
de provedores externos, mesmo em repositório privado. A integração de IA está desabilitada, sem endpoint,
modelo ou chave operacional, até eventual patrocínio do cliente.

O arquivo `.env.example` deve permanecer versionado como modelo, contendo somente nomes de variáveis e valores seguros para desenvolvimento. Senhas reais, tokens, chaves privadas e configurações de produção não podem ser adicionados ao `.env.example`, ao código, aos testes ou à documentação.

A pasta `secrets/` e arquivos de chave ou certificado privados também permanecem fora do Git. As chaves JWT locais devem ser geradas em cada ambiente com `scripts/generate_jwt_keys.py`.

Qualquer token de IA usado em uma avaliação temporária deve permanecer fora do Git e ser revogado ao
encerrar o teste. Caso uma credencial tenha entrado em algum commit, removê-la apenas do arquivo atual
não basta: ela também deve ser revogada no console do provedor.

## PDFs do corpus

Por decisão explícita do responsável pelo projeto, a pasta `arquivos fds/` e seus PDFs **devem ser versionados e enviados ao GitHub**. Eles formam o corpus de referência usado no desenvolvimento, nos testes e na validação das regras.

Essa decisão inclui:

- as FDS usadas como exemplos de entrada;
- o PDF normativo armazenado em `arquivos fds/regras/`;
- novos documentos adicionados deliberadamente ao corpus.

Antes de adicionar um novo PDF, deve-se confirmar que ele pertence ao corpus, não contém informação confidencial indevida e pode ser armazenado conforme sua licença ou autorização de uso. O fato de o repositório ser privado não substitui essa verificação.

Os PDFs do corpus não fazem parte da imagem Docker, conforme o `.dockerignore`, e a API não deve copiar uploads de usuários para essa pasta.

## Resumo

| Item | GitHub |
| --- | --- |
| `.env` | enviar somente com valores locais e sem credenciais externas |
| `.env.example` | enviar |
| `secrets/` e chaves privadas | não enviar |
| `arquivos fds/**/*.PDF` | enviar deliberadamente |
| caches, ambientes virtuais, logs e bancos locais | não enviar |
