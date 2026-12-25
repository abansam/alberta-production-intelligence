"""Validate at source grain, reconcile exact tenths and screen adjacent calendar months."""
import pandas as pd
from acquire import ROOT, OUT, MONTHS

clean = ROOT/'data/clean'
clean.mkdir(exist_ok=True,parents=True)
fields = 'ProductionMonth OperatorBAID OperatorName ReportingFacilityID ReportingFacilitySubType ReportingFacilityName ReportingFacilityLocation FacilityMeridian FromToID ProductID Volume Hours SubmissionDate source_record'.split()
key = ['FromToID','ProductID']
grain = key+['ReportingFacilityID']
audit, samples = [], []
previous = None
baseline = pd.read_csv(OUT/'baseline.csv',index_col='month')

def require(condition, message):
    if not condition:
        raise ValueError(message)

for m in MONTHS:
    raw = pd.read_parquet(ROOT/'data/stage'/f'{m}.parquet')
    d = raw[fields].copy()
    days = pd.Period(m).days_in_month
    for c in fields[:-1]:
        d[c] = d[c].str.strip()
    require(d.ProductionMonth.eq(m).all() and d.ProductID.isin(['GAS','OIL']).all(),m)
    d['well_case_corrected'] = d.FromToID.ne(d.FromToID.str.upper())
    d['FromToID'] = d.FromToID.str.upper()
    require(d.FromToID.str.fullmatch('ABWI[A-Z0-9]+').all(),m+' well')
    require(d[grain+['OperatorBAID']].ne('').all().all(),m+' missing key')
    require(not d.duplicated(grain).any(),m+' duplicate facility/well/product, inspect before release')
    require(d.Volume.str.fullmatch(r'[0-9]+\.[0-9]').all(),m+' missing, negative or unexpected volume')
    d['volume_tenths'] = d.pop('Volume').str.replace('.','',regex=False).astype('int64')
    h = d.pop('Hours')
    d['hours_status'] = h.map({'':'blank','***':'masked'}).fillna('reported')
    d['hours'] = pd.to_numeric(h.mask(h.isin(['','***'])),errors='raise').astype('Int16')
    d['hours_outside_calendar'] = (~d.hours.between(0,days*24)).fillna(False)
    d['multi_facility'] = d.duplicated(key,keep=False)
    d['daily_rate'] = d.volume_tenths/(10*days)
    d['previous_rate'] = float('nan')
    d['rate_flag'] = ''
    if previous is not None:
        pairs = d.loc[~d.multi_facility,grain+['OperatorBAID','daily_rate']].join(
            previous,on=grain+['OperatorBAID'],validate='1:1')
        d['previous_rate'] = pairs.previous_rate
    for product in ('GAS','OIL'):
        x = d[d.ProductID.eq(product)]
        src = raw.loc[raw.ProductID.eq(product),'Volume']
        total = sum(int(v.replace('.','')) for v in src)
        require(len(x)==baseline.loc[m,product.lower()+'_prod_rows'] and total==x.volume_tenths.sum(),m+' reconciliation')
        eligible = x[x.previous_rate.gt(0)]
        delta = (eligible.daily_rate-eligible.previous_rate).abs()
        threshold = delta.quantile(.99)
        ratio = eligible.daily_rate/eligible.previous_rate
        for label,test in [('drop',ratio.le(.5)),('rise',ratio.ge(2))]:
            d.loc[ratio.index[test & delta.ge(threshold)],'rate_flag'] = label
        flags = d.loc[x.index,'rate_flag']
        audit.append(dict(month=m,product=product,unit='m3' if product=='OIL' else '1000 m3',
            source_rows=len(src),clean_rows=len(x),source_tenths=total,clean_tenths=x.volume_tenths.sum(),
            normalized_ids=x.well_case_corrected.sum(),duplicate_keys=x.duplicated(grain).sum(),zero_volume=x.volume_tenths.eq(0).sum(),
            multi_facility_rows=x.multi_facility.sum(),blank_hours=x.hours_status.eq('blank').sum(),
            masked_hours=x.hours_status.eq('masked').sum(),hours_outside_calendar=x.hours_outside_calendar.sum(),
            blank_operator_name=x.OperatorName.eq('').sum(),blank_location=x.ReportingFacilityLocation.eq('').sum(),
            comparable=len(eligible),p99_absolute_daily_change=threshold,drops=flags.eq('drop').sum(),rises=flags.eq('rise').sum()))
    previous = d.loc[~d.multi_facility,grain+['OperatorBAID','daily_rate']].set_index(grain+['OperatorBAID']).rename(columns={'daily_rate':'previous_rate'})
    flagged=d[d.rate_flag.ne('')].copy()
    flagged['change_pct'] = (flagged.daily_rate/flagged.previous_rate-1)*100
    samples.append(flagged)
    d.to_parquet(clean/f'{m}.parquet',compression='zstd',index=False)
    print(m,len(d),len(flagged),flush=True)
pd.DataFrame(audit).to_csv(OUT/'controls.csv',index=False)
pd.concat(samples).to_csv(OUT/'review.csv',index=False,float_format='%.6f')
