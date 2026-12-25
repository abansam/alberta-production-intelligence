"""Embed dashboard extracts into a network-free HTML file."""
from pathlib import Path
import json,csv
root=Path(__file__).resolve().parents[1]
data={}
for i,name in enumerate('executive_monthly operator_monthly region_monthly arc_bridge quality_monthly gap_monthly rate_review'.split()):
    with (root/'reports'/(name+'.csv')).open() as f:
        reader=csv.reader(f)
        header=next(reader)
        data[name]=[header,*reader]
template=(root/'dashboard/layout.html').read_text()
(root/'dashboard/Alberta-Production.html').write_text(template.replace('/*DATA*/',json.dumps(data,separators=(',',':')).replace('<',r'\u003c')))
