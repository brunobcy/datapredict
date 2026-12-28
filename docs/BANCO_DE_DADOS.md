# DataPredict — modelo relacional e carga opcional

A aplicação local lê CSVs sintéticos e funciona sem banco de dados. O SQL e o importador independentes demonstram modelagem relacional com PostgreSQL, chaves primárias/estrangeiras, restrições, índices e carga transacional de vendas. Estoque e pedidos ainda são arquivos CSV locais, sem persistência no PostgreSQL.

## Modelo de vendas
- `lojas` (1:N) `vendas_diarias` (N:1) `produtos`.
- `lojas` (1:N) `previsoes` (N:1) `produtos`.
- Grão de vendas: dia × loja × produto, sem duplicidades.
- Receita calculada pelo banco (quantidade × preço).
- Grão da previsão: referência × dia previsto × loja × produto × modelo.

## Executar a carga opcional
1. Use uma instância de teste PostgreSQL ou um projeto Supabase dedicado. Para Supabase, execute `database/schema.sql` no SQL Editor. Em PostgreSQL independente, o papel `anon` e o papel `authenticated` podem não existir; a revogação condicional do schema trata esse caso.
2. Copie `.env.example` para `.env` na raiz, preencha apenas localmente com a conexão fornecida no painel e mantenha TLS para banco remoto. Nunca envie senha ou URL de conexão ao GitHub.
3. Execute `python -m src.load_supabase` uma vez, em um schema de teste vazio. A carga não é idempotente; o banco rejeita duplicidades. Nenhum dado de empresa real está incluído.
4. Confira:
```sql
SELECT COUNT(*) AS vendas FROM datapredict.vendas_diarias;
SELECT SUM(receita) AS receita FROM datapredict.vendas_diarias;
```
Resultado esperado na base distribuída: 43.860 registros e R$ 15.769.218,99 de receita sintética.

A tabela de previsões está modelada, mas não é populada pelo importador. O dashboard não consulta o banco diretamente. A execução em PostgreSQL local foi verificada; a conexão Supabase remota não foi validada. Não exponha credenciais ou o schema privado a usuários públicos.
