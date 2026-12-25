"""Install SQL views on a candidate copy, export dashboard inputs and test before replacement."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import duckdb
from acquire import ROOT
from check_kpis import validate

target=ROOT/'database/production.duckdb'
reports=ROOT/'reports'
reports.mkdir(exist_ok=True)
queries={v:f'SELECT * FROM {v} ORDER BY 1,2,3' for v in
         ['executive_monthly','region_monthly','gap_monthly','quality_monthly','arc_bridge']}
queries['region_monthly']='SELECT * FROM region_monthly ORDER BY month_start,product_id,facility_zone'
queries['operator_monthly']='SELECT * FROM operator_monthly ORDER BY month_start,product_id,volume_rank,operator_id'
queries['rate_review']="""SELECT * FROM well_performance WHERE rate_flag IN ('drop','rise')
ORDER BY month_start,product_id,abs(daily_change) DESC,well_id"""
with TemporaryDirectory(dir=target.parent) as temp:
    folder=Path(temp)
    candidate=folder/target.name
    shutil.copyfile(target,candidate)
    with duckdb.connect(str(candidate)) as db:
        db.execute('SET threads=3')
        db.execute((ROOT/'sql/kpis.sql').read_text())
        for label,query in queries.items():
            db.sql(query).write_csv(str(folder/(label+'.csv')),header=True)
            print(label,flush=True)
    validate(folder)
    candidate.replace(target)
    for item in folder.glob('*.csv'):
        item.replace(reports/item.name)
    (folder/'kpi_checks.txt').replace(ROOT/'evidence/kpi_checks.txt')
