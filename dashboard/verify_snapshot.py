"""Compare the compressed Power Query inputs with the reporting CSVs, outside Power BI."""
import base64,csv,json,re,zlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
model=json.loads((root/'PowerBI/Alberta.SemanticModel/model.bim').read_text())['model']
sources={'Output':'executive_monthly','Peers':'operator_monthly','Zones':'region_monthly','Checks':'quality_monthly','Gaps':'gap_monthly','Review':'rate_review','Bridge':'arc_bridge'}
fields=dict(Month='month_start',Product='product_id',Volume='volume',Active='active_ids',Growth='yoy_pct',Productivity='daily_per_active_id',Operator='operator_name',Position='volume_rank',Share='share_pct',Zone='facility_zone',Records='records',Complete='core_complete_pct',Duplicates='excess_keys',Coverage='hours_reported_pct',Masked='masked_hours',Missing='blank_hours',Drops='drops',Rises='rises',Calendar='calendar_review',Returns='returning_after_gap',Skipped='unobserved_months',Well='well_id',Facility='facility_id',Direction='rate_flag',Previous='previous_rate',Current='daily_rate',Change='mom_rate_pct',Cohort='cohort',Delta='volume_change')
for table in model['tables']:
    name=table['name']
    line=table['partitions'][0]['source']['expression'][1]
    chunks=re.findall(r'"([A-Za-z0-9+/=]+)"',line)
    rows=json.loads(zlib.decompress(base64.b64decode(''.join(chunks)),-15))
    if name in sources:
        if name=='Review':fields['Operator']='operator_id'
        names=[fields[c['name']] for c in table['columns']]
        with (root/'reports'/(sources[name]+'.csv')).open() as f:
            expected=[[(r[n][:7] if n=='month_start' else r[n]) or None for n in names] for r in csv.DictReader(f)]
        assert rows==expected,name
    else:
        assert len(rows)=={'Period':24,'Fuel':2}[name]
    print(name,len(rows))
print('DAX definitions',sum(len(t['measures']) for t in model['tables']))
print('Visuals',len(list((root/'PowerBI').rglob('visual.json'))))
