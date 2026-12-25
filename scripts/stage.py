"""Recheck the original snapshot and retain all source fields for the selected activity."""
import hashlib
import pandas as pd
import pyarrow as pa
import pyarrow.csv as csv
import pyarrow.parquet as pq
import pyarrow.compute as pc
from acquire import RAW, ROOT, OUT, MONTHS, HEADER, unpack

stage = ROOT/'data/stage'
stage.mkdir(exist_ok=True, parents=True)
baseline = pd.read_csv(OUT/'baseline.csv',index_col='month')
if list(baseline.index) != MONTHS:
    raise ValueError('Incomplete baseline')
for m, ref in baseline.iterrows():
    payload = unpack(RAW/(m+'.zip'),m)
    if hashlib.sha256(payload).hexdigest() != ref.sha256_csv:
        raise ValueError(f'{m} has been revised. Review the acquisition manifest before updating the baseline.')
    t = csv.read_csv(pa.BufferReader(payload),read_options=csv.ReadOptions(encoding='cp1252'),
                     convert_options=csv.ConvertOptions(column_types=dict.fromkeys(HEADER,pa.string())))
    if t.column_names != HEADER or len(t)!=ref.raw_rows:
        raise ValueError(m)
    mask = pc.and_(pc.equal(t['ActivityID'],'PROD'),pc.is_in(t['ProductID'],value_set=pa.array(['OIL','GAS'])))
    s = t.filter(mask).append_column('source_record',pc.add(pc.indices_nonzero(mask),1))
    if len(s)!=ref.oil_prod_rows+ref.gas_prod_rows:
        raise ValueError(m)
    pq.write_table(s,stage/(m+'.parquet'),compression='zstd')
    print(m,len(s),flush=True)
