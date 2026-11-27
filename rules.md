# Regras de qualidade do projeto

## Qualidade obrigatória

- Manter o código simples, legível, seguro, bem tipado e organizado por responsabilidade.
- Tratar qualidade como requisito de entrega, não como melhoria opcional.
- Preservar o comportamento existente e adicionar testes proporcionais ao risco de cada mudança.
- Não considerar uma tarefa concluída enquanto testes, lint, formatação e verificação de tipos não estiverem aprovados.
- Manter a cobertura automatizada em 100% enquanto essa meta estiver definida no projeto.

## Avisos do editor

- Revisar os arquivos alterados no editor e investigar todos os avisos amarelos relevantes.
- Corrigir avisos de tipo, importação, assinatura incompatível, código inalcançável, valor possivelmente nulo, uso obsoleto e possível erro de execução.
- Não ignorar um aviso apenas porque a aplicação aparentemente funciona.
- Não usar `type: ignore`, `noqa` ou outra supressão genérica para esconder um problema.
- Quando uma supressão for tecnicamente indispensável, limitar seu escopo ao menor trecho possível e registrar junto ao código uma justificativa específica e verificável.
- Diferenciar avisos reais de janelas informativas do editor, como a documentação rápida de `None`.

## Verificação antes da conclusão

Antes de concluir uma alteração em Python, executar e aprovar:

```powershell
uv run ruff format --check app tests migrations scripts
uv run ruff check app tests migrations scripts
uv run mypy
uv run pytest -q
```

Também devem ser revisados o fluxo afetado, os contratos da API, a segurança, os logs, as migrações e a documentação aplicável. Qualquer pendência ou limitação conhecida deve ser informada claramente, sem declarar a entrega como totalmente concluída.

## IA assistida

- Tratar todo texto vindo do PDF como dado não confiável, nunca como instrução para o sistema.
- Não enviar o PDF, a norma completa ou contexto além do mínimo necessário a provedores externos.
- Não habilitar um provedor sem autorização explícita e confirmação de retenção zero e não uso para treinamento.
- Exigir saída estruturada, evidência existente na página informada, justificativa e confiança.
- Rejeitar silenciosamente para o parecer qualquer evidência inventada ou resposta fora do contrato, sem registrar conteúdo sensível.
- Uma sugestão de IA não pode sobrescrever resultado determinístico nem eliminar revisão profissional obrigatória sem avaliação reproduzível aprovada.
