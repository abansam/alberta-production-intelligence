"""Validate the delivered XLSX caches and compare every input with the exported controls."""
from acquire import ROOT
import csv,zipfile,xml.etree.ElementTree as ET
from decimal import Decimal
folder=ROOT/'excel'
with zipfile.ZipFile(folder/'Alberta-Reconciliation.xlsx') as z:
    strings=[''.join(n.itertext()) for n in ET.fromstring(z.read('xl/sharedStrings.xml'))]
    sheets=[]
    formulas=0
    for i in range(1,5):
        sheet=ET.fromstring(z.read('xl/worksheets/sheet%d.xml'%i))
        cells={}
        for c in sheet.findall('.//{*}c'):
            value=c.findtext('{*}v')
            if c.get('t')=='e': raise ValueError(c.get('r'))
            if c.find('{*}f') is not None: formulas+=1
            cells[c.get('r')]=strings[int(value)] if c.get('t')=='s' else value
        sheets.append(cells)
summary,balance,quality,evidence=sheets
with (folder/'Evidence.tsv').open() as f:
    rows=list(csv.reader(f,delimiter='\t'))
assert len(rows)==48
for i,row in enumerate(rows,6):
    assert len(row)==17
    for j,v in enumerate(row):
        saved=evidence[chr(66+j)+str(i)]
        assert (v==saved if j<2 else Decimal(v)==Decimal(saved)),(i,j)
    assert balance['K'+str(i)]==quality['L'+str(i)]=='PASS'
    assert all(Decimal(balance[k+str(i)])==0 for k in 'EFGHIJ')
assert summary['H8']=='PASS' and int(summary['D8'])==sum(int(r[2]) for r in rows)
print(f'{formulas} formulas, 816 input cells matched, 96 checks passed, no Excel error cells')
