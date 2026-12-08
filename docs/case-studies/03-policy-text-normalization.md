# ✍️ Estudo de caso: motivo de política em texto livre

[⬅ voltar ao README](../../README.md)

**Problema.** O motivo chega digitado em português ou inglês, com e sem acento. Não dá para
agrupar.

**Solução.** Regras determinísticas, em ordem, na Silver. O texto original é preservado em
`policy_violation_reason_raw`.

**O que não é classificado** vira `unclassified` e gera aviso, em vez de ser forçado em uma
categoria. Exemplo: "autorizado pelo gestor" explica a aprovação, não a violação.

**Limite.** Regras por expressão regular não cobrem erros de digitação arbitrários. Cada regra
nova deve vir com um caso em `test_policy_text_normalization`.
