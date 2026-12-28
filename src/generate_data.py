"""Gera dados 100% sintéticos; não lê sistemas ou arquivos empresariais."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data' / 'synthetic'
START, END = '2024-01-01', '2025-12-31'


def generate(seed: int = 42, num_products: int = 30) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    stores = pd.DataFrame([
        {'loja_id': 1, 'nome': 'Mercado Nova Geração Centro', 'cidade': 'Cidade Exemplo'},
        {'loja_id': 2, 'nome': 'Mercado Nova Geração Norte', 'cidade': 'Cidade Exemplo'},
    ])
    categories = ['Alimentos', 'Bebidas sem álcool', 'Higiene', 'Limpeza', 'Mercearia']
    products = []
    for pid in range(1, num_products + 1):
        price = float(rng.uniform(4, 65))
        products.append({'produto_id': pid, 'nome': f'Produto Sintético {pid:03d}',
                         'categoria': categories[(pid-1) % len(categories)],
                         'preco_unitario': round(price, 2),
                         'custo_unitario': round(price * float(rng.uniform(.45, .75)), 2)})
    products = pd.DataFrame(products)
    dates = pd.date_range(START, END, freq='D')
    records = []
    for store in stores.itertuples(index=False):
        for product in products.itertuples(index=False):
            base = float(rng.uniform(2, 17)) * (1.0 if store.loja_id == 1 else .82)
            for day in dates:
                weekend = 1.20 if day.dayofweek >= 5 else 1.0
                holiday_season = 1.18 if day.month in (11, 12) else 1.0
                trend = 1 + .00012 * (day - dates[0]).days
                expected = base * weekend * holiday_season * trend
                quantity = int(rng.poisson(expected))
                records.append((day.date(), store.loja_id, product.produto_id, quantity, product.preco_unitario))
    sales = pd.DataFrame(records, columns=['data_venda', 'loja_id', 'produto_id', 'quantidade', 'preco_unitario'])
    sales['receita'] = (sales['quantidade'] * sales['preco_unitario']).round(2)
    return {'lojas': stores, 'produtos': products, 'vendas_diarias': sales}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = generate()
    for name, df in data.items():
        filename = OUT / f'{name}.csv'
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f'{filename}: {len(df):,} registros')


if __name__ == '__main__':
    main()
