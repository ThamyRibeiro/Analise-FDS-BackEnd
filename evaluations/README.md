# Avaliações da assistência de IA

`cases.example.json` documenta o formato e contém somente texto sintético. Ele não comprova
qualidade química.

Para uma avaliação válida, copie o formato para um arquivo local, use trechos mínimos das regras
`FDS-CRZ-007` e `FDS-CRZ-010` e peça ao profissional de química para preencher
`expected_status`. Cada `case_id` deve ser único. Não inclua o PDF completo nem o texto integral
da norma.

Arquivos JSON reais dentro desta pasta são ignorados pelo Git; somente o exemplo sintético pode
ser versionado. Preencha também `provider-approval.example.md` como checklist de aprovação, sem
inserir segredos ou conteúdo documental.

Execute com a configuração de IA aprovada:

```powershell
.venv\Scripts\python.exe scripts\evaluate_ai.py caminho\casos-revisados.json
```

O comando imprime somente contagens, acurácia, cobertura, latência e custo estimado; evidências
e respostas individuais não são persistidas nem impressas.
