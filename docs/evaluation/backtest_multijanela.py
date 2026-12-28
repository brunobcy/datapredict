"""Auditoria retrospectiva: 12 janelas de 28 dias, sem sobreposição.
Execute da raiz: python docs/evaluation/backtest_multijanela.py
"""
from pathlib import Path
import sys,json
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.forecast import predict_next_30_days
sales=pd.read_csv(ROOT/'data/synthetic/vendas_diarias.csv',parse_dates=['data_venda'])
rows=[]
for start in pd.date_range('2025-01-01','2025-12-01',freq='MS'):
    cut=start-pd.Timedelta(days=1)
    train=sales[sales.data_venda<=cut]
    actual=sales[(sales.data_venda>=start)&(sales.data_venda<start+pd.Timedelta(days=28))]
    pred=predict_next_30_days(train,days=28)
    z=actual.merge(pred,left_on=['data_venda','loja_id','produto_id'],right_on=['data_prevista','loja_id','produto_id'],validate='one_to_one')
    last_week=train[train.data_venda>cut-pd.Timedelta(days=7)].copy()
    last_week['dia_semana']=last_week.data_venda.dt.dayofweek
    z['dia_semana']=z.data_venda.dt.dayofweek
    z=z.merge(last_week[['loja_id','produto_id','dia_semana','quantidade']].rename(columns={'quantidade':'naive'}),on=['loja_id','produto_id','dia_semana'],validate='many_to_one')
    assert len(z)==1680
    a=(z.quantidade_prevista-z.quantidade).abs()
    b=(z.naive-z.quantidade).abs()
    rows.append({'janela':start.strftime('%Y-%m'),'n':len(z),'observado':int(z.quantidade.sum()),'mae_baseline':float(a.mean()),'mae_ingenuo':float(b.mean()),'erro_absoluto_baseline':float(a.sum()),'erro_absoluto_ingenuo':float(b.sum()),'vies':float((z.quantidade_prevista-z.quantidade).mean())})
out=pd.DataFrame(rows)
out.to_csv(Path(__file__).parent/'backtest_12_janelas.csv',index=False)
m=out.erro_absoluto_baseline.sum()/out.n.sum()
n=out.erro_absoluto_ingenuo.sum()/out.n.sum()
result={'janelas':len(out),'dias_por_janela':28,'total_pares':int(out.n.sum()),'mae_baseline':float(m),'mae_ingenuo':float(n),'wape_baseline_pct':float(100*out.erro_absoluto_baseline.sum()/out.observado.sum()),'wape_ingenuo_pct':float(100*out.erro_absoluto_ingenuo.sum()/out.observado.sum()),'reducao_relativa_MAE_pct':float(100*(1-m/n)),'janelas_melhores':int((out.mae_baseline<out.mae_ingenuo).sum())}
(Path(__file__).parent/'metricas_multijanela.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
