"""Gera arquivos de estoque e pedidos 100% fictícios para a data-base."""
from pathlib import Path
import pandas as pd
from src.inventory import generate_inventory
ROOT=Path(__file__).resolve().parents[1]/'data'/'synthetic'
def main():
    stock,orders=generate_inventory(pd.read_csv(ROOT/'vendas_diarias.csv'))
    for name,df in [('estoque_snapshot.csv',stock),('pedidos_pendentes.csv',orders)]:
        df.to_csv(ROOT/name,index=False,encoding='utf-8-sig')
        print(f'{name}: {len(df)} registros')
if __name__=='__main__':main()
