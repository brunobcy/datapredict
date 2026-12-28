"""Reposição simulada por loja/SKU; sem emissão de pedido.
O saldo líquido diário pode ser negativo (demanda não atendida acumulada).
"""
from __future__ import annotations
import math
import numpy as np
import pandas as pd

KEYS = ['loja_id', 'produto_id']
SNAP_COLS = ['data_referencia', *KEYS, 'saldo_atual', 'prazo_dias', 'revisao_dias', 'estoque_seguranca', 'multiplo_compra']
ORDER_COLS = ['pedido_id', *KEYS, 'data_chegada', 'quantidade']
URGENT = 'Risco de falta antes da entrega'
BUY = 'Comprar na data-base'
WATCH = 'Acompanhar'
PRIORITY = {URGENT: 0, BUY: 1, WATCH: 2}

def generate_inventory(sales: pd.DataFrame, seed: int = 404):
    """Cenário independente e reproduzível; saldo/pedidos/prazos são fictícios."""
    sales = sales.copy()
    sales['data_venda'] = pd.to_datetime(sales.data_venda)
    ref = sales.data_venda.max().normalize()
    recent = sales[sales.data_venda > ref-pd.Timedelta(days=56)]
    means = recent.groupby(KEYS, as_index=False).quantidade.mean().sort_values(KEYS)
    rng = np.random.default_rng(seed)
    stock, orders = [], []
    for row in means.itertuples(index=False):
        # Ampla variação de cobertura para ilustrar casos de ruptura e conforto.
        lead = int(rng.integers(2, 8))
        review = 7
        coverage = float(rng.choice([1.5, 3, 5, 8, 12, 18, 25]))
        safety = math.ceil(row.quantidade*int(rng.integers(2,4)))
        pack = int(rng.choice([1,6,12]))
        balance = math.floor(row.quantidade*coverage)
        stock.append([ref.date(),row.loja_id,row.produto_id,balance,lead,review,safety,pack])
        if rng.random() < .37:
            due = ref + pd.Timedelta(days=int(rng.integers(1,18)))
            qty = max(pack, math.ceil(row.quantidade*float(rng.uniform(2,9))/pack)*pack)
            orders.append([f'PED-{len(orders)+1:03d}',row.loja_id,row.produto_id,due.date(),qty])
    return pd.DataFrame(stock,columns=SNAP_COLS),pd.DataFrame(orders,columns=ORDER_COLS)

def _ints(df, cols, positive=()):
    for col in cols:
        df[col]=pd.to_numeric(df[col],errors='raise')
        a=df[col].to_numpy(dtype=float)
        if not np.isfinite(a).all() or (a!=np.floor(a)).any() or (a < (1 if col in positive else 0)).any():
            raise ValueError(f'Valor inteiro inválido em {col}.')
        df[col]=df[col].astype(int)

def validate_inventory(stock, orders, predictions):
    if not set(SNAP_COLS)<=set(stock) or not set(ORDER_COLS)<=set(orders):
        raise ValueError('Arquivos de estoque ou pedidos incompletos.')
    if stock.empty or predictions.empty or stock[SNAP_COLS].isna().any().any() or orders[ORDER_COLS].isna().any().any():
        raise ValueError('Estoque/pedidos incompletos ou previsão ausente.')
    stock,orders=stock.copy(),orders.copy()
    _ints(stock, KEYS+['saldo_atual','prazo_dias','revisao_dias','estoque_seguranca','multiplo_compra'],
          positive=KEYS+['prazo_dias','revisao_dias','multiplo_compra'])
    _ints(orders, KEYS+['quantidade'], positive=KEYS+['quantidade'])
    stock['data_referencia']=pd.to_datetime(stock.data_referencia,errors='raise').dt.normalize()
    orders['data_chegada']=pd.to_datetime(orders.data_chegada,errors='raise').dt.normalize()
    ref_dates=pd.to_datetime(predictions.data_referencia).dt.normalize().unique()
    if len(ref_dates)!=1 or not (stock.data_referencia==ref_dates[0]).all():
        raise ValueError('A data-base do estoque deve coincidir com a previsão.')
    if stock.duplicated(KEYS).any() or orders.pedido_id.duplicated().any():
        raise ValueError('Estoque por loja/produto ou pedido duplicado.')
    pairs=set(map(tuple,predictions[KEYS].drop_duplicates().to_numpy()))
    if set(map(tuple,stock[KEYS].to_numpy()))!=pairs or not set(map(tuple,orders[KEYS].to_numpy()))<=pairs:
        raise ValueError('Estoque e previsão devem cobrir as mesmas combinações; pedidos precisam de cadastro.')
    if orders.data_chegada.isna().any() or (orders.data_chegada<=pd.Timestamp(ref_dates[0])).any():
        raise ValueError('Pedido em aberto deve ter chegada posterior à data-base.')
    return stock,orders

def plan_replenishment(stock, orders, predictions, products):
    """Retorna plano e trajetória diária por loja/SKU.
    Pedido emitido na data-base chegaria no início de ref + prazo.
    Horizonte de proteção = prazo + intervalo de revisão.
    Otimiza quantidade mínima em múltiplos para evitar saldo negativo após
    chegada e atingir segurança no fim do horizonte, assumindo demanda
    acumulada não atendida (saldo líquido/backlog) e recebimentos pontuais.
    Falta anterior à entrega exige ação operacional separada.
    """
    stock,orders=validate_inventory(stock,orders,predictions)
    costs=products.set_index('produto_id').custo_unitario
    if costs.index.duplicated().any() or not set(stock.produto_id)<=set(costs.index):
        raise ValueError('Cadastro de custos incompleto.')
    costs=pd.to_numeric(costs,errors='raise')
    if not np.isfinite(costs).all() or (costs<0).any():
        raise ValueError('Custos inválidos.')
    pred=predictions.copy()
    pred['data_prevista']=pd.to_datetime(pred.data_prevista).dt.normalize()
    pred['quantidade_prevista']=pd.to_numeric(pred.quantidade_prevista,errors='raise')
    if pred.duplicated(KEYS+['data_prevista']).any() or not np.isfinite(pred.quantidade_prevista).all() or (pred.quantidade_prevista<0).any():
        raise ValueError('Previsão contém duplicidade ou valor inválido.')
    results,paths=[],[]
    for r in stock.itertuples(index=False):
        ref=pd.Timestamp(r.data_referencia)
        h=r.prazo_dias+r.revisao_dias
        end=ref+pd.Timedelta(days=h)
        arrival=ref+pd.Timedelta(days=r.prazo_dias)
        dates=pd.date_range(ref+pd.Timedelta(days=1),end)
        p=pred[(pred.loja_id==r.loja_id)&(pred.produto_id==r.produto_id)].set_index('data_prevista').quantidade_prevista.reindex(dates)
        if p.isna().any(): raise ValueError('Previsão não cobre todo o horizonte de proteção.')
        op=orders[(orders.loja_id==r.loja_id)&(orders.produto_id==r.produto_id)]
        receipts=op.groupby('data_chegada').quantidade.sum().reindex(dates,fill_value=0)
        base=(r.saldo_atual+receipts.cumsum()-p.cumsum()).round(6)
        early=base[base.index<arrival]
        after=base[base.index>=arrival]
        short=base[base < -1e-6]
        risk=early[early < -1e-6]
        # Ensure every post-arrival day is nonnegative and ending balance >= safety.
        gap=max(0.0, -float(after.min()), r.estoque_seguranca-float(base.iloc[-1]))
        quantity=int(max(0,math.ceil((gap-1e-8)/r.multiplo_compra))*r.multiplo_compra)
        proposed=base+(base.index>=arrival)*quantity
        status=URGENT if len(risk) else BUY if quantity else WATCH
        action=ref if status!=WATCH else ref+pd.Timedelta(days=r.revisao_dias)
        results.append(dict(loja_id=r.loja_id,produto_id=r.produto_id,data_referencia=ref,
            saldo_atual=r.saldo_atual,prazo_dias=r.prazo_dias,revisao_dias=r.revisao_dias,
            estoque_seguranca=r.estoque_seguranca,multiplo_compra=r.multiplo_compra,
            chegada_novo_pedido=arrival,fim_protecao=end,demanda_horizonte=round(float(p.sum()),2),
            pedidos_no_horizonte=int(receipts.sum()),pedidos_apos_horizonte=int(op.loc[op.data_chegada>end,'quantidade'].sum()),
            saldo_final_sem=round(float(base.iloc[-1]),2),saldo_final_com=round(float(proposed.iloc[-1]),2),
            quantidade_sugerida=quantity,valor_estimado=round(quantity*float(costs.loc[r.produto_id]),2),
            primeira_falta=short.index[0] if len(short) else pd.NaT,
            falta_antes_entrega=risk.index[0] if len(risk) else pd.NaT,
            maior_deficit_antes_entrega=max(0.0,-float(early.min())) if len(early) else 0.0,
            situacao=status,data_acao=action,proxima_revisao=ref+pd.Timedelta(days=r.revisao_dias)))
        for d in dates:
            paths.append(dict(loja_id=r.loja_id,produto_id=r.produto_id,data=d,
                demanda=float(p.loc[d]),recebimentos=int(receipts.loc[d]),novo_pedido=quantity if d==arrival else 0,
                saldo_sem=round(float(base.loc[d]),2),saldo_com=round(float(proposed.loc[d]),2)))
    plan=pd.DataFrame(results)
    plan['prioridade']=plan.situacao.map(PRIORITY)
    plan=plan.sort_values(['prioridade','falta_antes_entrega','valor_estimado','loja_id','produto_id'],
                         ascending=[True,True,False,True,True],na_position='last').reset_index(drop=True)
    return plan,pd.DataFrame(paths)
