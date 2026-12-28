# DataPredict | Inteligência preditiva para pequenos negócios

**Inteligência de demanda e planejamento de reposição**

Projeto acadêmico independente da pós-graduação em Ciência de Dados (Faculdade Descomplica), voltado a Business Intelligence e análise preditiva. **Autor:** Bruno Ferreira Moreira · [LinkedIn](https://www.linkedin.com/in/bruno-moreira-b839291b1/).

![Visão executiva do DataPredict](docs/assets/visao-executiva.png)

![Planejamento de reposição](docs/assets/estoque-reposicao.png)

[Detalhe de reposição](docs/assets/detalhe-reposicao.png) · [Ranking clicável](docs/assets/ranking-demanda.png) · [Análise contextual por produto](docs/assets/analise-produto.png) · [Método e evidências](docs/assets/metodo-evidencias.png) · [Interface móvel](docs/assets/interface-mobile.png)

## Problema, solução e limites

O pequeno varejista precisa planejar aquisições com antecedência. O DataPredict organiza o histórico de vendas, calcula projeção por loja/produto/dia e simula decisões de compra com saldo disponível, pedidos já em aberto, prazo de entrega, segurança e múltiplo de compra.

**Cenário fictício:** Mercado Nova Geração, 2 lojas e 30 produtos. Todos os dados são sintéticos, sem informações privadas de empresas ou pessoas. A versão é um MVP analítico local, não um sistema de compras em produção.

## Jornada do gestor
1. **Histórico:** selecione todas as lojas ou uma loja, mês fechado, ano, intervalo completo ou personalizado. Receita e unidades têm comparação com período anterior equivalente quando disponível.
2. **Projeção:** horizonte fixo a partir do corte de 31/12/2025, de 01 a 30/01/2026. Compare 30 dias projetados com os 30 dias observados imediatamente anteriores. O recorte histórico não altera a previsão.
3. **Priorizar:** ordene os produtos por maior demanda, aumento ou queda prevista, mantendo o ranking numérico e legível. Selecione uma linha para abrir automaticamente a análise; há também uma alternativa com seletor e botão.
4. **Analisar produto:** visualize o observado, o projetado, a variação, as duas séries temporais separadas pelo corte e a exportação CSV. A seleção de loja é preservada.
5. **Confiabilidade:** consulte MAE, WAPE, 12 janelas retrospectivas, comparação sazonal e viés.
6. **Estoque e reposição:** a visão executiva destaca os riscos por loja/produto e abre o plano. Filtre por loja, categoria e situação; selecione uma linha para ver data de ação, compra sugerida, custo, explicação e evolução diária do saldo. Exporte o plano em CSV. A decisão é humana; nenhum pedido é emitido.

### Exemplo calculado na base sintética

O Produto Sintético 021 lidera o ranking por volume previsto (todas as lojas), com **1.172,75 unidades projetadas** frente a **1.203 observadas** nos 30 dias anteriores, uma variação de **-2,51%**. A previsão total das duas lojas é de 21.138,12 unidades, frente a 21.104 no horizonte histórico comparável (+0,16%). A demanda sozinha não define uma compra. O plano calcula a necessidade líquida por loja e produto, com parâmetros inteiramente fictícios.

## Estoque e reposição

Data-base simulada: **31/12/2025**, não a data atual. O estoque é uma fotografia no fechamento dessa data; o horizonte de reposição de cada item é prazo normal + 7 dias até próxima revisão, entre 9 e 14 dias no exemplo.

| Indicador do cenário (duas lojas) | Resultado |
|---|---:|
| Combinações loja/produto | 60 |
| Pedidos em aberto simulados | 24 |
| Risco de faltar antes da entrega normal | 22 |
| Compra programada sem falta antecipada | 22 |
| Só acompanhar | 16 |
| Quantidade sugerida (44 itens) | 4.750 unidades |
| Custo estimado | R$ 110.988,99 |

**Exemplo:** Produto Sintético 016 / Centro — saldo inicial de 29 un.; 276,52 un. estimadas em 14 dias; sem pedido pendente nesse horizonte; segurança de 60 un.; prazo de 7 dias e embalagem de 6 un. Sugestão normal **312 un.** na data-base, chegada em 07/01/2026. Porém há risco de falta já em 02/01/2026; é necessário negociar antecipação ou outra solução operacional. A sugestão normal de 312 não resolve a falta anterior à entrega.

### Regra de cálculo
Para cada data, saldo líquido sem pedido = saldo inicial + recebimentos previstos até a data − demanda acumulada. A nova entrega normal ocorre no início do dia data-base + prazo. O pedido sugerido é a menor quantidade não negativa, arredondada para cima ao múltiplo de embalagem, que cobre os déficits pós-chegada e permite atingir o estoque de segurança no fim do horizonte. Se houver saldo líquido negativo antes da chegada normal, sinalizar urgência mesmo se o pedido normal for zero. Pedidos que chegam depois do horizonte não são abatidos antecipadamente. Não se compensa estoque de uma loja com outra.

A simulação é conservadora: demanda não atendida fica acumulada no saldo líquido (não estoque físico negativo); assume recebimentos pontuais, sem restrição de caixa, sem transferências automáticas, sem frete/impostos e sem distribuição probabilística de demanda. Dados de estoque, pedidos e parâmetros são fictícios, com seed 404 separado. O app não se conecta ao fornecedor e não emite compras. A regra não promete disponibilidade real.

[Relatório de validação com evidências e testes](docs/RELATORIO_VALIDACAO.md).

## Evidências e qualidade da base

| Medida | Resultado na base fictícia |
|---|---:|
| Vendas diárias | 43.860 linhas |
| Lojas / produtos | 2 / 30 |
| Período | 01/01/2024 a 31/12/2025 |
| Duplicidades no grão dia/loja/produto | 0 |
| Campos ausentes na tabela de vendas | 0 |
| Receita total simulada | R$ 15.769.218,99 |
| Unidades vendidas simuladas | 432.668 |

Os CSVs reproduzem o gerador com seed 42. A base e o schema SQL foram auditados localmente. O fluxo impõe chaves e referências válidas, quantidades não negativas, preços positivos e datas consistentes. A projeção exige 56 dias completos por combinação observada; ausência de registro não é interpretada como venda zero. Combinações loja/produto não observadas não são fabricadas.

## Arquitetura

```mermaid
flowchart LR
 A[Gerador sintético Python] --> B[(CSV: lojas, produtos, vendas)]
 B --> D[Validação e preparação]
 D --> E[Histórico e comparação de períodos]
 D --> F[Baseline por loja/produto/dia]
 F --> G[Backtest temporal]
 E --> H[Streamlit / Plotly]
 F --> H
 K[Estoque e pedidos fictícios] --> L[Planejador de reposição]
 F --> L
 L --> H
 G --> H
 B -. carga opcional .-> I[(PostgreSQL)]
 I -. integração futura .-> J[Power BI]
```

O grão de vendas é dia × loja × produto. O schema inclui dimensões de lojas e produtos, fatos de vendas e tabela de previsões. O aplicativo lê CSV local, inclusive os novos arquivos de estoque e pedidos; o schema/loader de vendas anterior não importam estoque e pedidos. O importador Psycopg e o DDL foram verificados em PostgreSQL 16.2 local na auditoria histórica. A instância remota do Supabase não foi testada.

## Metodologia preditiva

A baseline utiliza a média dos últimos 56 dias por dia da semana, loja e produto. Trata-se de **previsão estatística simples**, não de modelo de Machine Learning treinado. O processo valida entradas e combinações, com 1.800 previsões para o conjunto completo.

### Avaliação retrospectiva em 12 janelas não sobrepostas de 28 dias de 2025

| Método | MAE (unidades por loja/produto/dia) | WAPE |
|---|---:|---:|
| Média de 8 semanas por dia da semana | 2,65 | 26,31% |
| Ingênuo sazonal (última semana) | 3,47 | 34,53% |

20.160 correspondências previsão/observação, com separação temporal. O MAE agregado da baseline foi 23,82% menor que o comparador; a baseline foi melhor em 12 de 12 janelas. O teste anterior de 30 dias em dezembro de 2025 (1.800 correspondências, MAE 2,78; WAPE 23,67%) permanece documentado.

MAE é erro absoluto médio em unidades por observação. WAPE é soma dos erros absolutos dividida pela soma das quantidades observadas, não taxa de acerto. As métricas são **sintéticas**; não há prova de desempenho em empresas reais ou redução de custos. A interface mostra viés e limitações.

Reproduza: `python docs/evaluation/avaliacao_temporal.py` e `python docs/evaluation/backtest_multijanela.py`.

## Executar localmente (Windows / VS Code)

Pré-requisito: Python 3.11 ou 3.12. Abra a raiz do repositório no VS Code e execute no terminal PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.generate_data
.\.venv\Scripts\python.exe -m src.generate_inventory
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe docs/evaluation/avaliacao_temporal.py
.\.venv\Scripts\python.exe docs/evaluation/backtest_multijanela.py
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

Se necessário, troque `py -3.12` por `py -3.11`. Os dados e evidências já estão incluídos. Para recriar a figura analítica histórica, instale Matplotlib separadamente e execute `python docs/evaluation/gerar_visualizacao.py`.

Para Linux/macOS, crie o ambiente com `python3 -m venv .venv` e substitua `.\.venv\Scripts\python.exe` por `.venv/bin/python`. Você pode iniciar direto pelo Streamlit após instalar dependências, pois os CSVs e os resultados de avaliação já vêm incluídos.

O uso de PostgreSQL é opcional. Confira [o guia de banco de dados](docs/BANCO_DE_DADOS.md) antes de configurar a conexão. Nunca publique arquivo `.env` ou credenciais.

## Estrutura

```text
app/streamlit_app.py       # Jornada executiva, produto e evidências
.streamlit/config.toml     # Tema e paleta da interface
src/generate_data.py       # Base sintética
src/analytics.py           # Validação, períodos e ranking
src/forecast.py            # Baseline com proteção contra dados inválidos
src/inventory.py           # Validação e plano de reposição diário
src/generate_inventory.py  # Estoque e pedidos fictícios (seed 404)
src/load_supabase.py       # Carga PostgreSQL opcional
database/schema.sql        # Modelo relacional
data/synthetic/            # Dados fictícios reproduzíveis
tests/                     # Núcleo, analytics e jornada de interface
docs/assets/               # Capturas reais da interface
docs/evaluation/           # Scripts de avaliação e resultados
docs/                      # Evidências, case e documentação
```

## Qualidade e validação

13 testes automatizados cobrem geração, integridade, projeção, comparações temporais, regras de reposição e navegação do painel. A regra foi conferida nas 60 combinações loja/produto; inclui teste de necessidade mínima por múltiplo de embalagem, recebimentos tardios e risco antes da entrega. O Chromium foi utilizado para testar seleção direta do ranking e exportação CSV; o aplicativo se adapta à largura móvel. Leia o [relatório de validação](docs/RELATORIO_VALIDACAO.md).

Execução verificada em Linux com Python 3.12, Streamlit e Plotly. O Windows/VS Code do autor e o Supabase remoto ainda não foram conferidos. Não há deploy da aplicação, API de produção, modelo ML treinado, estoque real, compra automatizada ou relatório Power BI/DAX. Não foi realizada validação com clientes reais.

## Materiais de portfólio

- [Case DataPredict (PDF)](docs/Case_DataPredict.pdf)
- [Relatório de validação](docs/RELATORIO_VALIDACAO.md)
- [Guia de banco de dados](docs/BANCO_DE_DADOS.md)
- [Dicionário de dados](docs/DICIONARIO_DE_DADOS.md)

Próximos passos: teste de entendimento com usuários, integração de estoque ao banco e versão Power BI com medidas DAX. O projeto é demonstrativo; a decisão de compra deve permanecer humana.
