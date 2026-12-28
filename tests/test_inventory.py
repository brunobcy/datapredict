from pathlib import Path
import pandas as pd
import numpy as np
import pytest
from src.inventory import *
from src.forecast import predict_next_30_days
DATA=Path(__file__).resolve().parents[1]/'data'/'synthetic'
REF=pd.Timestamp('2025-12-31')

def fixture(balance=15,orders=()):
    stock=pd.DataFrame([[REF,1,1,balance,3,2,10,6]],columns=SNAP_COLS)
    pending=pd.DataFrame([[f'P{i}',1,1,REF+pd.Timedelta(days=d),q] for i,(d,q) in enumerate(orders)],columns=ORDER_COLS)
    pred=pd.DataFrame([[REF,d,1,1,10] for d in pd.date_range('2026-01-01',periods=30)],columns=['data_referencia','data_prevista','loja_id','produto_id','quantidade_prevista'])
    prod=pd.DataFrame({'produto_id':[1],'custo_unitario':[2.5]})
    return stock,pending,pred,prod

def test_manual_no_early_shortage_and_late_order():
    plan,path=plan_replenishment(*fixture(15,[(2,5),(6,50)]))
    r=plan.iloc[0]
    assert r.situacao==BUY and r.quantidade_sugerida==42
    assert r.pedidos_no_horizonte==5 and r.pedidos_apos_horizonte==50
    assert r.saldo_final_sem==-30 and r.saldo_final_com==12 and r.valor_estimado==105
    assert r.data_acao==REF and r.chegada_novo_pedido==pd.Timestamp('2026-01-03')
    assert list(path.saldo_sem)==[5,0,-10,-20,-30]
    assert list(path.saldo_com)==[5,0,32,22,12]

def test_prearrival_shortfall_and_intermediate_minimum():
    plan,path=plan_replenishment(*fixture(0,[(5,50)]))
    r=plan.iloc[0]
    # Final balance alone suggests 12 units, but 42 are required to avoid
    # a deficit on day 4, before a different order arrives on day 5.
    assert r.quantidade_sugerida==42 and r.situacao==URGENT
    assert r.falta_antes_entrega==pd.Timestamp('2026-01-01')
    assert r.maior_deficit_antes_entrega==20
    assert list(path.saldo_com)==[-10,-20,12,2,42]
    assert (path.saldo_com.iloc[2:]>=0).all()
    assert r.saldo_final_com>=r.estoque_seguranca

def test_monitor_and_no_order():
    plan,path=plan_replenishment(*fixture(80))
    r=plan.iloc[0]
    assert r.situacao==WATCH and r.quantidade_sugerida==0 and r.valor_estimado==0
    assert r.data_acao==REF+pd.Timedelta(days=2)
    assert (path.saldo_sem==path.saldo_com).all()

def test_bad_inputs():
    stock,orders,pred,prod=fixture()
    for changes in [{'saldo_atual':-1},{'prazo_dias':0},{'multiplo_compra':0},{'data_referencia':REF-pd.Timedelta(days=1)}]:
        with pytest.raises(ValueError):plan_replenishment(stock.assign(**changes),orders,pred,prod)
    with pytest.raises(ValueError):plan_replenishment(pd.concat([stock,stock]),orders,pred,prod)
    with pytest.raises(ValueError):plan_replenishment(stock,orders,pred.iloc[1:],prod)
    _,o2,_,_=fixture(20,[(1,5)])
    with pytest.raises(ValueError):plan_replenishment(stock,o2.assign(data_chegada=REF),pred,prod)
    with pytest.raises(ValueError):plan_replenishment(stock,o2.assign(data_chegada="NaT"),pred,prod)
    with pytest.raises(ValueError):plan_replenishment(stock,o2.assign(produto_id=999),pred,prod)
    with pytest.raises(ValueError):plan_replenishment(stock,pd.concat([o2,o2]),pred,prod)

def test_full_base_minimal_lot_and_reproducibility():
    sales=pd.read_csv(DATA/'vendas_diarias.csv')
    products=pd.read_csv(DATA/'produtos.csv')
    stock=pd.read_csv(DATA/'estoque_snapshot.csv')
    orders=pd.read_csv(DATA/'pedidos_pendentes.csv')
    g,p=generate_inventory(sales)
    pd.testing.assert_frame_equal(stock,g.assign(data_referencia=g.data_referencia.astype(str)))
    pd.testing.assert_frame_equal(orders,p.assign(data_chegada=p.data_chegada.astype(str)))
    result,path=plan_replenishment(stock,orders,predict_next_30_days(sales),products)
    assert len(result)==60 and len(orders)==24 and len(path)==697
    assert result.situacao.value_counts().to_dict()=={URGENT:22,BUY:22,WATCH:16}
    assert result.quantidade_sugerida.sum()==4750 and result.valor_estimado.sum()==pytest.approx(110988.99)
    assert not result.duplicated(KEYS).any()
    for r in result.itertuples(index=False):
        part=path[(path.loja_id==r.loja_id)&(path.produto_id==r.produto_id)]
        assert len(part)==r.prazo_dias+r.revisao_dias
        assert r.quantidade_sugerida%r.multiplo_compra==0
        assert part.novo_pedido.sum()==r.quantidade_sugerida
        after=part[part.data>=r.chegada_novo_pedido]
        assert (after.saldo_com>=-1e-6).all() and r.saldo_final_com+1e-6>=r.estoque_seguranca
        if r.quantidade_sugerida:
            # one pack less must violate at least one target.
            assert (after.saldo_com-r.multiplo_compra < -1e-6).any() or r.saldo_final_com-r.multiplo_compra < r.estoque_seguranca-1e-6
        early=part[part.data<r.chegada_novo_pedido]
        assert (r.situacao==URGENT)==bool((early.saldo_sem < -1e-6).any())
        assert (early.saldo_sem==early.saldo_com).all()
