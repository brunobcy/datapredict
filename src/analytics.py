"""Regras de análise com janelas explícitas e comparações consistentes."""
from __future__ import annotations
from datetime import date
import numpy as np
import pandas as pd


def validate_dataset(sales: pd.DataFrame, stores: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    required = {"data_venda", "loja_id", "produto_id", "quantidade", "preco_unitario"}
    if not required.issubset(sales.columns) or sales.empty:
        raise ValueError("A base de vendas está vazia ou possui colunas obrigatórias ausentes.")
    if not {"loja_id", "nome"}.issubset(stores.columns) or not {"produto_id", "nome", "categoria"}.issubset(products.columns):
        raise ValueError("Dimensões de lojas ou produtos incompletas.")
    if stores.empty or products.empty or stores[["loja_id","nome"]].isna().any().any() or products[["produto_id","nome","categoria"]].isna().any().any():
        raise ValueError("Os cadastros de lojas ou produtos possuem registros ausentes.")
    if stores.loja_id.duplicated().any() or products.produto_id.duplicated().any():
        raise ValueError("Os códigos das dimensões precisam ser únicos.")
    df = sales.copy()
    try:
        df["data_venda"] = pd.to_datetime(df["data_venda"], errors="raise").dt.normalize()
        for col in ["quantidade","preco_unitario"]:
            df[col] = pd.to_numeric(df[col], errors="raise")
    except (ValueError, TypeError) as exc:
        raise ValueError("Datas, quantidades ou preços inválidos.") from exc
    if df[list(required)].isna().any().any() or not np.isfinite(df[["quantidade","preco_unitario"]].to_numpy()).all():
        raise ValueError("A base contém campos obrigatórios ausentes ou valores não finitos.")
    if (df.quantidade % 1 != 0).any():
        raise ValueError("Quantidades de vendas devem ser unidades inteiras.")
    if (df.quantidade < 0).any() or (df.preco_unitario <= 0).any():
        raise ValueError("Quantidades devem ser não negativas e preços positivos.")
    if df.duplicated(["data_venda","loja_id","produto_id"]).any():
        raise ValueError("Existem vendas duplicadas na chave dia/loja/produto.")
    if not set(df.loja_id).issubset(set(stores.loja_id)) or not set(df.produto_id).issubset(set(products.produto_id)):
        raise ValueError("Existem vendas com loja ou produto não cadastrado.")
    df["receita"] = (df.quantidade * df.preco_unitario).round(2)
    return df


def previous_window(start: date, end: date, mode: str) -> tuple[pd.Timestamp,pd.Timestamp]:
    start, end = pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize()
    if start > end:
        raise ValueError("Data inicial deve ser anterior ou igual à final.")
    if mode == "month":
        return start - pd.offsets.MonthBegin(1), start - pd.Timedelta(days=1)
    if mode == "year":
        return start - pd.DateOffset(years=1), end - pd.DateOffset(years=1)
    length = (end - start).days + 1
    return start - pd.Timedelta(days=length), start - pd.Timedelta(days=1)


def complete_period(sales: pd.DataFrame, start, end) -> bool:
    """Only compare windows with every day and each observed store/SKU pair."""
    start, end = pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize()
    if sales.empty or start > end:
        return False
    cut = sales[sales.data_venda.between(start,end)]
    days=(end-start).days+1
    pairs = sales[["loja_id","produto_id"]].drop_duplicates()
    expected = days*len(pairs)
    return len(cut)==expected and not cut.duplicated(["data_venda","loja_id","produto_id"]).any()


def period_totals(sales: pd.DataFrame, start, end, mode="equal") -> dict:
    start,end=pd.Timestamp(start),pd.Timestamp(end)
    curr=sales[sales.data_venda.between(start,end)]
    prev_start,prev_end=previous_window(start,end,mode)
    prev=sales[sales.data_venda.between(prev_start,prev_end)]
    comparable=complete_period(sales,start,end) and complete_period(sales,prev_start,prev_end)
    def change(now,base):
        return percentage_change(now,base) if comparable else None
    return dict(revenue=float(curr.receita.sum()),units=int(curr.quantidade.sum()),products=int(curr.produto_id.nunique()),
                previous_start=prev_start,previous_end=prev_end,comparable=comparable,
                previous_revenue=float(prev.receita.sum()) if comparable else None,
                previous_units=int(prev.quantidade.sum()) if comparable else None,
                revenue_pct=change(curr.receita.sum(),prev.receita.sum()),units_pct=change(curr.quantidade.sum(),prev.quantidade.sum()))


def percentage_change(projected, observed):
    if observed is None or pd.isna(observed) or observed<=0:
        return None
    return 100*(float(projected)/float(observed)-1)


def demand_comparison(sales: pd.DataFrame,pred: pd.DataFrame,days=30) -> pd.DataFrame:
    """Historical comparison of the same horizon, anchored at forecast cut."""
    if pred.empty:
        raise ValueError("Não há projeções disponíveis.")
    reference=pd.Timestamp(pred.data_referencia.max())
    start=reference-pd.Timedelta(days=days-1)
    hist=sales[sales.data_venda.between(start,reference)]
    # Missing history is never interpreted as zero; absent observations remain NaN.
    groups=hist.groupby(["loja_id","produto_id"],as_index=False).agg(
        observado=("quantidade","sum"),dias_observados=("data_venda","nunique"))
    expected=pred.groupby(["loja_id","produto_id"],as_index=False).quantidade_prevista.sum()
    result=expected.merge(groups,on=["loja_id","produto_id"],how="left",validate="one_to_one")
    result.loc[result.dias_observados!=days,"observado"]=np.nan
    gr=result.groupby("produto_id",as_index=False).agg(previsto=("quantidade_prevista","sum"),
                    observado=("observado", lambda v:v.sum() if v.notna().all() else np.nan))
    gr["variacao_pct"]=[percentage_change(x,y) for x,y in zip(gr.previsto,gr.observado)]
    return gr


def rank_products(comparison: pd.DataFrame, products: pd.DataFrame, criterion: str, n=10):
    r=comparison.merge(products[["produto_id","nome","categoria"]],on="produto_id",validate="one_to_one")
    if criterion=="Maior aumento projetado":
        r=r.sort_values(["variacao_pct","previsto","produto_id"],ascending=[False,False,True],na_position="last")
    elif criterion=="Maior queda projetada":
        r=r.sort_values(["variacao_pct","previsto","produto_id"],ascending=[True,False,True],na_position="last")
    else:
        r=r.sort_values(["previsto","produto_id"],ascending=[False,True])
    return r.head(n).reset_index(drop=True)
