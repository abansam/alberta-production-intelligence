"""Produce the 48 rows to paste into the Excel Evidence sheet after a rebuild."""
from acquire import ROOT,OUT,MONTHS
import csv
def keyed(file):
    with file.open() as src:
        records=list(csv.DictReader(src))
    result={(r.get('month',r.get('month_start'))[:7],r.get('product',r.get('product_id'))):r for r in records}
    if len(records)!=48 or set(result)!={(m,p) for m in MONTHS for p in ['GAS','OIL']}:
        raise ValueError(f'Unexpected or duplicate reporting period in {file}')
    return result
control=keyed(OUT/'controls.csv')
sql=keyed(OUT/'sql_reconciliation.csv')
report=keyed(ROOT/'reports/executive_monthly.csv')
quality=keyed(ROOT/'reports/quality_monthly.csv')
dest=ROOT/'excel'
dest.mkdir(exist_ok=True)
with (dest/'Evidence.tsv').open('w',newline='') as f:
    writer=csv.writer(f,delimiter='\t',lineterminator='\n')
    for p in ['GAS','OIL']:
        for m in MONTHS:
            x,s,r,q=[d[m,p] for d in (control,sql,report,quality)]
            writer.writerow([m,p,x['source_rows'],x['clean_rows'],s['joined_rows'],x['source_tenths'],
                 x['clean_tenths'],s['joined_tenths'],r['volume'],x['duplicate_keys'],q['reported_hours'],
                 x['blank_hours'],x['masked_hours'],x['hours_outside_calendar'],x['comparable'],x['drops'],x['rises']])
