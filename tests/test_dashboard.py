from pathlib import Path
from datetime import date
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1]

def item(seq,label): return next(x for x in seq if x.label==label)
def metrics(a):return {m.label:m.value for m in a.metric}
def test_dashboard_journey_and_reset():
    a=AppTest.from_file(str(ROOT/'app/streamlit_app.py'),default_timeout=30).run()
    assert not a.exception
    assert metrics(a)['Receita simulada']=='R$ 794,3 mil'
    assert metrics(a)['Unidades vendidas']=='21.780'
    assert metrics(a)['Demanda estimada (un.)']=='21.138,1'
    assert metrics(a)['Variação esperada']=='+0,16%'
    assert len(a.get('plotly_chart'))==2
    rank=a.dataframe[0].value
    assert rank.iloc[0]['Produto']=='Produto Sintético 021'
    assert rank.iloc[0]['Observado 30d (un.)']==1203
    assert abs(rank.iloc[0]['Projeção 30d (un.)']-1172.75)<.001
    item(a.button,'Abrir análise do produto').click().run()
    assert not a.exception and item(a.radio,'Navegação').value=='Análise por produto'
    assert item(a.selectbox,'Produto para previsão').value==21
    assert metrics(a)['Observado · 30 dias (un.)']=='1.203'
    assert metrics(a)['Projetado · 30 dias (un.)']=='1.172,75'
    assert metrics(a)['Variação esperada']=='-2,51%'
    assert len(a.dataframe[0].value)==30
    item(a.button,'Confira a confiabilidade da previsão').click().run()
    assert item(a.radio,'Navegação').value=='Método e evidências' and not a.exception
    assert metrics(a)['Comparações']=='20.160'
    item(a.button,'← Voltar à análise do produto').click().run()
    assert item(a.selectbox,'Produto para previsão').value==21 and not a.exception
    item(a.selectbox,'Loja').set_value(1).run()
    assert metrics(a)['Projetado · 30 dias (un.)']=='617,40'
    item(a.button,'← Voltar ao ranking').click().run()
    assert item(a.selectbox,'Loja').value==1
    item(a.selectbox,'Intervalo').set_value('Personalizado').run()
    item(a.date_input,'De').set_value(date(2025,6,1)).run()
    item(a.date_input,'Até').set_value(date(2025,6,30)).run()
    assert not a.exception
    before=metrics(a)['Demanda estimada (un.)']
    item(a.date_input,'De').set_value(date(2025,7,1)).run()
    assert any('data inicial' in w.value.lower() for w in a.warning)
    item(a.button,'Restaurar filtros').click().run()
    assert not a.exception and item(a.selectbox,'Loja').value==0 and item(a.selectbox,'Intervalo').value=='Último mês fechado'
    assert metrics(a)['Demanda estimada (un.)']=='21.138,1'

def test_all_calendar_years_and_page_scoping():
    a=AppTest.from_file(str(ROOT/'app/streamlit_app.py'),default_timeout=30).run()
    for store in (0,1,2):
        item(a.selectbox,'Loja').set_value(store).run()
        expected=metrics(a)['Demanda estimada (un.)']
        for period in ('Último mês fechado','2024','2025','Todo o histórico','Personalizado'):
            item(a.selectbox,'Intervalo').set_value(period).run()
            assert not a.exception, (store,period,[x.message for x in a.exception])
            assert metrics(a)['Demanda estimada (un.)']==expected
    item(a.date_input,'De').set_value(date(2025,7,1)).run()
    item(a.date_input,'Até').set_value(date(2025,6,30)).run()
    assert any('data inicial' in w.value.lower() for w in a.warning)
    item(a.radio,'Navegação').set_value('Análise por produto').run()
    assert not a.exception and 'Projetado · 30 dias (un.)' in metrics(a)
    item(a.radio,'Navegação').set_value('Método e evidências').run()
    assert not a.exception and metrics(a)['Comparações']=='20.160'
    item(a.radio,'Navegação').set_value('Visão executiva').run()
    assert any('data inicial' in w.value.lower() for w in a.warning)
    item(a.button,'Restaurar filtros').click().run()
    assert not a.exception and metrics(a)['Receita simulada']=='R$ 794,3 mil'

def test_inventory_journey_and_scope():
    a=AppTest.from_file(str(ROOT/'app/streamlit_app.py'),default_timeout=40).run()
    item(a.button,'Planejar reposição').click().run()
    assert not a.exception and item(a.radio,'Navegação').value=='Estoque e reposição'
    m=metrics(a)
    assert m['Risco antes da entrega']=='22' and m['Compra programada']=='22' and m['Só acompanhar']=='16'
    assert m['Quantidade sugerida']=='312'
    assert len(a.dataframe[0].value)==60
    item(a.selectbox,'Situação').set_value('Acompanhar').run()
    assert not a.exception and len(a.dataframe[0].value)==16
    assert metrics(a)['Quantidade sugerida']=='0'
    item(a.selectbox,'Loja').set_value(1).run()
    assert not a.exception and a.dataframe[0].value['Loja'].eq('Centro').all()
    item(a.selectbox,'Categoria').set_value('Alimentos').run()
    assert not a.exception
    item(a.radio,'Navegação').set_value('Análise por produto').run()
    item(a.selectbox,'Produto para previsão').set_value(21).run()
    item(a.button,'Ver reposição deste produto por loja').click().run()
    assert not a.exception and item(a.selectbox,'Detalhar um item do plano').value==(1,21)
    assert item(a.selectbox,'Situação').value=='Todas as situações'
    item(a.button,'Restaurar filtros').click().run()
    assert not a.exception and item(a.radio,'Navegação').value=='Visão executiva'
