"""Independently reproduce the executive brief from clean, pre-SQL partitions."""
import pandas as pd
import duckdb
from acquire import ROOT, MONTHS
out=ROOT/'brief'
out.mkdir(exist_ok=True)
with duckdb.connect(str(ROOT/'database/production.duckdb'),read_only=True) as db:
    for name,statement in zip(['cohorts','review','kakwa'],(ROOT/'sql/brief.sql').read_text().strip().rstrip(';').split(';'),strict=True):
        db.sql(statement).write_csv(str(out/(name+'.csv')),header=True)
df=pd.read_parquet(ROOT/'data/clean',columns=['ProductionMonth','OperatorBAID','FromToID','ProductID','volume_tenths','ReportingFacilityID','rate_flag','hours_status','previous_rate'])
gas=df[df.ProductID=='GAS']
arc=gas[gas.OperatorBAID=='0G30']
w=arc.groupby(['FromToID','ProductionMonth']).volume_tenths.sum().unstack().reindex(columns=MONTHS)
old=w.iloc[:,:12].sum(axis=1).astype('int64')
new=w.iloc[:,12:].sum(axis=1).astype('int64')
mixed=w.index.isin(gas.loc[gas.OperatorBAID!='0G30','FromToID'])
cont=(old>0)&(new>0)
full=w.notna().all(axis=1)
tests={'ARC only':~mixed,'Also reported elsewhere':mixed,'All 24 months':full,
       'Both years, partial history':cont&~full,'Entering':old==0,'Leaving':new==0}
for r in pd.read_csv(out/'cohorts.csv').itertuples():
    mask=tests[r.segment]
    assert (mask.sum(),old[mask].sum(),new[mask].sum())==(r.ids,round(r.prior_000m3*10),round(r.recent_000m3*10))
assert (old.sum(),new.sum())==(68927473,74692938)
oil=df[(df.ProductID=='OIL')&(df.OperatorBAID=='0G30')]
assert oil.groupby(oil.ProductionMonth>='2025-11').volume_tenths.sum().tolist()==[4433877,4024985]
for m,rank,share in [('2025-10',5,5.38),('2026-10',6,5.31)]:
    v=gas[gas.ProductionMonth==m].groupby('OperatorBAID').volume_tenths.sum()
    assert v.rank(ascending=False,method='min')['0G30']==rank and round(100*v['0G30']/v.sum(),2)==share
a=arc[arc.ProductionMonth=='2026-10']
drops=a[a.rate_flag=='drop']
assert (len(a),a.previous_rate.gt(0).sum(),len(drops),a.rate_flag.eq('rise').sum())==(1463,1410,39,19)
assert drops.hours_status.value_counts().to_dict()=={'blank':35,'masked':4}
for r in pd.read_csv(out/'kakwa.csv').itertuples():
    x=gas[(gas.ReportingFacilityID==r.facility_id)&(gas.ProductionMonth==r.month_start[:7])]
    assert x.FromToID.nunique()==r.ids and x.rate_flag.eq('drop').sum()==r.drops
    assert abs(x.volume_tenths.sum()/10/pd.Period(r.month_start[:7]).days_in_month-r.daily_000m3)<1e-7
print('Six cohorts, both annual totals by product, October rankings, review counts and Kakwa rates passed.')
