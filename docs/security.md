# 🔐 Segurança

[⬅ voltar ao README](../README.md)

- Dados 100% sintéticos; e-mails apenas em `*.example.com`.
- Nenhum segredo no repositório. A API lê `API_KEY` do ambiente e fica fechada sem ela.
- A chave padrão do `docker-compose.yml` serve só para a demonstração local, em `127.0.0.1`.
- Consultas da API usam parâmetros; nomes de tabela e coluna são fixos no código.
- `gitleaks` roda no CI e pode rodar localmente com `pre-commit install`.
- Em nuvem, o padrão sugerido é cofre de segredos e conta de serviço de menor privilégio
  (não implementado aqui).
