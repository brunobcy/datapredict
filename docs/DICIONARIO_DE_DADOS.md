# DataPredict — dicionário de dados

Dados inteiramente fictícios, com geração determinística. Chaves de loja e produto são usadas para relacionar as tabelas. Os valores monetários são em reais (R$), as quantidades em unidades e as datas no formato ISO YYYY-MM-DD nos arquivos.

| Arquivo | Grão | Registros | Campos e significado |
|---|---|---:|---|
| lojas.csv | Loja | 2 | loja_id (chave), nome, cidade |
| produtos.csv | Produto | 30 | produto_id (chave), nome, categoria, preco_unitario, custo_unitario |
| vendas_diarias.csv | Dia × loja × produto | 43.860 | data_venda, loja_id, produto_id, quantidade (unidades inteiras), preco_unitario, receita (quantidade × preço) |
| estoque_snapshot.csv | Data-base × loja × produto | 60 | data_referencia, loja_id, produto_id, saldo_atual, prazo_dias (prazo normal), revisao_dias, estoque_seguranca (unidades), multiplo_compra (embalagem) |
| pedidos_pendentes.csv | Pedido por loja × produto | 24 | pedido_id (chave), loja_id, produto_id, data_chegada (prevista), quantidade (unidades inteiras) |

## Saídas analíticas
- **Previsão:** data de referência, data prevista, loja_id, produto_id, quantidade prevista (estimativa fracionária), modelo. A referência é 31/12/2025 e o horizonte de demanda é 30 dias.
- **Plano de reposição:** combinação loja/produto, data de ação, chegada normal, horizonte de proteção, saldo inicial, demanda estimada no horizonte, estoque de segurança, recebimentos no horizonte e após ele, quantidade sugerida, custo estimado, primeira falta e situação.
- **Trajetória de estoque:** saldo líquido ao fim do dia, recebimentos, demanda e saldo com/sem novo pedido. Saldo negativo indica demanda acumulada não atendida; não é estoque físico negativo.

A previsão de vendas não é a quantidade de compra. Cada loja é calculada separadamente. O ranking de demanda e a prioridade de reposição são listas diferentes por essa razão.
