"""Read back every saved partition and check for gaps at well × product grain."""
import pandas as pd
from acquire import ROOT, OUT, MONTHS

audit = pd.read_csv(OUT/'controls.csv').set_index(['month','product'])
base = pd.read_csv(OUT/'baseline.csv',index_col='month')
history = []
def check(ok, msg):
    if not ok:
        raise ValueError(msg)

for i,m in enumerate(MONTHS):
    d = pd.read_parquet(ROOT/'data/clean'/f'{m}.parquet')
    src = pd.read_parquet(ROOT/'data/stage'/f'{m}.parquet',columns=['FromToID','ProductID','Volume','source_record','ReportingFacilityID','OperatorBAID'])
    check(len(d)==len(src) and d.source_record.is_unique,m)
    for col in ['source_record','ProductID','ReportingFacilityID','OperatorBAID']:
        check(d[col].equals(src[col]),m+' '+col)
    check(src.FromToID.str.upper().equals(d.FromToID),m+' ID')
    check((src.Volume.astype(float)*10).round().astype('int64').equals(d.volume_tenths),m+' volume')
    check(d.hours_status.eq('masked').sum()==base.loc[m,'masked_hours_rows'],m+' masked')
    check(d.OperatorBAID.eq('0G30').sum()==base.loc[m,'arc_rows'],m+' ARC')
    check(not d.duplicated(['ReportingFacilityID','FromToID','ProductID']).any(),m+' grain')
    for p,g in d.groupby('ProductID'):
        a=audit.loc[m,p]
        check(len(g)==a.source_rows==a.clean_rows and g.volume_tenths.sum()==a.source_tenths==a.clean_tenths,m+' totals')
        check(g.rate_flag.ne('').sum()==a.drops+a.rises,m+' flags')
    h = d[['FromToID','ProductID']].drop_duplicates().copy()
    h['period']=i
    history.append(h)
    print(m,'passed',flush=True)

panel=pd.concat(history,ignore_index=True)
prev=panel.groupby(['FromToID','ProductID'],sort=False).period.shift()
gaps=panel.loc[(panel.period-prev)>1].copy()
gaps['unobserved_months']=(gaps.period-prev.loc[gaps.index]-1).astype(int)
gaps['last_seen']=prev.loc[gaps.index].astype(int).map(dict(enumerate(MONTHS)))
gaps['next_seen']=gaps.pop('period').map(dict(enumerate(MONTHS)))
gaps.to_csv(OUT/'gaps.csv',index=False)
print('Distinct normalized well IDs',panel.FromToID.nunique())
print('Internal gaps',len(gaps),'unobserved months',gaps.unobserved_months.sum())
print(audit.drop(columns=['source_tenths','clean_tenths','p99_absolute_daily_change']).sum(numeric_only=True).astype(int).to_string())
hours_review = pd.read_parquet(ROOT/'data/clean',filters=[('hours_outside_calendar','=',True)])
check(len(hours_review)==audit.hours_outside_calendar.sum(),'hours review count')
hours_review.to_csv(OUT/'hours_review.csv',index=False)
