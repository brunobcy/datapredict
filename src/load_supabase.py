"""Carrega os CSVs no Supabase/PostgreSQL por conexão privada no backend/local."""
import os
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
import psycopg
from psycopg.conninfo import conninfo_to_dict

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'synthetic'


def main() -> None:
    load_dotenv(ROOT / '.env')
    url = os.getenv('DATABASE_URL', '')
    if not url or 'USUARIO:' in url or '@HOST:' in url:
        raise SystemExit('Configure DATABASE_URL no arquivo .env antes do envio.')
    config = conninfo_to_dict(url)
    host = config.get('host', '')
    hostaddr = config.get('hostaddr', '')
    local = (host in ('', 'localhost', '127.0.0.1', '::1') or host.startswith('/')) and hostaddr in ('', '127.0.0.1', '::1')
    if not local and config.get('sslmode') not in ('require', 'verify-ca', 'verify-full'):
        raise SystemExit('Conexão remota exige SSL/TLS: use sslmode=require ou verificação de certificado.')
    # O schema.sql deve ter sido executado no SQL Editor antes deste comando.
    with psycopg.connect(url, connect_timeout=15) as conn:
        with conn.cursor() as cur:
            for table, fields in [
                ('lojas', ['loja_id','nome','cidade']),
                ('produtos', ['produto_id','nome','categoria','preco_unitario','custo_unitario']),
                ('vendas_diarias', ['data_venda','loja_id','produto_id','quantidade','preco_unitario'])
            ]:
                df = pd.read_csv(DATA / f'{table}.csv', usecols=fields)
                columns = ','.join(fields)
                # COPY exige tabela existente e usa CSV sintético gerado neste repositório.
                with cur.copy(f'COPY datapredict.{table} ({columns}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE)') as copy:
                    copy.write(df.to_csv(index=False, lineterminator='\n'))
                print(f'Importada tabela {table}: {len(df)} linhas')
        conn.commit()
    print('Carga concluída. Não execute novamente sem limpar os dados para evitar duplicidades.')


if __name__ == '__main__':
    main()
