"""Create a portable DuckDB database and validate it after reopening read-only."""
import argparse
import tempfile
import duckdb
from acquire import ROOT, OUT, MONTHS

target = ROOT/'database/production.duckdb'
def sql(name):
    return (ROOT/'sql'/f'{name}.sql').read_text()

def source(db):
    files = sorted((ROOT/'data/clean').glob('*.parquet'))
    if [p.stem for p in files] != MONTHS:
        raise ValueError('Unexpected partition coverage')
    db.register('src',db.read_parquet([str(p) for p in files]))

def verify(path):
    with duckdb.connect(str(path),read_only=True) as db:
        db.execute('SET threads=3')
        source(db)
        db.execute("CREATE TEMP TABLE controls AS SELECT * FROM read_csv_auto(?)",[str(OUT/'controls.csv')])
        check = db.sql(sql('reconcile')).df()
        if len(check)!=48 or check.isna().any().any() or check[['row_delta','volume_delta_tenths']].ne(0).any().any():
            raise ValueError('Unbalanced monthly totals')
        counts = {}
        for name in ['dim_month','dim_operator','dim_well','dim_product','dim_facility','fact_production','production']:
            counts[name] = db.execute('SELECT count(*) FROM '+name).fetchone()[0]
        if counts['fact_production']!=counts['production'] or counts['production']!=check.source_rows.sum():
            raise ValueError('Dimension join changed row count')
        for keys in ['month_start,source_record','month_start,facility_id,well_id,product_id']:
            if db.execute(f'SELECT 1 FROM production GROUP BY {keys} HAVING count(*)>1 LIMIT 1').fetchone():
                raise ValueError('Duplicate '+keys)
        for month in MONTHS:
            if db.execute(sql('roundtrip'),[month,month+'-01']).fetchone()[0]:
                raise ValueError('Source mismatch '+month)
        check.to_csv(OUT/'sql_reconciliation.csv',index=False)
        report = '\n'.join(f'{k}: {v:,}' for k,v in counts.items())
        report += '\n48 monthly product balances passed\n24 partition comparisons passed\nBoth uniqueness checks passed\n'
        (OUT/'sql_checks.txt').write_text(report)
        print(report)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    if parser.parse_args().verify:
        verify(target)
    else:
        target.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            candidate=ROOT/tmp/'candidate.duckdb'
            with duckdb.connect(str(candidate)) as db:
                db.execute('SET threads=3')
                source(db)
                db.execute(sql('model'))
            verify(candidate)
            candidate.replace(target)
