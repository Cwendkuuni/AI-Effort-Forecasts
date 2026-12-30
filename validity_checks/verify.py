"""Cross-check missing-outcome extrema by enumerating the endpoint assignments."""
from pathlib import Path
import csv,itertools,math,statistics
root=Path(__file__).resolve().parent
def read(p):
    with (root/p).open() as f:return list(csv.DictReader(f))
data=read('../rq2/inputs/held.csv')
original=read('../rq2/inputs/early.csv')
assert {r['issue_id'] for r in data}=={r['issue_id'] for r in original if float(r['ai_treatment'])==1}
for r in data:
    assert bool(r['total'])==bool(r['post_review_implementation_time'])
    if r['total']:assert math.isclose(float(r['total']),float(r['initial_implementation_time'])+float(r['post_review_implementation_time']))
for x in read('forecast_checks.csv')[:3]:
    a,b=x['candidate'],x['reference']
    opts=[]
    for r in data:
        u=float(r['initial_implementation_time'])
        high=max(u,float(r[a]),float(r[b]))
        opts.append([float(r['total'])] if r['total'] else [u,high])
    values=[sum(abs(y-float(r[a]))-abs(y-float(r[b])) for r,y in zip(data,ys))/len(data) for ys in itertools.product(*opts)]
    assert len(values)==512
    assert math.isclose(min(values),float(x['lower'])) and math.isclose(max(values),float(x['upper']))
    print(a,b,'512 assignments verified')
for x in read('forecast_checks.csv'):
    src=read('../rq2/analysis/developer.csv') if x['sample']=='Early' else None
    if src:
        def avg(m):return statistics.mean(float(t['MAE']) for t in src if t['model']==m)
    else:
        def avg(m):
            s=[r for r in read('../rq2/inputs/transfer.csv') if r['isPanelDeveloper']=='False']
            return statistics.mean(statistics.mean(abs(float(t['Transfer_'+m])-float(t['total'])) for t in s if t['developerId']==d) for d in set(t['developerId'] for t in s))
    assert math.isclose(avg(x['candidate'])-avg(x['reference']),float(x['developer_mean']))
m=read('../rq3/inputs/monthly.csv')
s=[r for r in m if r['h']=='48' and r['k']=='20' and r['month']<'2026-01']
z=read('pilot_checks.csv')[1]
assert len(s)==9 and sum(int(t['n']) for t in s)==35605
assert math.isclose(statistics.mean(float(t['abs1'])-float(t['abs0']) for t in s),float(z['delta']),abs_tol=1e-5)
print('Developer weighting and pre-pilot monthly contrast verified.')
