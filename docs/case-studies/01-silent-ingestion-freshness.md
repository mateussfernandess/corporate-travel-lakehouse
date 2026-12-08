# 🤫 Estudo de caso: sucesso silencioso na ingestão

[⬅ voltar ao README](../../README.md)

![Servidor com luz verde ligado a um duto vazio, com um alarme aceso](../images/silent-failure.jpg)

**Problema.** Um serviço de ingestão pode responder HTTP 200 e não entregar nenhuma linha, por
exemplo quando um bloqueio de rede é tratado como resposta vazia. Monitorar só o status esconde a
falha.

**Solução.** Medir o dado, não o processo: o check `freshness_booking_items` compara o maior
`ingested_at` da Bronze com o instante de referência (SLA de 26 horas em `qa/config.toml`).

**Demonstração.** O cenário `stale` do `python tasks.py demo` remove as cargas dos últimos três
dias. Todas as reconciliações continuam passando e apenas a recência falha. Dados atrasados podem
ser internamente consistentes.
