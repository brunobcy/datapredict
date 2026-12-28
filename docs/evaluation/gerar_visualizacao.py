"""Gera a figura do portfólio (requer matplotlib além dos requisitos do MVP)."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.dates as mdates
import numpy as np
R=Path(__file__).resolve().parents[2]
s=pd.read_csv(R/'data/synthetic/vendas_diarias.csv',parse_dates=['data_venda'])
e=pd.read_csv(R/'docs/evaluation/previsao_vs_observado.csv',parse_dates=['data_venda'])
monthly=s.groupby(pd.Grouper(key='data_venda',freq='MS')).receita.sum()/1000000
daily=e.groupby('data_venda')[['quantidade','quantidade_prevista','previsao_ingenua']].sum()
navy='#112844'; dark='#17304c'; blue='#1769c2'; aqua='#0aabaf'; muted='#536c88'; paper='#f3f7fb'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'axes.labelcolor':muted,'xtick.color':muted,'ytick.color':muted,'axes.titlesize':15,'axes.titleweight':'bold'})
fig=plt.figure(figsize=(15.2,8.8),facecolor=paper,dpi=130)
fig.text(.045,.945,'DATAPREDICT  /  VISÃO DE RESULTADOS',fontsize=13,weight='bold',color=blue)
fig.text(.045,.877,'Da venda registrada à decisão de compra',fontsize=29,weight='bold',color=navy)
fig.text(.045,.832,'Mercado Nova Geração  |  Caso fictício  •  Base 100% sintética  •  Avaliação retrospectiva',fontsize=13,color=muted)
def card(x,tag,val,desc):
 ax=fig.add_axes([x,.66,.215,.133]);ax.axis('off');ax.set_facecolor('white')
 from matplotlib.patches import FancyBboxPatch
 ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle='round,pad=0.014,rounding_size=.035',facecolor='white',edgecolor='#dce6f0', linewidth=1,transform=ax.transAxes,clip_on=False))
 ax.text(.07,.79,tag,fontsize=10,color=muted,weight='bold',transform=ax.transAxes)
 ax.text(.07,.38,val,fontsize=24,color=navy,weight='bold',transform=ax.transAxes)
 ax.text(.07,.10,desc,fontsize=10,color=muted,transform=ax.transAxes)
card(.045,'REGISTROS','43.860','Vendas diárias 2024–2025')
card(.278,'ABRANGÊNCIA','2 × 30','Lojas fictícias × produtos')
card(.511,'MAE DA BASELINE','2,78','Unidades por loja/SKU/dia')
card(.744,'WAPE','23,67%','Teste temporal sintético')
ax=fig.add_axes([.07,.19,.397,.35],facecolor='white'); ax.set_title('Receita simulada • por mês',loc='left',pad=16,color=navy)
ax.fill_between(monthly.index,monthly.values,color=blue,alpha=.11)
ax.plot(monthly.index,monthly.values,color=blue,lw=2.7)
ax.set_ylim(0,max(monthly)*1.17);ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,p:f'R$ {v:.1f} mi'.replace('.',',')))
ax.xaxis.set_major_locator(mdates.MonthLocator(interval=4));ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%y'));ax.grid(axis='y',color='#dbe6f0',alpha=.7);ax.tick_params(length=0,pad=7)
ax.text(.0,-.24,'Histórico sintético • 24 meses',transform=ax.transAxes,color=muted,fontsize=11)
a=fig.add_axes([.56,.19,.385,.35],facecolor='white');a.set_title('Teste de demanda • 01–30/dez/2025',loc='left',pad=16,color=navy)
a.plot(daily.index,daily.quantidade,color=navy,lw=2.4,label='Observado sintético')
a.plot(daily.index,daily.quantidade_prevista,color=aqua,lw=2.5,linestyle='--',label='Média de 8 semanas')
a.set_ylabel('Unidades por dia',fontsize=10);a.set_ylim(0,max(daily.quantidade)*1.18);a.xaxis.set_major_locator(mdates.DayLocator(interval=7));a.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m'));a.grid(axis='y',color='#dbe6f0',alpha=.7);a.tick_params(length=0,pad=7)
a.legend(loc='upper center',bbox_to_anchor=(.5,-.20),frameon=False,fontsize=9,ncol=2)
fig.text(.045,.065,'LEITURA: A baseline teve MAE 24,8% menor que a referência ingênua sazonal nesta única janela fictícia.',color=navy,fontsize=12,weight='bold')
fig.text(.045,.03,'Não há ganhos financeiros ou precisão comprovada em empresas reais. Estoque e prazo de entrega ainda são etapas futuras.',color=muted,fontsize=10)
fig.savefig(R/'docs/assets/datapredict-resultado.png',dpi=130,bbox_inches='tight',facecolor=paper,pad_inches=.15)
plt.close(fig)
