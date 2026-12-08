# 🏗 Arquitetura e decisões

[⬅ voltar ao README](../README.md)

A pergunta que guiou o desenho: **como saber que um número está errado antes de quem consome?**

```mermaid
flowchart LR
  G[Gerador sintético] --> I[Ingestão incremental]
  I --> B[(Bronze: texto, append-only)]
  B --> S[(Silver: tipada, deduplicada, quarentena)]
  S --> M[(Gold: marts e catálogo semântico)]
  B --> Q[QA]
  S --> Q
  M --> Q
  Q --> H[(qa_check_history)]
  M --> A[API FastAPI]
  H --> A
```

## 🧠 Decisões

1. **Uma fonte de SQL.** Tudo é escrito em dialeto BigQuery; o modo local traduz com `sqlglot`.
   Custo: construções novas precisam ser testadas nos dois motores.
2. **Bronze em texto.** Nenhum dado se perde por erro de tipo; a conversão acontece na Silver.
3. **Última versão vence, depois valida.** Se a correção mais recente é inválida, o item vai para
   a quarentena em vez de voltar a uma versão antiga.
4. **Quarentena explícita.** Linhas inválidas ficam em `booking_items_rejected` com o motivo.
5. **Gold reconstruída por completo.** O volume é pequeno; incremental seria complexidade sem ganho.
6. **QA em SQL.** Cada check é um arquivo que devolve `violations` e `detail`, com severidade no
   cabeçalho. `error` bloqueia; `warn` informa.

## 🚧 Limitações conhecidas

- A origem é simulada por arquivos; não há cliente HTTP, retentativa nem paginação.
- Resposta de NPS com nota fora de 0 a 10 é filtrada sem quarentena.
- A marca d'água usa `ingested_at`; dados que cheguem com carimbo igual ou anterior ao último
  carregado são ignorados.
- Os arquivos em `infra/terraform` são um esboço de referência e nunca foram aplicados.
