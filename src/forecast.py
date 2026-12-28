"""Baseline de média por dia da semana, com contratos explícitos de qualidade.
Não é um modelo treinado de machine learning. Ausência de dado não é venda zero.
"""
import numbers
import numpy as np
import pandas as pd

def predict_next_30_days(sales: pd.DataFrame, days: int = 30) -> pd.DataFrame:
    if isinstance(days,bool) or not isinstance(days,numbers.Integral) or days<=0:
        raise ValueError("O horizonte deve ser um número inteiro positivo de dias.")
    required={"data_venda","loja_id","produto_id","quantidade"}
    if sales.empty or not required.issubset(sales.columns):
        raise ValueError("Histórico de vendas vazio ou incompleto.")
    df=sales.copy()
    try:
        df["data_venda"]=pd.to_datetime(df.data_venda,errors="raise").dt.normalize()
        df["quantidade"]=pd.to_numeric(df.quantidade,errors="raise")
    except (ValueError,TypeError) as exc:
        raise ValueError("Histórico contém datas ou quantidades inválidas.") from exc
    if df[list(required)].isna().any().any() or not np.isfinite(df.quantidade.to_numpy()).all() or (df.quantidade<0).any():
        raise ValueError("Histórico contém valores ausentes, não finitos ou quantidades negativas.")
    if (df.quantidade % 1 != 0).any():
        raise ValueError("Histórico de vendas deve conter quantidades inteiras.")
    if df.duplicated(["data_venda","loja_id","produto_id"]).any():
        raise ValueError("Histórico possui duplicidade na chave dia/loja/produto.")
    last_date=df.data_venda.max()
    recent=df[df.data_venda > last_date-pd.Timedelta(days=56)].copy()
    pairs=df[["loja_id","produto_id"]].drop_duplicates().sort_values(["loja_id","produto_id"]).reset_index(drop=True)
    counts=recent.groupby(["loja_id","produto_id"]).data_venda.nunique()
    if len(counts)!=len(pairs) or (counts!=56).any():
        raise ValueError("Cada combinação loja/produto observada precisa de 56 dias completos. Não interprete ausência de registro como venda zero.")
    recent["dia_semana"]=recent.data_venda.dt.dayofweek
    weekday_means=(recent.groupby(["loja_id","produto_id","dia_semana"],as_index=False).quantidade.mean()
                   .rename(columns={"quantidade":"quantidade_prevista"}))
    dates=pd.DataFrame({"data_prevista":pd.date_range(last_date+pd.Timedelta(days=1),periods=days)})
    # Cross only verified existing pairs with future dates; no invented combinations.
    future=pairs.merge(dates,how="cross")
    future["dia_semana"]=future.data_prevista.dt.dayofweek
    future=future.merge(weekday_means,on=["loja_id","produto_id","dia_semana"],how="left",validate="many_to_one")
    if future.quantidade_prevista.isna().any():
        raise ValueError("Previsões ausentes: confira o histórico por combinação e dia da semana.")
    future["quantidade_prevista"]=future.quantidade_prevista.round(2)
    future["data_referencia"]=last_date.date()
    future["modelo"]="media_8_semanas_dia_semana"
    return future[["data_referencia","data_prevista","loja_id","produto_id","quantidade_prevista","modelo"]]
