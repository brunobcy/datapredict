"""DataPredict | demanda e reposição simulada por loja/produto."""
from datetime import date
from pathlib import Path
import json
import math
import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.forecast import predict_next_30_days
from src.analytics import validate_dataset, period_totals, percentage_change, demand_comparison, rank_products
from src.inventory import plan_replenishment, URGENT, BUY, WATCH

st.set_page_config(page_title="DataPredict | Inteligência de demanda", page_icon="📊",
                   layout="wide", initial_sidebar_state="auto")

NAVY, BLUE, TEAL, MUTED, GRID, PAPER = "#142D48", "#1565C0", "#0D8F97", "#526C86", "#E1E9F2", "#FFFFFF"
MONTHS = ["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"]
DATA=ROOT/"data"/"synthetic"
OVERVIEW="Visão executiva"
DETAIL="Análise por produto"
QUALITY="Método e evidências"
REPLENISH="Estoque e reposição"

st.markdown("""
<style>
.block-container{padding-top:3.7rem;padding-bottom:2rem;max-width:1500px;}
[data-testid="stSidebar"]{border-right:1px solid #D9E4F0;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:1rem;}
[data-testid="stMetric"]{background:#fff;border:1px solid #D9E4EE;border-radius:10px;padding:.6rem .65rem;}
[data-testid="stMetricLabel"] p{font-weight:600;font-size:.83rem;color:#4D6784;}
[data-testid="stMetricValue"]{font-size:clamp(1.08rem,1.7vw,1.65rem);font-weight:700;color:#142D48;letter-spacing:-.025em;}
.dp-hero{background:linear-gradient(115deg,#0C2748,#164A7B 70%,#0F6D81);border-radius:14px;padding:18px 22px 17px;color:#F5F9FF;}
.dp-eyebrow{font-size:.7rem;font-weight:700;letter-spacing:.11em;color:#C9EAF1;margin:0 0 .25rem;}
.dp-hero h1{font-size:clamp(1.55rem,2.45vw,2.05rem);font-weight:750;color:#fff;line-height:1.2;margin:0;padding:0;letter-spacing:-.035em;}
.dp-hero p{font-size:.9rem;line-height:1.3;color:#E0F0F8;margin:.4rem 0 0;}
.dp-hero .pill{display:inline-block;color:#DCF9FA;border:1px solid #9DDCE2;border-radius:16px;font-size:.67rem;padding:3px 9px;margin-top:.55rem;}
.dp-kpi-head{font-size:.75rem;font-weight:750;color:#4D6784;letter-spacing:.09em;margin:0 0 .25rem;}
.dp-context{font-size:.8rem;color:#526C86;margin:.1rem 0 .65rem;}
.dp-foot{font-size:.78rem;color:#58728E;border-top:1px solid #DCE6F0;padding-top:.7rem;margin-top:1rem;}
@media(max-width:650px){.block-container{padding:3.7rem 1rem 1.8rem;}.dp-hero{padding:16px;}.dp-hero h1{font-size:1.5rem;}.dp-hero p{font-size:.85rem;}}
</style>
""",unsafe_allow_html=True)

def pt(v,d=0):
    if v is None or pd.isna(v): return "—"
    return f"{v:,.{d}f}".translate(str.maketrans(",.",".,"))

def signed_pct(v):
    if v is None or pd.isna(v): return "Sem base comparável"
    return ("+" if v>0 else "")+pt(v,2)+"%"

def brl(v,d=2): return f"R$ {pt(v,d)}"
def compact_brl(v):
    if abs(v)>=1e6:return f"R$ {pt(v/1e6,2)} mi"
    if abs(v)>=1000:return f"R$ {pt(v/1000,1)} mil"
    return brl(v)
def brdate(v): return pd.Timestamp(v).strftime("%d/%m/%Y")
def month(v):
    d=pd.Timestamp(v);return f"{MONTHS[d.month-1]}/{str(d.year)[-2:]}"
def period_text(a,b): return f"{brdate(a)} a {brdate(b)}"
def nice_step(v,desired=4):
    if not np.isfinite(v) or v<=0:return 1
    raw=v/desired
    magnitude=10**math.floor(math.log10(raw))
    return next((n*magnitude for n in [1,2,2.5,5,10] if n*magnitude>=raw),10*magnitude)
def chart(fig,height=260,margins=None):
    fig.update_layout(height=height,margin=margins or dict(l=8,r=12,t=12,b=10),paper_bgcolor=PAPER,plot_bgcolor=PAPER,
        font=dict(family="Arial, sans-serif",size=11,color=MUTED),separators=",.",
        legend=dict(orientation="h",y=1.04,x=0,xanchor="left",yanchor="bottom"),
        hoverlabel=dict(bgcolor=NAVY,font_color="white",bordercolor=NAVY),
        xaxis=dict(showgrid=False,zeroline=False,title=None),yaxis=dict(gridcolor=GRID,zeroline=False,title=None))
    return fig
def show(fig): st.plotly_chart(fig,width="stretch",config={"displayModeBar":False})

@st.cache_data
def read_data(file_stamps):
    sales= pd.read_csv(DATA/"vendas_diarias.csv",parse_dates=["data_venda"])
    products=pd.read_csv(DATA/"produtos.csv")
    stores=pd.read_csv(DATA/"lojas.csv")
    return validate_dataset(sales,stores,products),products,stores

@st.cache_data
def get_prediction(sales):
    return predict_next_30_days(sales)

@st.cache_data
def get_inventory(predictions, products, file_stamps):
    stock=pd.read_csv(DATA/"estoque_snapshot.csv")
    orders=pd.read_csv(DATA/"pedidos_pendentes.csv")
    plan,paths=plan_replenishment(stock,orders,predictions,products)
    return plan,paths,orders

files=["vendas_diarias.csv","lojas.csv","produtos.csv"]
if not all((DATA/f).is_file() for f in files):
    st.error("Base ausente. Execute: python -m src.generate_data")
    st.stop()
try:
    sales,products,stores=read_data(tuple((DATA/f).stat().st_mtime_ns for f in files))
    predictions=get_prediction(sales)
except (ValueError,TypeError,KeyError,OSError,pd.errors.ParserError) as exc:
    st.error(f"Não foi possível preparar a análise: {exc}")
    st.stop()

try:
    inventory,stock_paths,open_orders=get_inventory(predictions,products,tuple((DATA/f).stat().st_mtime_ns for f in ["estoque_snapshot.csv","pedidos_pendentes.csv"]))
    inventory_error=None
except (ValueError,TypeError,KeyError,OSError,pd.errors.ParserError) as exc:
    inventory=stock_paths=open_orders=None
    inventory_error=str(exc)

first=sales.data_venda.min().date()
last=sales.data_venda.max().date()
first_forecast=pd.Timestamp(last)+pd.Timedelta(days=1)
last_forecast=first_forecast+pd.Timedelta(days=29)
recent_start=pd.Timestamp(last)-pd.Timedelta(days=29)
store_names=dict(zip(stores.loja_id,stores.nome))
product_names=dict(zip(products.produto_id,products.nome))
default_product=sorted(product_names)[0]
last_complete=pd.Timestamp(last) if pd.Timestamp(last).is_month_end else pd.Timestamp(last)-pd.offsets.MonthEnd(1)
month_begin=last_complete.replace(day=1)
period_options=["Último mês fechado"] if month_begin.date()>=first else []
period_options += [str(y) for y in sorted(sales.data_venda.dt.year.unique(),reverse=True)
    if first<=pd.Timestamp(f"{y}-01-01").date() and last>=pd.Timestamp(f"{y}-12-31").date()]
period_options += ["Todo o histórico","Personalizado"]
default_period=period_options[0]
ss=st.session_state
for key,value in {"navigation":OVERVIEW,"store_id":0,"period":default_period,"selected_product":default_product,
                  "ranking_criterion":"Maior demanda projetada","from_date":first,"to_date":last}.items():
    if key not in ss:ss[key]=value

def open_product(p):
    ss.selected_product=int(p);ss.product_choice=int(p);ss.navigation=DETAIL
def go_page(page):
    ss.navigation=page
def open_replenishment(product=None):
    ss.repl_hint=product
    ss.navigation=REPLENISH
    ss.repl_status="Todas as situações"
    ss.repl_category="Todas as categorias"
def select_repl_row():
    key=ss.get("repl_table_key")
    rows=ss.get(key,{}).get("selection",{}).get("rows",[])
    pairs=ss.get("repl_pairs",[])
    if rows and 0<=rows[0]<len(pairs):
        ss.repl_pair=pairs[rows[0]]
        ss.repl_epoch=ss.get("repl_epoch",0)+1
def update_selected_product():
    ss.selected_product=int(ss.product_choice)
def reset_filters():
    ss.store_id=0;ss.period=default_period;ss.from_date=first;ss.to_date=last
    ss.ranking_criterion="Maior demanda projetada"
    ss.selected_product=default_product;ss.product_choice=default_product;ss.navigation=OVERVIEW
    # Change widget identity so an old row selection cannot trigger navigation.
    ss.rank_epoch=ss.get("rank_epoch",0)+1
    ss.repl_status="Todas as situações"
    ss.repl_category="Todas as categorias"
    ss.pop("repl_pair",None)
    ss.pop("repl_hint",None)
    ss.repl_epoch=ss.get("repl_epoch",0)+1

def rank_selected():
    key=ss.get("rank_widget_key")
    state=ss.get(key,{}) if key else {}
    rows=state.get("selection",{}).get("rows",[])
    ids=ss.get("rank_product_ids",[])
    if rows and 0<=rows[0]<len(ids):
        open_product(ids[rows[0]])
        ss.rank_epoch=ss.get("rank_epoch",0)+1

st.sidebar.markdown("## DataPredict")
st.sidebar.caption("Demanda e reposição")
navigation=st.sidebar.radio("Navegação",[OVERVIEW,REPLENISH,DETAIL,QUALITY],key="navigation")
st.sidebar.divider()
store=st.sidebar.selectbox("Loja",[0]+sorted(store_names),format_func=lambda x:"Todas as lojas" if x==0 else store_names[x],key="store_id",disabled=navigation==QUALITY)
store_title="Todas as lojas" if store==0 else store_names[store]
st.sidebar.markdown("#### Período histórico")
period=st.sidebar.selectbox("Intervalo",period_options,key="period",disabled=navigation!=OVERVIEW)
if period=="Último mês fechado": start,end,mode=month_begin.date(),last_complete.date(),"month"
elif period.isdigit(): start,end,mode=date(int(period),1,1),date(int(period),12,31),"year"
elif period=="Personalizado":
    start=st.sidebar.date_input("De",min_value=first,max_value=last,key="from_date",disabled=navigation!=OVERVIEW)
    end=st.sidebar.date_input("Até",min_value=first,max_value=last,key="to_date",disabled=navigation!=OVERVIEW)
    mode="equal"
else:start,end,mode=first,last,"equal"
st.sidebar.caption("Período altera apenas o histórico. Demanda e reposição têm data-base fixa; não são previsões atuais.")
st.sidebar.button("Restaurar filtros",on_click=reset_filters,width="stretch")
st.sidebar.divider()
st.sidebar.caption("Bruno Ferreira Moreira · case acadêmico 2026. Mercado Nova Geração, empresa fictícia. Dados 100% sintéticos.")
st.sidebar.markdown("[LinkedIn do autor](https://www.linkedin.com/in/bruno-moreira-b839291b1/)")
if start>end and navigation==OVERVIEW:
    st.warning("A data inicial deve ser menor ou igual à data final.")
    st.stop()

selected=sales if store==0 else sales[sales.loja_id==store]
pred=predictions if store==0 else predictions[predictions.loja_id==store]
comparison=demand_comparison(selected,pred)
projected=float(comparison.previsto.sum())
observed=float(comparison.observado.sum()) if comparison.observado.notna().all() else None
delta=percentage_change(projected,observed)

def header(title,subtitle):
    st.markdown(f"""
    <div class="dp-hero"><div class="dp-eyebrow">DATAPREDICT · INTELIGÊNCIA DE DEMANDA</div><h1>{title}</h1>
    <p>{subtitle}</p><span class="pill">CASE ACADÊMICO · DADOS 100% SINTÉTICOS</span></div>""",unsafe_allow_html=True)

if navigation==OVERVIEW:
    historical=selected[selected.data_venda.between(pd.Timestamp(start),pd.Timestamp(end))]
    hist_total=period_totals(selected,start,end,mode)
    header("Da venda registrada à decisão de compra","Entenda o histórico, compare os horizontes e investigue os produtos que merecem atenção.")
    st.caption(f"Loja: {store_title}  |  Corte da base: {brdate(last)}")
    hist_col, pred_col=st.columns(2,gap="medium")
    with hist_col:
        with st.container(border=True):
            st.markdown('<div class="dp-kpi-head">01 · HISTÓRICO DE VENDAS</div>',unsafe_allow_html=True)
            st.caption(period_text(start,end))
            k1,k2=st.columns(2)
            k1.metric("Receita simulada",compact_brl(hist_total["revenue"]),border=False)
            k2.metric("Unidades vendidas",pt(hist_total["units"]),border=False)
            st.caption(f"Receita exata: {brl(hist_total['revenue'])} · {pt(hist_total['products'])} produtos analisados")
            if hist_total["comparable"]:
                st.markdown(f"**{signed_pct(hist_total['revenue_pct'])}** em receita · **{signed_pct(hist_total['units_pct'])}** em unidades")
                st.caption(f"vs. {period_text(hist_total['previous_start'],hist_total['previous_end'])} ({'mês anterior' if mode=='month' else 'ano anterior' if mode=='year' else 'período imediatamente anterior de igual duração'}).")
            else:
                st.caption("Sem base anterior completa para comparação.")
    with pred_col:
        with st.container(border=True):
            st.markdown('<div class="dp-kpi-head">02 · PROJEÇÃO SIMULADA</div>',unsafe_allow_html=True)
            st.caption(period_text(first_forecast,last_forecast))
            k1,k2=st.columns(2)
            k1.metric("Demanda estimada (un.)",pt(projected,1),border=False)
            k2.metric("Variação esperada",signed_pct(delta),border=False)
            st.caption(f"Histórico comparável: {pt(observed)} unidades · {period_text(recent_start,last)}")
            st.markdown("**Corte fixo:** projeção baseada em vendas anteriores ao horizonte.")
            st.caption("Alterar o filtro histórico não recalcula essa projeção. Não representa quantidade a comprar.")
    if inventory is not None:
        scoped=inventory if store==0 else inventory[inventory.loja_id==store]
        urgent=int((scoped.situacao==URGENT).sum())
        buy=int((scoped.situacao==BUY).sum())
        st.markdown("#### O que merece sua atenção")
        with st.container(border=True):
            c1,c2=st.columns([2.2,1])
            c1.markdown(f"**{urgent} itens com risco de falta antes da entrega** · {buy} itens para compra programada (contagem por loja/produto).")
            c1.caption("Cenário histórico simulado. Considere cada loja separadamente e valide fornecedores e saldos.")
            c2.button("Planejar reposição",on_click=open_replenishment,type="primary",width="stretch")
    elif inventory_error:
        st.warning("Planejamento de estoque indisponível. Consulte Estoque e reposição para instruções.")
    left,right=st.columns([1.2,1],gap="medium")
    with left:
        with st.container(border=True):
            st.markdown("##### Evolução da receita")
            span=(pd.Timestamp(end)-pd.Timestamp(start)).days+1
            if span<=93:
                groups=historical.groupby("data_venda",as_index=False).receita.sum()
                groups["label"]=groups.data_venda.dt.strftime("%d/%m")
                st.caption("Receita simulada diária · período selecionado")
            else:
                groups=historical.assign(data_venda=historical.data_venda.dt.to_period("M").dt.to_timestamp()).groupby("data_venda",as_index=False).receita.sum()
                groups["label"]=groups.data_venda.map(month)
                st.caption("Receita simulada mensal · período selecionado")
            fig=go.Figure(go.Scatter(x=groups.label,y=groups.receita,mode="lines+markers",line=dict(color=BLUE,width=2.8),
                marker=dict(color=BLUE,size=5),fill="tozeroy",fillcolor="rgba(21,101,192,.08)",
                customdata=[brl(x) for x in groups.receita],hovertemplate="%{x}<br><b>%{customdata}</b><extra></extra>"))
            chart(fig)
            step=max(1,(len(groups)+7)//8)
            fig.update_xaxes(tickvals=groups.label.iloc[::step].tolist(),tickangle=0)
            step_y=nice_step(float(groups.receita.max()) if not groups.empty else 0)
            ticks=[i*step_y for i in range(6)]
            fig.update_yaxes(rangemode="tozero",tickvals=ticks,ticktext=[f"R$ {pt(x/1000)} mil" if x>=1000 else brl(x,0) for x in ticks])
            show(fig)
    with right:
        with st.container(border=True):
            st.markdown("##### Projeção por categoria")
            st.caption(f"Unidades estimadas · {period_text(first_forecast,last_forecast)}")
            cat=pred.merge(products[["produto_id","categoria"]],on="produto_id",validate="many_to_one").groupby("categoria",as_index=False).quantidade_prevista.sum().sort_values("quantidade_prevista")
            fig=go.Figure(go.Bar(x=cat.quantidade_prevista,y=cat.categoria,orientation="h",marker_color=TEAL,
                text=[pt(x,0) for x in cat.quantidade_prevista],textposition="outside",cliponaxis=False,
                hovertemplate="%{y}<br><b>%{text} unidades</b><extra></extra>"))
            chart(fig,260,dict(l=6,r=27,t=12,b=10))
            max_v=float(cat.quantidade_prevista.max())
            k=nice_step(max_v*1.2)
            vals=[k*i for i in range(6)]
            fig.update_xaxes(range=[0,max_v*1.27],showgrid=True,gridcolor=GRID,tickvals=vals,ticktext=[pt(v) for v in vals])
            fig.update_yaxes(showgrid=False,automargin=True)
            show(fig)
    st.markdown("#### 03 · Produtos para investigar")
    st.caption(f"Comparação do volume previsto com os 30 dias observados de {period_text(recent_start,last)}. Ranking de análise, não urgência de compra.")
    criterion=st.selectbox("Ordenar por",["Maior demanda projetada","Maior aumento projetado","Maior queda projetada"],key="ranking_criterion")
    ranking=rank_products(comparison,products,criterion,n=10)
    ss.rank_product_ids=ranking.produto_id.astype(int).tolist()
    # Table row selection callback receives original (not visible-sort) positional indices.
    ss.rank_widget_key=f"ranking_{store}_{criterion}_{ss.get('rank_epoch',0)}"
    tab=ranking[["nome","categoria","observado","previsto","variacao_pct"]].rename(columns={
            "nome":"Produto","categoria":"Categoria","observado":"Observado 30d (un.)","previsto":"Projeção 30d (un.)","variacao_pct":"Variação (%)"})
    tab.insert(0,"Posição",range(1,len(tab)+1))
    styled=tab.style.format({"Observado 30d (un.)":lambda x:pt(x),"Projeção 30d (un.)":lambda x:pt(x,2),"Variação (%)":lambda x:signed_pct(x)},na_rep="—")
    st.caption("Selecione a linha de um produto para abrir sua análise detalhada. As colunas numéricas podem ser ordenadas.")
    st.dataframe(styled,width="stretch",height=420,hide_index=True,key=ss.rank_widget_key,on_select=rank_selected,selection_mode="single-row")
    # Explicit accessible alternative to selection in canvas-based table.
    if not ranking.empty:
        top=ranking.iloc[0]
        st.markdown(f"**Primeiro item do ranking:** {top.nome} · {pt(top.previsto,2)} unidades projetadas · {signed_pct(top.variacao_pct)} frente aos 30 dias observados.")
        c1,c2=st.columns([2,1])
        fallback=c1.selectbox("Abrir um produto do ranking",ss.rank_product_ids,format_func=lambda v:product_names[v],key=f"fallback_{store}_{criterion}")
        c2.markdown("<br>",unsafe_allow_html=True)
        c2.button("Abrir análise do produto",on_click=open_product,args=(fallback,),type="primary",width="stretch")
    st.info("**Próximo passo:** planejar reposição considerando o saldo, os pedidos pendentes, o prazo de entrega e o estoque de segurança de cada loja.")
    st.button("Ver plano de reposição",on_click=open_replenishment,type="primary")

elif navigation==REPLENISH:
    header("O que, quanto e quando comprar?","Planejamento de reposição por loja e produto, com base no saldo, na demanda e no prazo de entrega.")
    st.caption(f"{store_title} · Data-base {brdate(last)} no cenário fictício · Simulação retrospectiva, não recomendação para hoje.")
    if inventory is None:
        st.error(f"Não foi possível preparar estoque e pedidos: {inventory_error}")
        st.info("Execute: python -m src.generate_inventory")
        st.stop()
    scoped=inventory if store==0 else inventory[inventory.loja_id==store]
    scoped=scoped.merge(products[["produto_id","nome","categoria"]],on="produto_id",validate="many_to_one")
    short_names={i:n.replace("Mercado Nova Geração ","") for i,n in store_names.items()}
    scoped["Loja"]=scoped.loja_id.map(short_names)
    cats=["Todas as categorias"]+sorted(scoped.categoria.unique())
    c1,c2=st.columns(2)
    category=c1.selectbox("Categoria",cats,key="repl_category")
    status=c2.selectbox("Situação",["Todas as situações",URGENT,BUY,WATCH],key="repl_status")
    base=scoped if category==cats[0] else scoped[scoped.categoria==category]
    # Summary cards follow store/category; status only narrows the list.
    urgent=int((base.situacao==URGENT).sum())
    buy=int((base.situacao==BUY).sum())
    watch=int((base.situacao==WATCH).sum())
    st.caption("Indicadores: loja e categoria selecionadas. O filtro de situação afeta apenas o plano abaixo. Cada item representa uma combinação loja × produto.")
    k1,k2,k3,k4=st.columns(4)
    k1.metric("Risco antes da entrega",pt(urgent),border=True)
    k2.metric("Compra programada",pt(buy),border=True)
    k3.metric("Só acompanhar",pt(watch),border=True)
    k4.metric("Valor estimado dos pedidos",compact_brl(float(base.valor_estimado.sum())),border=True)
    st.caption(f"Total de {pt(base.quantidade_sugerida.sum())} unidades sugeridas em {pt((base.quantidade_sugerida>0).sum())} item(ns) · valor exato {brl(float(base.valor_estimado.sum()))}. Custos fictícios, sem frete/impostos.")
    if urgent:
        st.warning(f"**Ação prioritária na data-base:** {urgent} item(ns) podem faltar antes do prazo normal. Avalie antecipar pedidos, entrega emergencial ou transferência viável. O pedido sugerido no plano normal não elimina essa falta antecipada.")
    else:
        st.info("Nenhuma falta antecipada estimada neste recorte. Confira as sugestões e a próxima revisão.")
    filtered=base if status=="Todas as situações" else base[base.situacao==status]
    st.markdown("#### Plano de compra por loja")
    st.caption("Prioridade: primeiro os riscos de falta antecipada (data mais próxima), depois compras programadas e acompanhamento. Não há compensação automática de estoques entre lojas. Clique em uma linha ou selecione um item abaixo para ver a justificativa.")
    if filtered.empty:
        st.info("Nenhum item nesta situação para a loja e categoria selecionadas.")
    else:
        def dformat(v):return "—" if pd.isna(v) else brdate(v)
        tab=filtered[["Loja","nome","situacao","saldo_atual","quantidade_sugerida","data_acao","falta_antes_entrega","chegada_novo_pedido","valor_estimado"]].copy()
        tab["chegada_novo_pedido"]=tab["chegada_novo_pedido"].where(tab.quantidade_sugerida>0)
        tab=tab.rename(columns={"nome":"Produto","situacao":"Ação","saldo_atual":"Saldo (un.)",
            "quantidade_sugerida":"Comprar (un.)","data_acao":"Agir em","falta_antes_entrega":"Falta antes da entrega",
            "chegada_novo_pedido":"Chegada normal","valor_estimado":"Custo estimado"})
        # Dates are ISO in internal dataframe; format via Streamlit date columns.
        ss.repl_pairs=list(zip(filtered.loja_id.astype(int),filtered.produto_id.astype(int)))
        ss.repl_table_key=f"repl_table_{store}_{category}_{status}_{ss.get('repl_epoch',0)}"
        st.dataframe(tab.style.format({"Custo estimado":brl}),hide_index=True,width="stretch",height=360,
            key=ss.repl_table_key,on_select=select_repl_row,selection_mode="single-row",
            column_config={"Agir em":st.column_config.DateColumn(format="DD/MM/YYYY"),
                "Falta antes da entrega":st.column_config.DateColumn(format="DD/MM/YYYY"),
                "Chegada normal":st.column_config.DateColumn(format="DD/MM/YYYY")})
        hint=ss.pop("repl_hint",None)
        if hint is not None:
            found=next((v for v in ss.repl_pairs if v[1]==hint),None)
            if found:ss.repl_pair=found
        if ss.get("repl_pair") not in ss.repl_pairs:ss.repl_pair=ss.repl_pairs[0]
        pair=st.selectbox("Detalhar um item do plano",ss.repl_pairs,
            format_func=lambda v:f"{short_names[v[0]]} · {product_names[v[1]]}",key="repl_pair")
        row=filtered[(filtered.loja_id==pair[0])&(filtered.produto_id==pair[1])].iloc[0]
        timeline=stock_paths[(stock_paths.loja_id==pair[0])&(stock_paths.produto_id==pair[1])]
        st.markdown(f"#### {product_names[pair[1]]} · Loja {short_names[pair[0]]}")
        with st.container(border=True):
            if row.situacao==URGENT:
                st.warning(f"**Agir na data-base ({brdate(row.data_acao)}):** a falta pode começar em {brdate(row.falta_antes_entrega)}, antes da chegada normal de {brdate(row.chegada_novo_pedido)}. Negocie uma antecipação; déficit líquido máximo antes da entrega: {pt(row.maior_deficit_antes_entrega,2)} un.")
            elif row.situacao==BUY:
                st.info(f"**Programar compra em {brdate(row.data_acao)}** para chegada normal prevista em {brdate(row.chegada_novo_pedido)}.")
            else:
                st.success(f"**Não comprar no momento da simulação.** Reavaliar em {brdate(row.data_acao)} ou antes se as condições mudarem.")
            a,b,c,d=st.columns(4)
            a.metric("Saldo disponível",pt(row.saldo_atual),border=False)
            b.metric("Demanda no horizonte",pt(row.demanda_horizonte,2),border=False)
            c.metric("Quantidade sugerida",pt(row.quantidade_sugerida),border=False)
            d.metric("Custo estimado",brl(row.valor_estimado),border=False)
            st.caption(f"Prazo: {row.prazo_dias} dias · revisão: {row.revisao_dias} dias · horizonte: {row.prazo_dias+row.revisao_dias} dias (até {brdate(row.fim_protecao)}) · segurança: {row.estoque_seguranca} un. · embalagem: múltiplo de {row.multiplo_compra}.")
            st.markdown(f"**Explicação:** {pt(row.saldo_atual)} un. disponíveis + {pt(row.pedidos_no_horizonte)} un. em pedidos com chegada no horizonte. A demanda estimada é de {pt(row.demanda_horizonte,2)} un.; ao fim do horizonte o saldo líquido sem novo pedido é {pt(row.saldo_final_sem,2)} un. e com o pedido proposto é {pt(row.saldo_final_com,2)} un.")
            if row.pedidos_apos_horizonte:
                st.caption(f"{pt(row.pedidos_apos_horizonte)} un. previstas para chegar após o horizonte não entram no cálculo.")
            if row.quantidade_sugerida:
                st.caption(f"Estimativa de compra: {pt(row.quantidade_sugerida)} un., arredondadas para o múltiplo de embalagem, com recebimento normal em {brdate(row.chegada_novo_pedido)}; reavaliar em {brdate(row.proxima_revisao)}.")
        with st.container(border=True):
            st.markdown("##### Como o saldo pode evoluir")
            st.caption("Saldo líquido estimado ao fim de cada dia. Valores negativos representam demanda acumulada não atendida; não são estoque físico negativo.")
            x=[pd.Timestamp(row.data_referencia)]+timeline.data.tolist()
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=x,y=[row.saldo_atual]+timeline.saldo_sem.tolist(),name="Sem novo pedido",line=dict(color=MUTED,dash="dash",width=2.4),mode="lines+markers",hovertemplate="%{x|%d/%m/%Y}<br>%{y:.2f} un.<extra></extra>"))
            fig.add_trace(go.Scatter(x=x,y=[row.saldo_atual]+timeline.saldo_com.tolist(),name="Com pedido sugerido",line=dict(color=TEAL,width=3),mode="lines+markers",hovertemplate="%{x|%d/%m/%Y}<br>%{y:.2f} un.<extra></extra>"))
            fig.add_hline(y=0,line_color="#9C3D10",line_dash="dot",annotation_text="Limite de falta",annotation_position="bottom right")
            fig.add_hline(y=row.estoque_seguranca,line_color=BLUE,line_dash="dot",annotation_text="Estoque de segurança")
            if row.quantidade_sugerida:
                fig.add_vline(x=pd.Timestamp(row.chegada_novo_pedido).timestamp()*1000,line_dash="dot",line_color=TEAL)
                fig.add_annotation(x=pd.Timestamp(row.chegada_novo_pedido).timestamp()*1000,y=1,yref="paper",text="Chegada normal",showarrow=False,xanchor="left",font=dict(color=TEAL,size=10))
            chart(fig,315,dict(l=8,r=12,t=38,b=12))
            fig.update_xaxes(tickformat="%d/%m",dtick="172800000")
            fig.update_yaxes(title="Unidades")
            show(fig)
        past_orders=open_orders[(open_orders.loja_id==pair[0])&(open_orders.produto_id==pair[1])]
        if not past_orders.empty:
            st.markdown("##### Pedidos já em aberto (simulados)")
            orders_display=past_orders[["pedido_id","data_chegada","quantidade"]].copy()
            orders_display["data_chegada"]=pd.to_datetime(orders_display.data_chegada).dt.strftime("%d/%m/%Y")
            st.dataframe(orders_display.rename(columns={"pedido_id":"Pedido","data_chegada":"Chegada prevista","quantidade":"Unidades"}),hide_index=True,width="stretch")
        else:st.caption("Nenhum pedido em aberto neste item.")
        exp=filtered.drop(columns=["prioridade"]).copy()
        exp["Loja"]=exp.loja_id.map(store_names)
        for col in ["data_referencia","chegada_novo_pedido","fim_protecao","primeira_falta","falta_antes_entrega","data_acao","proxima_revisao"]:
            if col=="chegada_novo_pedido":exp[col]=exp[col].where(exp.quantidade_sugerida>0)
            exp[col]=exp[col].map(dformat)
        st.download_button("Baixar plano de reposição (CSV)",exp.to_csv(index=False,sep=";",decimal=",").encode("utf-8-sig"),
            file_name="datapredict_plano_reposicao.csv",mime="text/csv")
        st.caption("Exporta todos os itens da lista filtrada. Nenhuma ordem de compra é emitida.")
    with st.expander("Como calculamos quanto comprar?"):
        st.markdown("**Regra de negócio:** prazo normal de entrega + dias até a próxima revisão definem o horizonte. Debita-se a demanda diária estimada, creditam-se apenas os pedidos que chegaram naquele dia. Calcula-se a menor quantidade em múltiplos de compra que evita déficit líquido a partir da entrega normal e alcança o estoque de segurança ao fim do horizonte. Se a falta ocorrer antes da entrega, o pedido normal não a resolve: é preciso atuar separadamente.")
        st.caption("Hipóteses: recebimento no início do dia, demanda no decorrer do dia, demanda não atendida acumulada como saldo líquido negativo, sem restrição de caixa e sem transferências entre lojas. Previsão pontual não garante resultado real.")
    st.button("← Voltar à visão executiva",on_click=go_page,args=(OVERVIEW,))

elif navigation==DETAIL:
    header("Investigue a demanda de um produto","Compare o histórico equivalente com a estimativa do mesmo horizonte.")
    st.caption(f"{store_title} · Referência {brdate(last)} · Projeção {period_text(first_forecast,last_forecast)}")
    st.button("← Voltar ao ranking",on_click=go_page,args=(OVERVIEW,))
    if "product_choice" not in ss or ss.product_choice not in product_names:
        ss.product_choice=ss.selected_product if ss.selected_product in product_names else default_product
    product=st.selectbox("Produto para previsão",sorted(product_names),format_func=lambda i:product_names[i],key="product_choice",on_change=update_selected_product)
    ss.selected_product=product
    pcomp=comparison[comparison.produto_id==product]
    if pcomp.empty:
        st.warning("Não há dados suficientes para prever este produto na loja escolhida.")
        st.stop()
    comp=pcomp.iloc[0]
    past=selected[(selected.produto_id==product)&selected.data_venda.between(recent_start,pd.Timestamp(last))].groupby("data_venda",as_index=False).quantidade.sum()
    chosen=pred[pred.produto_id==product]
    daily=chosen.groupby("data_prevista",as_index=False).quantidade_prevista.sum()
    st.markdown(f"#### {product_names[product]}")
    c1,c2,c3=st.columns(3)
    c1.metric("Observado · 30 dias (un.)",pt(comp.observado),border=True)
    c2.metric("Projetado · 30 dias (un.)",pt(comp.previsto,2),border=True)
    c3.metric("Variação esperada",signed_pct(comp.variacao_pct),border=True)
    st.caption(f"Comparação: {period_text(recent_start,last)} vs. {period_text(first_forecast,last_forecast)}. O recorte histórico da visão executiva não altera essa análise.")
    with st.container(border=True):
        st.markdown("##### Histórico e demanda projetada")
        st.caption("Série observada (azul) e projeção (verde-azulado tracejado); corte marcado entre os dois horizontes.")
        dates=list(past.data_venda.map(brdate))+list(daily.data_prevista.map(brdate))
        if len(past):
            xpast=past.data_venda.map(brdate);xfut=daily.data_prevista.map(brdate)
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=xpast,y=past.quantidade,mode="lines+markers",line=dict(color=BLUE,width=2.5),name="Observado sintético",customdata=[pt(x) for x in past.quantidade],hovertemplate="%{x}<br>%{customdata} un.<extra></extra>"))
            fig.add_trace(go.Scatter(x=xfut,y=daily.quantidade_prevista,mode="lines+markers",line=dict(color=TEAL,width=2.8,dash="dash"),name="Projeção",customdata=[pt(x,2) for x in daily.quantidade_prevista],hovertemplate="%{x}<br>%{customdata} un.<extra></extra>"))
            chart(fig,330,dict(l=12,r=12,t=35,b=12))
            fig.update_xaxes(categoryorder="array",categoryarray=dates,tickvals=dates[::10],tickangle=0)
            fig.update_yaxes(rangemode="tozero",title="Unidades / dia")
            fig.add_vline(x=brdate(first_forecast),line_dash="dot",line_color=MUTED)
            show(fig)
    interpretation="Este produto tem projeção diferente do volume observado." if pd.notna(comp.variacao_pct) else "O histórico comparável está incompleto ou teve demanda zero; variação percentual não calculada."
    if pd.notna(comp.variacao_pct):
        if comp.variacao_pct>0:interpretation=f"A demanda projetada aumentou {pt(comp.variacao_pct,2)}% frente ao histórico equivalente."
        elif comp.variacao_pct<0:interpretation=f"A demanda projetada diminuiu {pt(abs(comp.variacao_pct),2)}% frente ao histórico equivalente."
        else:interpretation="A demanda projetada permanece estável frente ao histórico equivalente."
    st.info(f"**Leitura gerencial:** {interpretation} A checagem de estoque e prazo de entrega é necessária antes de decidir a reposição.")
    st.button("Ver reposição deste produto por loja",on_click=open_replenishment,args=(int(product),),type="primary")
    st.button("Confira a confiabilidade da previsão",on_click=go_page,args=(QUALITY,),type="secondary")
    st.markdown("##### Previsão consultável e exportação")
    df=pd.DataFrame({"Data":daily.data_prevista.map(brdate),"Loja":store_title,"Produto":product_names[product],"Quantidade prevista (un.)":daily.quantidade_prevista})
    st.dataframe(df.style.format({"Quantidade prevista (un.)":lambda v:pt(v,2)}),width="stretch",hide_index=True,height=300)
    exp=chosen[["data_referencia","data_prevista","loja_id","produto_id","quantidade_prevista"]].copy()
    exp["loja"]=exp.loja_id.map(store_names);exp["produto"]=exp.produto_id.map(product_names)
    for field in ["data_referencia","data_prevista"]:exp[field]=pd.to_datetime(exp[field]).dt.strftime("%d/%m/%Y")
    csv=exp[["data_referencia","data_prevista","loja","produto","quantidade_prevista"]].to_csv(index=False,sep=";",decimal=",").encode("utf-8-sig")
    st.download_button("Baixar previsão em CSV",csv,file_name="datapredict_previsao.csv",mime="text/csv")
    st.caption("CSV mantém o grão dia/loja/produto. Estimativas fracionárias não são quantidades de pedido.")

else:
    header("Confiabilidade e método da previsão","Valide a referência antes de transformar uma estimativa em ação.")
    st.caption("Avaliação fixa da base sintética de 2025; os filtros de loja e histórico não alteram estes resultados.")
    st.button("← Voltar à análise do produto",on_click=go_page,args=(DETAIL,))
    st.markdown("#### 04 · Evidências de avaliação")
    mf=ROOT/"docs/evaluation/metricas_multijanela.json";ef=ROOT/"docs/evaluation/backtest_12_janelas.csv"
    if mf.exists() and ef.exists():
        metrics=json.loads(mf.read_text(encoding="utf-8"));back=pd.read_csv(ef)
        c1,c2,c3,c4=st.columns(4)
        c1.metric("Janelas de teste",pt(metrics["janelas"]),border=True)
        c2.metric("Comparações",pt(metrics["total_pares"]),border=True)
        c3.metric("MAE da baseline",pt(metrics["mae_baseline"],2),border=True)
        c4.metric("WAPE da baseline",pt(metrics["wape_baseline_pct"],2)+"%",border=True)
        with st.container(border=True):
            st.markdown("##### Comparação do erro absoluto médio")
            st.caption("12 janelas não sobrepostas de 28 dias, usando somente o histórico anterior a cada corte; menor MAE significa menor erro médio.")
            labels=[month(x+"-01") for x in back.janela]
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=labels,y=back.mae_baseline,name="Média de 8 semanas",mode="lines+markers",line=dict(color=TEAL,width=3),hovertemplate="%{x}: %{y:.2f} un.<extra></extra>"))
            fig.add_trace(go.Scatter(x=labels,y=back.mae_ingenuo,name="Referência sazonal simples",mode="lines+markers",line=dict(color=MUTED,width=2,dash="dash"),hovertemplate="%{x}: %{y:.2f} un.<extra></extra>"))
            chart(fig,300,dict(l=10,r=10,t=35,b=10));fig.update_yaxes(rangemode="tozero",title="MAE (un.)");show(fig)
        st.success(f"Na base sintética, o MAE agregado da baseline foi {pt(metrics['reducao_relativa_MAE_pct'],2)}% menor que o da referência ingênua.")
        bias=back.loc[back.vies.idxmin()]
        st.markdown(f"**Viés:** em {bias.janela}, a diferença média (previsão menos observado) foi {pt(bias.vies,2)} unidade por loja/produto/dia. A subestimação ou superestimação merece análise de sazonalidade.")
    else:
        st.info("Arquivos de avaliação ausentes. Gere-os com python docs/evaluation/backtest_multijanela.py.")
    st.markdown("##### O que significam os indicadores?")
    st.markdown("**MAE:** média do erro absoluto por dia, loja e produto. **WAPE:** soma dos erros absolutos dividida pelo total das quantidades observadas. WAPE não é taxa de acerto.")
    st.warning("Dados sintéticos, método estatístico simples e nenhuma validação em negócio real. As quantidades de reposição são simulações baseadas em parâmetros fictícios, não pedidos reais nem garantia de disponibilidade.")
    st.caption("O painel lê CSVs locais. Modelo SQL de vendas e carregamento PostgreSQL foram auditados localmente. Estoque e pedidos são arquivos CSV; Supabase remoto e Power BI não estão nesta versão.")

st.markdown('<div class="dp-foot">DataPredict · Protótipo acadêmico de Bruno Ferreira Moreira · Dados exclusivamente sintéticos.</div>',unsafe_allow_html=True)
