# DataPredict — estoque e reposição simulados

## Escopo
Atende a pergunta “o que, quanto e quando comprar?” no cenário acadêmico fictício. Base analítica e previsão verificadas. Não há emissão real de pedidos, integração com fornecedor, estoque de empresa real ou promessa de nível de serviço. A referência é 31/12/2025, e não o dia de execução do aplicativo.

## Dados e regra
- 60 saldos de estoque (2 lojas × 30 produtos) na data-base; 24 pedidos em aberto. Geração determinística independente, seed 404, a partir da base de vendas sintética.
- Saldos e demanda estimada em unidades, segurança em unidades inteiras e múltiplo de compra por produto/loja. Prazo normal de 2 a 7 dias; ciclo de revisão de 7 dias.
- Recebimentos previstos entram no início da data de entrega, antes da demanda do dia. Considerar apenas os que chegaram até cada dia; pedidos posteriores ao horizonte são exibidos, mas não descontados.
- Horizonte H = prazo + revisão, cada item calculado separadamente. Saldo líquido diário B(t) = estoque inicial + recebimentos acumulados − demanda acumulada. Compra nova chegaria no início do dia L (prazo). Q = múltiplo × teto(max(0, máximo dos déficits após a chegada, segurança − B(H)) / múltiplo). O cálculo considera o saldo líquido acumulado, não permite compensação de estoque de lojas.
- Se B(t) < 0 antes de L, risco de falta antecipada, agir na data-base (antecipação de entrega, transferência viável, compra emergencial). Quantidade normal não elimina esse risco. Se não houver falta antecipada mas Q > 0, programar compra na data-base. Caso contrário, revisar na data-base + ciclo de revisão.
- Demanda acumulada não atendida é tratada como backlog para cálculo conservador; ainda não há modelo de vendas perdidas, orçamento, lotes mínimos distintos de embalagem, restrição de espaço, incerteza probabilística ou nível de serviço validado.
- Custo usa custo unitário fictício já cadastrado; sem impostos, frete ou negociação.

## Resposta ao cliente

| Pergunta | Resposta |
|---|---|
| Quais itens precisam de ação? | 22 combinações com risco de faltar antes da entrega; 22 compras programadas; 16 acompanhar. |
| Quanto comprar? | 4.750 unidades sugeridas em 44 combinações, custo fictício R$ 110.988,99. |
| Quando? | Agir na data-base para riscos e compras programadas, antecipar entrega se houver ruptura anterior à chegada normal. Acompanhar os demais na próxima revisão (7 dias). |
| Por quê? | Desdobramento do saldo, prazo, recebimentos, segurança, demanda e gráfico de saldo antes/depois da sugestão. |

Exemplo Produto 016, loja Centro: 29 un. em saldo inicial; demanda 276,52 em 14 dias; 0 recebimentos; segurança de 60 e embalagem múltiplo 6. Necessidade líquida de 307,52 arredondada para 312 unidades (R$ 11.416,08). A entrega normal em 07/01 não atende a falta estimada que começa em 02/01. A orientação explicita essa limitação. Saldo final líquido com a sugestão: 64,48 un.

## Interface
Nova página Estoque e reposição, alerta na visão executiva e acesso a partir da página de produto. Cards explicam o escopo (loja/categoria), lista filtrável por situação, seleção de linha e alternativa por seletor, detalhe, gráfico de saldo líquido com/sem nova compra, pedidos pendentes por item, explicação da lógica e exportação do plano. Histórico e previsão mantidos.

## Validação
- 13 testes pytest: testes de dados, previsão, estoque e jornada da interface.
- 60 de 60 combinações simuladas: quantidade inteira não negativa no múltiplo de compra; menor múltiplo que satisfaz as restrições pós-entrega e segurança final. Caso de pedido tardio e déficit antes de recebimento conferido manualmente. Guarda contra entradas nulas, duplicadas, negativas, datas incoerentes e horizonte incompleto.
- 697 dias/loja/produto no horizonte de proteção total da base. Base e algoritmo de vendas preservados.
- Navegação e exportação no Chromium: plano de 60 linhas e total de 4.750 unidades; seleção de item por linha (Produto 002, Loja Norte, 198 unidades); viewport de 390 px sem overflow horizontal do contêiner principal, menu recolhido automaticamente, nenhum erro JS detectado no teste.
- Auditoria de publicação: base inteira e arquivos de avaliação foram gerados novamente, com igualdade byte a byte ao conjunto distribuído; 43.860 vendas, sem nulos nem duplicidades. Foram revisadas as guards de quantidade inteira e de datas dos pedidos. No PostgreSQL local, o DDL funcionou sem os papéis do Supabase, a carga retornou 43.860 vendas/R$ 15.769.218,99 e as restrições rejeitaram entradas inválidas e carga repetida sem alterar a tabela. Papéis anon/authenticated não receberam acesso. Conexão remota exige SSL/TLS.
- Windows/VS Code do autor, Supabase remoto, integração SQL de estoque, Power BI e validação com clientes reais continuam pendentes.
