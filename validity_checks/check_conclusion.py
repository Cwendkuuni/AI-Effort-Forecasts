"""Recheck quantities in Section 8 using the archived evidence and fixed forecasts."""
from pathlib import Path
from collections import Counter
import csv,statistics
root=Path(__file__).resolve().parents[1]
def read(n):
    with (root/n).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
assert round(80+20/1.3,1)==95.4 and abs(100-99)<abs(80+20/1.3-99)
panel=next(x for x in read('rq1/results/boundary.csv') if x['cohort']=='Panel')
a,b,c=[float(panel[k]) for k in ('initial_clean','initial_matched','total_matched')]
assert a-b>b-c>0
for name,prefix in [('held',''),('transfer','Transfer_')]:
    rows=[r for r in read('rq2/inputs/'+name+'.csv') if r['total'] and r.get('isPanelDeveloper','False')=='False']
    e=[[float(r[prefix+'M'+str(k)])-float(r['total']) for r in rows] for k in range(3)]
    mae=[statistics.mean(map(abs,h)) for h in e]
    deficit=[-sum(h)/60 for h in e]
    if not prefix:assert mae[0]<mae[2]<mae[1]
    else:
        assert len(rows)==388 and round(mae[0]-mae[2],2)==5.83
        assert [round(deficit[k],2) for k in (0,2)]==[62.88,348.82]
        assert sum(map(abs,e[0]))-abs(sum(e[0]))>sum(map(abs,e[2]))-abs(sum(e[2]))
        ci=next(t for t in read('rq2/analysis/transfers.csv') if t['model']=='M2' and t['comparator']=='M0')
        assert float(ci['low'])<0<float(ci['high'])
    print(name,len(rows),'MAE',mae,'shortfall',deficit)
assert int(next(r for r in read('rq3/results/rankings.csv') if r['row_0']=='True')['False'])==4510
assert sum(float(t['b1'])<float(t['b0']) and float(t['abs1'])>float(t['abs0']) for t in read('rq3/results/monthly.csv'))==8
print('Section 8 numerical checks passed.')
