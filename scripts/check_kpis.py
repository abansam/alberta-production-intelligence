"""Recalculate measures from monthly Parquet and the independent Phase 2.2 controls."""
import pandas as pd
import numpy as np
from acquire import ROOT, OUT, MONTHS

def validate(folder):
    def read(name):
        return pd.read_csv(folder/(name+'.csv'), dtype={'operator_id':str},keep_default_na=False,na_values=[''])
    def equal(a,b,label):
        if not np.allclose(a,b,rtol=0,atol=1e-7,equal_nan=True):
            raise ValueError(label)
    month=['month_start','product_id']
    def indexed(name,extra=()):
        return read(name).set_index(month+list(extra),verify_integrity=True).sort_index()
    overview=indexed('executive_monthly')
    operator=indexed('operator_monthly',['operator_id'])
    region=indexed('region_monthly',['facility_zone'])
    quality=indexed('quality_monthly')
    gaps=indexed('gap_monthly')
    control=pd.read_csv(OUT/'controls.csv')
    control['month_start']=control.month+'-01'
    control=control.rename(columns={'product':'product_id'}).set_index(month).sort_index()
    for frame in [overview,quality,gaps]:
        if not frame.index.equals(control.index): raise ValueError('month coverage')
    for k,v in zip(['records','complete_core','excess_keys','blank_hours','masked_hours','calendar_review','multi_facility_rows','normalized_rows','comparable','drops','rises'],
                   ['clean_rows','clean_rows','duplicate_keys','blank_hours','masked_hours','hours_outside_calendar','multi_facility_rows','normalized_ids','comparable','drops','rises']):
        equal(quality[k],control[v],k)
    equal(quality.reported_hours+quality.blank_hours+quality.masked_hours,quality.records,'hours')
    equal(overview.volume*10,control.source_tenths,'source')
    history=pd.read_csv(OUT/'gaps.csv')
    hist=history.groupby([history.next_seen+'-01',history.ProductID]).unobserved_months.agg(['size','sum'])
    equal(gaps.values,hist.reindex(gaps.index,fill_value=0).values,'gap counts')
    equal(operator.volume_rank,operator.volume.groupby(level=month).rank(method='min',ascending=False),'rank')
    equal(operator.share_pct,100*operator.volume/operator.volume.groupby(level=month).transform('sum'),'share')
    for table in [operator,overview]:
        days=pd.to_datetime(table.index.get_level_values(0)).days_in_month
        equal(table.daily_per_active_id,table.volume/days/table.active_ids,'productivity')
        prior=table.reset_index()
        prior.month_start=(pd.to_datetime(prior.month_start)+pd.DateOffset(years=1)).dt.strftime('%Y-%m-%d')
        prior=prior.set_index(table.index.names).reindex(table.index)
        equal(table.prior_year_volume,prior.volume,'prior volume')
        equal(table.yoy_pct,100*(table.volume/prior.volume-1),'YoY')
    other={"prior":set(),"current":set()}
    arc=[]
    flagged=[]
    for m in MONTHS:
        d=pd.read_parquet(ROOT/'data/clean'/(m+'.parquet'),columns=['ProductID','FromToID','OperatorBAID','FacilityMeridian','volume_tenths','source_record','rate_flag','daily_rate','previous_rate'])
        d['zone']='W'+d.FacilityMeridian
        for frame,groups in [(overview,['ProductID']),(region,['ProductID','zone']),(operator,['ProductID','OperatorBAID'])]:
            totals=d.groupby(groups).agg(vol=('volume_tenths','sum'),ids=('FromToID','nunique'))
            subset=frame.loc[m+'-01']
            if not totals.index.equals(subset.index): raise ValueError('group coverage '+m)
            equal(totals.vol,subset.volume*10,'volume '+m)
            equal(totals.ids,subset.active_ids,'IDs '+m)
        a=d.loc[d.OperatorBAID.eq('0G30'),['ProductID','FromToID','volume_tenths']].copy()
        a['period']='prior' if m<'2025-11' else 'current'
        nonarc=d.loc[d.OperatorBAID.ne('0G30')]
        other[a.period.iloc[0]].update(zip(nonarc.ProductID,nonarc.FromToID))
        arc.append(a)
        flags=d[d.rate_flag.ne('')].copy()
        flags['month_start']=m+'-01'
        flagged.append(flags)
    idx=['month_start','source_record']
    expected=pd.concat(flagged).set_index(idx).sort_index()
    actual=read('rate_review').set_index(idx).sort_index()
    if not expected.rate_flag.equals(actual.rate_flag): raise ValueError('rate review')
    equal(actual.mom_rate_pct,100*(expected.daily_rate/expected.previous_rate-1),'rate change')
    bridge=read('arc_bridge')
    vols=pd.concat(arc).groupby(['ProductID','FromToID','period']).volume_tenths.sum().unstack(fill_value=0)
    vols['category']='Continuing'
    vols.loc[vols.prior.eq(0),'category']='Entering'
    vols.loc[vols.current.eq(0),'category']='Leaving'
    for category,period,absence in [('Entering','prior','no prior observation'),('Leaving','current','no current observation')]:
        match=vols.category.eq(category)
        vols.loc[match,'category']=[category+' - '+('seen with another operator' if key in other[period] else absence) for key in vols.index[match]]
    grouped=vols.groupby(['ProductID','category'])
    b=bridge.groupby(['product_id','cohort']).sum(numeric_only=True)
    if not b.index.equals(grouped.size().index): raise ValueError('cohort labels')
    equal(b.well_ids,grouped.size(),'cohort IDs')
    equal(b.current_volume*10,grouped.current.sum(),'current')
    equal(b.prior_volume*10,grouped.prior.sum(),'prior')
    equal(b.volume_change,b.current_volume-b.prior_volume,'bridge')
    report=f"""PASS | {len(overview)} product months and source totals
PASS | {len(operator)} operator groups, ranks, shares and YoY
PASS | {len(region)} facility zone groups
PASS | {len(quality)} governance and gap controls
PASS | {len(actual)} review events and rate changes
PASS | ARC continuing, entering and leaving volumes and ID counts for both products
"""
    (OUT/'kpi_checks.txt' if folder==ROOT/'reports' else folder/'kpi_checks.txt').write_text(report)
    print(report)

if __name__=='__main__':
    validate(ROOT/'reports')
