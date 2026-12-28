from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from src.analytics import validate_dataset,period_totals,demand_comparison,rank_products,percentage_change
from src.forecast import predict_next_30_days
ROOT=Path(__file__).resolve().parents[1]
@pytest.fixture(scope='module')
def model():
 s=pd.read_csv(ROOT/'data/synthetic/vendas_diarias.csv');l=pd.read_csv(ROOT/'data/synthetic/lojas.csv');p=pd.read_csv(ROOT/'data/synthetic/produtos.csv')
 return validate_dataset(s,l,p),p,l

def test_comparison_month_year_and_missing_history(model):
 s,_,_=model
 a=period_totals(s,date(2025,12,1),date(2025,12,31),'month')
 assert a['comparable']
 assert a['revenue']==pytest.approx(794311.38)
 assert a['previous_revenue']==pytest.approx(772346.41)
 assert a['revenue_pct']==pytest.approx(2.8439272476)
 b=period_totals(s,date(2024,1,1),date(2025,12,31),'equal')
 assert not b['comparable'] and b['revenue_pct'] is None
 assert percentage_change(10,0) is None
 y=period_totals(s,date(2025,1,1),date(2025,12,31),'year')
 assert y["comparable"] and y["previous_start"].date()==date(2024,1,1) and y["previous_end"].date()==date(2024,12,31)

def test_forecast_terms_and_ranking(model):
 s,p,_=model
 pred=predict_next_30_days(s)
 assert len(pred)==1800
 c=demand_comparison(s,pred)
 assert c.previsto.sum()==pytest.approx(21138.12)
 assert c.observado.sum()==21104
 first=rank_products(c,p,'Maior demanda projetada').iloc[0]
 assert first.produto_id==21 and first.previsto==pytest.approx(1172.75) and first.observado==1203
 assert first.variacao_pct==pytest.approx(-2.5145469659)
 up=rank_products(c,p,'Maior aumento projetado')
 down=rank_products(c,p,'Maior queda projetada')
 assert up.variacao_pct.is_monotonic_decreasing and down.variacao_pct.is_monotonic_increasing
 assert np.issubdtype(c.previsto.dtype,np.number)

def test_forecast_data_quality_guards(model):
 s,_,_=model
 with pytest.raises(ValueError,match='horizonte'):predict_next_30_days(s,0)
 with pytest.raises(ValueError,match='horizonte'):predict_next_30_days(s,-1)
 with pytest.raises(ValueError,match='vazio'):predict_next_30_days(s.iloc[:0])
 with pytest.raises(ValueError,match='56 dias'):predict_next_30_days(s.drop(s[(s.loja_id==1)&(s.produto_id==1)].index[-1]))
 # Missing an entire store-product pair is not projected as zero.
 subset=s[~((s.loja_id==2)&(s.produto_id==30))]
 f=predict_next_30_days(subset);assert len(f)==59*30 and not ((f.loja_id==2)&(f.produto_id==30)).any()
 with pytest.raises(ValueError,match='duplicidade'):predict_next_30_days(pd.concat([s,s.iloc[[0]]]))

def test_dataset_invalid_reference_duplicate_and_negative(model):
 s,p,l=model
 x=s.copy();x.loc[x.index[0],'loja_id']=999
 with pytest.raises(ValueError,match='não cadastrado'):validate_dataset(x,l,p)
 x=s.copy();x["quantidade"]=x.quantidade.astype(float);x.loc[x.index[0],'quantidade']=1.5
 with pytest.raises(ValueError,match="inteiras"):validate_dataset(x,l,p)
 with pytest.raises(ValueError,match="inteiras"):predict_next_30_days(x)
 x=s.copy();x.loc[x.index[0],'quantidade']=-1
 with pytest.raises(ValueError,match='não negativas'):validate_dataset(x,l,p)
 with pytest.raises(ValueError,match='duplicadas'):validate_dataset(pd.concat([s,s.iloc[[0]]]),l,p)
