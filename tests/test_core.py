from src.generate_data import generate
from src.forecast import predict_next_30_days

def test_synthetic_data_and_forecast():
    data = generate(seed=42, num_products=2)
    assert len(data['vendas_diarias']) == 2 * 2 * 731
    assert (data['vendas_diarias']['quantidade'] >= 0).all()
    f = predict_next_30_days(data['vendas_diarias'])
    assert len(f) == 2 * 2 * 30
    assert (f['quantidade_prevista'] >= 0).all()
    assert f['data_prevista'].min().date() > data['vendas_diarias']['data_venda'].max()
