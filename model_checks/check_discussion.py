"""Run from the full manuscript tree. Verify discussion arithmetic on the saved forecasts."""
from pathlib import Path
import csv,math
from fractions import Fraction as F
root=Path(__file__).resolve().parents[1]
with (root/'rq3/inputs/transfer.csv').open() as f:
    rows=[r for r in csv.DictReader(f) if r['isPanelDeveloper']=='False']
assert len(rows)==388
b=sum(float(r['Transfer_M0'])-float(r['total']) for r in rows)/60
cut=sum(float(r['Transfer_M0'])-float(r['Transfer_M2']) for r in rows)/60
assert all(float(r['Transfer_M0'])>float(r['Transfer_M2']) for r in rows)
assert [round(x,2) for x in (b,cut,cut/2,b-cut)]==[-62.88,285.94,142.97,-348.82]
assert (abs(b-cut)<abs(b))==(b>cut/2)
print('Late, original residual, cut, half cut, revised residual:',b,cut,cut/2,b-cut)
base=200
for audit,expected in [(3,197.77),(6,200.77)]:
    revised=140+F(400,13)+24+audit
    mid=(base+revised)/2
    assert math.isclose(round(float(revised),2),expected)
    assert abs(revised-199)>abs(base-199)
    print('Audit hours, revised total, midpoint, absolute error:',audit,*map(float,[revised,mid,abs(revised-199)]))
