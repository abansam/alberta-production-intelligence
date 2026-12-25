"""Independent Pandas check of the October sample and the acquisition inventory."""
import io
import pandas as pd
from acquire import OUT, MONTHS, RAW, unpack, inspect, HEADER

m = pd.read_csv(OUT / "manifest.csv", index_col="month")
assert list(m.index) == MONTHS and m.sha256_csv.nunique() == len(MONTHS)
assert (m.raw_rows > m.oil_prod_rows + m.gas_prod_rows).all()
month = MONTHS[-1]
data = unpack(RAW / (month + ".zip"), month)
df = pd.read_csv(io.BytesIO(data), encoding="cp1252", dtype=str, keep_default_na=False,
                 usecols=["ActivityID","OperatorBAID","OperatorName","FromToID","FromToIDType","ProductID"])
row = m.loc[month]
assert len(df) == row.raw_rows
prod = df[df.ActivityID.eq("PROD") & df.ProductID.isin(["OIL","GAS"])]
assert prod.ProductID.eq("OIL").sum() == row.oil_prod_rows
assert prod.ProductID.eq("GAS").sum() == row.gas_prod_rows
well = prod[prod.FromToIDType.eq("WI") & prod.FromToID.str.startswith("ABWI")]
assert well.FromToID.nunique() == row.well_ids
arc = well[well.OperatorBAID.eq("0G30")]
assert set(arc.OperatorName) == {"ARC RESOURCES LTD."}
assert len(arc) == row.arc_rows and arc.FromToID.nunique() == row.arc_well_ids
print("Inventory and October cross-check passed")
for bad in [b"newheader\n", (",".join(HEADER)+"\n2020-01,broken\n").encode()]:
    try:
        inspect(bad, month)
    except ValueError:
        continue
    raise AssertionError("Accepted an invalid input")
print("Both malformed input checks passed")
