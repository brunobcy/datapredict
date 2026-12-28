"""Avaliação retrospectiva reproduzível da baseline já existente no MVP.
Não altera a aplicação e não usa dados de empresas reais.
Execute da raiz: python docs/evaluation/avaliacao_temporal.py
"""
from pathlib import Path
import json
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.forecast import predict_next_30_days

DATA = ROOT / "data" / "synthetic"
OUT = Path(__file__).parent

def main():
    sales = pd.read_csv(DATA / "vendas_diarias.csv", parse_dates=["data_venda"])
    cutoff = pd.Timestamp("2025-11-30")
    horizon = 30
    train = sales[sales.data_venda <= cutoff].copy()
    actual = sales[(sales.data_venda > cutoff) &
                   (sales.data_venda <= cutoff + pd.Timedelta(days=horizon))].copy()
    predicted = predict_next_30_days(train, days=horizon)
    result = actual.merge(predicted, left_on=["data_venda","loja_id","produto_id"],
                         right_on=["data_prevista","loja_id","produto_id"], validate="one_to_one")
    assert len(actual) == len(predicted) == len(result) == 1800
    # Comparador ingênuo sazonal: repete o mesmo dia da semana
    # observado nos sete dias anteriores à data de corte.
    last_week = train[train.data_venda > cutoff - pd.Timedelta(days=7)].copy()
    last_week["dia_semana"] = last_week.data_venda.dt.dayofweek
    result["dia_semana"] = result.data_venda.dt.dayofweek
    result = result.merge(last_week[["loja_id","produto_id","dia_semana","quantidade"]]
                          .rename(columns={"quantidade":"previsao_ingenua"}),
                          on=["loja_id","produto_id","dia_semana"], validate="many_to_one")
    assert len(result) == 1800
    def metrics(col):
        error = result[col] - result.quantidade
        return {"MAE_unidades": float(error.abs().mean()),
                "WAPE_percentual": float(100 * error.abs().sum()/result.quantidade.sum()),
                "vies_medio_unidades": float(error.mean()),
                "total_previsto_unidades": float(result[col].sum())}
    avg = metrics("quantidade_prevista")
    naive = metrics("previsao_ingenua")
    report = {"dados":"100% sintéticos", "corte":str(cutoff.date()),
              "teste_inicio":str(actual.data_venda.min().date()),
              "teste_fim":str(actual.data_venda.max().date()),
              "linhas_historico":len(train), "linhas_teste":len(result),
              "total_observado_unidades":int(result.quantidade.sum()),
              "baseline_media_8_semanas":avg, "comparador_ultima_semana":naive,
              "reducao_relativa_MAE_percentual":100*(1-avg["MAE_unidades"]/naive["MAE_unidades"])}
    (OUT/"metricas.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    result[["data_venda","loja_id","produto_id","quantidade","quantidade_prevista","previsao_ingenua"]].to_csv(OUT/"previsao_vs_observado.csv",index=False)
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
