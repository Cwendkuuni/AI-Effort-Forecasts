"""Descriptive sensitivity checks on fixed, previously generated forecasts."""
from pathlib import Path
import csv,statistics,math
from collections import defaultdict
root=Path(__file__).resolve().parent
def read(p):
    with (root.parent/p).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def export(name,rows):
    with (root/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    for row in rows: print(' '.join(str(round(x,5) if isinstance(x,float) else x) for x in row.values()))
def extrema(a,b,u):
    # For y beyond both forecasts the contrast equals b-a.
    d=abs(a-u)-abs(b-u)
    return min(d,b-a),max(d,b-a)
for a in [0,1,7]:
    for b in [0,2,7]:
        for u in [0,1,4,10]:
            z=[abs(a-y)-abs(b-y) for y in range(u,21)]
            assert (min(z),max(z))==extrema(a,b,u)
out=[]
for wave,file,idkey,prefix in [('Early','held','dev_id',''),('LateNew','transfer','developerId','Transfer_')]:
    rows=[r for r in read('rq2/inputs/'+file+'.csv') if r.get('isPanelDeveloper','False')=='False']
    for case,ref in [('M2','M1'),('M2','M0'),('M3','M0')]:
        obs=[];low=[];high=[];dev=defaultdict(list)
        for r in rows:
            a,b=[float(r[prefix+m]) for m in [case,ref]]
            if r['total']:
                y=float(r['total'])
                diff=abs(a-y)-abs(b-y)
                obs.append(diff);dev[r[idkey]].append(diff)
            else:
                u=float(r['initial_implementation_time'])
                lo,hi=extrema(a,b,u)
                low.append(lo);high.append(hi)
        n=len(rows)
        assert (n,len(obs),len(dev))==((136,127,16) if not prefix else (388,388,41))
        out.append(dict(sample=wave,candidate=case,reference=ref,observed=len(obs),developers=len(dev),task_mean=statistics.mean(obs),developer_mean=statistics.mean(statistics.mean(v) for v in dev.values()),all_tasks=n,lower=(sum(obs)+sum(low))/n,upper=(sum(obs)+sum(high))/n))
export('forecast_checks',out)
monthly=read('rq3/results/monthly.csv')
assert len(monthly)==11 and [r['month'] for r in monthly[-2:]]==['2026-01','2026-02']
z=[]
for name,rows in [('All',monthly),('BeforePilot',monthly[:-2]),('Pilot',monthly[-2:])]:
    n=sum(int(r['n']) for r in rows)
    b0,b1=[sum(int(r['n'])*float(r[k]) for r in rows)/n for k in ['b0','b1']]
    a0,a1=[statistics.mean(float(r[k]) for r in rows) for k in ['abs0','abs1']]
    z.append(dict(sample=name,months=len(rows),prs=n,history_brier=b0,review_brier=b1,history_mae=a0,review_mae=a1,delta=a1-a0,worse_months=sum(float(r['abs1'])>float(r['abs0']) for r in rows)))
export('pilot_checks',z)
