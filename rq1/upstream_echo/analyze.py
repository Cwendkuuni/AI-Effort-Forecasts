"""Secondary analysis of Borg et al. Durations in output tables are minutes."""
from pathlib import Path
import math, os, hashlib, urllib.request
import numpy as np
import pandas as pd
os.chdir(Path(__file__).resolve().parent)
if not __debug__: raise RuntimeError('Assertions required')
out=Path('results');out.mkdir(exist_ok=True)
def save(x,name):
    pd.DataFrame(x).to_csv(out/(name+'.csv'),index=False,float_format='%.9f')
base='https://raw.githubusercontent.com/codescene-research/echoes-of-ai-emse-2025/472ebca6d20af5d6de4264897ba98220ce521fd0/'
Path('data').mkdir(exist_ok=True)
for line in Path('inputs.sha256').read_text().splitlines():
    digest,file=line.split()
    path=Path(file)
    if not path.exists():
        data=urllib.request.urlopen(base+file,timeout=60).read()
        assert hashlib.sha256(data).hexdigest()==digest
        path.write_bytes(data)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
a,b=[pd.read_csv('data/task%d_preprocessed.csv'%i) for i in [1,2]]
merged=pd.read_csv('data/tasks_merged.csv')
assert len(a)==76 and len(b)==1001 and b.github.count()==75
b=b[b.github.notna()].copy()
assert b.github.is_unique and b.treatment.isin(['ai','human']).all()
b['ai']=b.treatment.eq('ai')
a['solution']=np.arange(1,77)
a['collision']=a.github.duplicated(keep=False)
def clean(d):
    return d.estimated_time.fillna(d.measured_time.where(d.measured_time<=57600))
flow=[];phase=[]
for i,d in enumerate([a,b],1):
    assert np.allclose(clean(d),d.clean_time,equal_nan=True)
    for ai,x in d.groupby('ai'):
        flow.append(dict(phase=i,ai=ai,n=len(x),self_report=x.estimated_time.count(),
            timestamp=(x.clean_time.notna()&x.estimated_time.isna()).sum(),missing=x.clean_time.isna().sum()))
    y,z=[d.loc[d.ai==ai,'clean_time'].dropna().to_numpy()/60 for ai in (True,False)]
    delta=np.sign(y[:,None]-z).mean()
    # ranksums normal approximation, as in the original notebook (no tie correction)
    stat=delta*math.sqrt(3*len(y)*len(z)/(len(y)+len(z)+1))
    phase.append(dict(phase=i,n_ai=len(y),n_manual=len(z),median_ai=np.median(y),median_manual=np.median(z),
        median_reduction_pct=100*(1-np.median(y)/np.median(z)),mean_ai=y.mean(),mean_manual=z.mean(),
        cliffs_delta=delta,p=math.erfc(abs(stat)/math.sqrt(2))))
assert np.allclose([r['p'] for r in phase],[.0029451,.56436],atol=.00001)
save(flow,'flow');save(phase,'replication')
print(pd.DataFrame(phase).round(5).to_string(index=False))
m=b.merge(a,left_on='predecessor',right_on='github',suffixes=('_b','_a'))
assert len(m)==len(merged)==79 and merged['task2.dev2'].nunique()==75
assert sorted(zip(m.github_a,m.github_b))==sorted(zip(merged.dev1,merged['task2.dev2']))
for key in ['codehealth','coverage']:
    m['ok_'+key]=np.isclose(m[key+'_b']-m[key+'_diff'],m[key+'_a'],atol=1.e-7,rtol=0)
assert m.ok_codehealth.equals(m.ok_coverage)
save(m[['solution','github_b','collision','ok_codehealth','ok_coverage']],'candidate_links')
m=m[m.ok_codehealth&m.ok_coverage].copy()
assert len(m)==75 and m.github_b.is_unique and (m.ai_a==m.ai_b).all()
assert m.groupby('solution').size().reindex(a.solution,fill_value=0).tolist()==a.successors.tolist()
save(m[['solution','github_b','ai_a','collision','clean_time_a','clean_time_b']].rename(columns={'clean_time_a':'initial_seconds','clean_time_b':'evolution_seconds'}),'links')
# Average alternative extensions of one solution, never sum them as sequential changes.
def linked(d,method='clean'):
    d=d.copy()
    for side,target in [('a','initial'),('b','evolution')]:
        v=d['clean_time_'+side]
        if method=='clock_only': v=v.where(d['estimated_time_'+side].isna())
        elif method=='reported_only': v=v.where(d['estimated_time_'+side].notna())
        elif method=='cap_missing': v=v.fillna(57600)
        elif method=='median_missing':
            src=a if side=='a' else b
            v=v.fillna(d.ai_a.map(src.groupby('ai').clean_time.median()))
        d[target]=v/60
    return d.dropna(subset=['initial','evolution']).groupby('solution').agg(ai=('ai_a','first'),
        initial=('initial','first'),evolution=('evolution','mean'),n=('github_b','size')).reset_index()
q=linked(m)
save(q,'solutions')
print(q.groupby('ai').agg({'solution':'size','initial':'mean','evolution':'mean','n':'sum'}))
def metrics(x,y):
    # x and y contain arm-average initial and evolution minutes, AI origin first.
    u,v=x[...,0],x[...,1]
    h,k=y[...,0],y[...,1]
    return dict(initial_diff=u-h,evolution_diff=v-k,total_diff=u+v-h-k,
        initial_reduction_pct=100*(1-u/h),evolution_reduction_pct=100*(1-v/k),
        total_reduction_pct=100*(1-(u+v)/(h+k)),shift_pp=100*(u/h-(u+v)/(h+k)),
        unchanged_evolution_reduction_pct=100*(h-u)/(h+k),
        uniform_projection_error_min=(h+k)*u/h-(u+v))
def split(df):
    return [df.loc[df.ai==ai,['initial','evolution']].to_numpy() for ai in (True,False)]
def point(df,weight=False):
    return metrics(*[np.average(x,axis=0,weights=df.loc[df.ai==ai,'n'] if weight else None)
        for ai,x in zip([True,False],split(df))])
sens=[]
for label,df in [('equal_solution',q),('equal_link',q),('drop_collision',linked(m[~m.collision])),
        ('one_successor',linked(m[m.successors==1])),('all_times_valid',linked(m[~m.solution.isin(m.loc[m.clean_time_b.isna(),'solution'])])),
        *[(s,linked(m,s)) for s in ['clock_only','reported_only','median_missing','cap_missing']]]:
    n=int(df.ai.sum())
    if 0<n<len(df):sens.append(dict(method=label,ai=n,manual=len(df)-n,links=df.n.sum(),**point(df,label=='equal_link')))
save(sens,'sensitivity')
print(pd.DataFrame(sens)[['method','ai','manual','links','initial_reduction_pct','total_reduction_pct','shift_pp']].round(2).to_string(index=False))
save([dict(omitted=i,**point(q[q.solution!=i])) for i in q.solution],'influence')
rng=np.random.default_rng(20261228)
def boot(x):
    return x[rng.integers(len(x),size=(50000,len(x)))].mean(axis=1)
dist=metrics(*map(boot,split(q)))
intervals=[]
for name,v in point(q).items():
    lo,hi=np.percentile(dist[name],[2.5,97.5])
    intervals.append(dict(metric=name,estimate=v,lo=lo,hi=hi))
save(intervals,'contrasts')
print(pd.DataFrame(intervals).round(3).to_string(index=False))
# Hold out a whole AI-origin solution. Control solutions supply a common comparison.
rules=['manual_reference','uniform','initial_only','both_means','total_median']
def forecast(train,ref,weight):
    u,v=train.T
    h,k=ref.T
    totals=u+v
    n=weight.sum(1,keepdims=True)
    remaining=n-weight
    assert (remaining>0).all()
    initial=(weight@u[:,None]-weight*u)/remaining
    avg=(weight@totals[:,None]-weight*totals)/remaining
    H,K=h[:,None],k[:,None]
    return np.stack([np.broadcast_to(H+K,avg.shape),initial*(H+K)/H,initial+K,avg],axis=-1)
def evaluate(df,seed,label):
    ai,manual=split(df)
    total=ai.sum(1)
    pred=forecast(ai,manual.mean(0,keepdims=True),np.ones((1,len(ai))))[0]
    pred=np.column_stack([pred,[np.median(np.delete(total,i)) for i in range(len(ai))]])
    err=pred-total[:,None]
    if label=='main':
        table=pd.DataFrame(pred,columns=rules)
        table.insert(0,'actual',total);table.insert(0,'solution',df.loc[df.ai,'solution'].values)
        save(table,'heldout')
    # Paired error contrasts. For each held-out ID, all bootstrap copies stay out.
    rng=np.random.default_rng(seed)
    n=len(ai)
    w=rng.multinomial(n,[1/n]*n,size=20000)
    ref=manual[rng.integers(len(manual),size=(len(w),len(manual)))].mean(axis=1)
    err_b=forecast(ai,ref,w)-total[None,:,None]
    mae_b=(w[:,:,None]*np.abs(err_b)).sum(1)/n
    for j,rule in enumerate(rules):
        intervals=np.percentile(mae_b[:,j]-mae_b[:,1],[2.5,97.5]) if j<4 else [None,None]
        yield dict(sample=label,n=n,rule=rule,mae=abs(err[:,j]).mean(),bias=err[:,j].mean(),
             rmse=np.sqrt(np.mean(err[:,j]**2)),delta_mae_vs_uniform=(abs(err[:,j])-abs(err[:,1])).mean(),
             lo=intervals[0],hi=intervals[1])
scores=[*evaluate(q,4521,'main'),*evaluate(linked(m[~m.collision]),4522,'no_collision')]
save(scores,'forecast')
assert np.isclose(scores[1]['bias'],point(q)['uniform_projection_error_min'])
assert len(q)==45 and q.n.sum()==64 and len(sens)==9
print(pd.DataFrame(scores).round(2).to_string(index=False))
print('PASS | original tests, 75 links, 45 complete solutions, 24 held-out targets')
def table(frame,labels):
    frame=frame.copy();frame.columns=labels
    return frame.to_html(index=False,float_format=lambda x:f'{x:.2f}',border=0)
plot=[]
for i,(idx,name) in enumerate([(3,'Implementation'),(4,'Evolution'),(5,'Combined')]):
    z=intervals[idx];y=36+i*44
    def pos(t):return 276+4*t
    plot.append(f'<text x="0" y="{y+4}">{name}</text><line x1="{pos(z["lo"])}" x2="{pos(z["hi"])}" y1="{y}" y2="{y}" stroke="#11796e" stroke-width="3"/><circle cx="{pos(z["estimate"])}" cy="{y}" r="6" fill="#133052"/><text x="510" y="{y+4}">{z["estimate"]:.1f}% [{z["lo"]:.1f}, {z["hi"]:.1f}]</text>')
axis=''.join(f'<path d="M{pos(j)} 15 v125" stroke="#a9bacc"/><text x="{pos(j)}" y="158" text-anchor="middle">{j}%</text>' for j in [-20,0,20,40])
s=pd.DataFrame(sens)[['method','ai','manual','initial_reduction_pct','total_reduction_pct','shift_pp']]
f=pd.DataFrame(scores).iloc[:5][['rule','mae','bias','rmse']]
html=f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Echoes of AI | Effort across two tasks</title>
<style>body{{margin:36px auto;padding:0 20px;max-width:800px;color:#18324b;font:16px/1.5 system-ui}}h1,h2{{line-height:1.15}}h2{{margin-top:30px}}b,a{{color:#00736a}}table{{width:100%;border-collapse:collapse;font-size:14px}}td,th{{text-align:right;padding:6px;border-bottom:1px solid #d5e0e6}}td:first-child,th:first-child{{text-align:left}}th{{background:#163450;color:white}}svg{{width:100%;font:14px system-ui;fill:#18324b}}section{{break-before:page}}@media print{{body{{font-size:13px;margin:0}}}}</style>
<b>ECHOES OF AI &nbsp; / &nbsp; SECONDARY ANALYSIS</b>
<h1>What happens to the time difference after one change?</h1>
<p>Developers implemented a Java feature with or without AI. Different developers then extended the solutions manually. Group labels always describe the original implementation.</p>
<h2>Published comparisons reproduced</h2>
{table(pd.DataFrame(phase)[['phase','n_ai','n_manual','median_ai','median_manual','median_reduction_pct']],['Phase','AI n','Manual n','AI min','Manual min','Median gap %'])}
<p>Rank-sum tests gave p = 0.00295 and p = 0.56436 respectively. Clean durations mix timestamps and retrospective estimates. The initial groups differed in AI experience and preference.</p>
<h2>Same 45 solutions across both stages</h2>
<p>We averaged alternative extensions within each solution. The 24 AI-origin solutions averaged 335.52 minutes for implementation plus one extension. The 21 manual-origin solutions averaged 450.47 minutes. Positive percentages indicate lower mean time for AI-origin solutions.</p>
<svg viewBox="0 0 680 168" role="img" aria-label="Mean time reductions with 95 percent bootstrap intervals">{axis}{''.join(plot)}</svg>
<p>50,000 stratified bootstrap samples preserve the pairing between phases. The change in the relative difference was <b>−5.91 percentage points</b> (95% interval −21.32 to +9.42). The data allow both attenuation and amplification. This experiment measured one planned extension, with no review or long-term maintenance outcome.</p>
<section><b>ROBUSTNESS &nbsp; / &nbsp; FORECASTING</b>
<h2>How the sample changes the result</h2>
{table(s,['Sample','AI n','Manual n','Initial %','Combined %','Shift (pp)'])}
<p>A repeated anonymized key produced four extra matches in the public merged table. CodeHealth and coverage changes independently select the same 75 links. The main analysis uses 64 links with both durations. Dropping the four affected extensions gives a similar combined difference. Clock-only and report-only subsets differ in both membership and measurement.</p>
<h2>Forecasting one unseen AI-origin solution</h2>
{table(f,['Rule','MAE (min)','Bias (min)','RMSE (min)'])}
<p>The uniform rule applies the training implementation time ratio to both tasks. It has the smallest observed MAE, yet underestimates combined time by 26.61 minutes on average. Applying the adjustment only to implementation increases MAE by 10.12 minutes (95% interval −17.62 to +37.55). The ranking remains uncertain. Zero mean bias for the leave-one-out mean follows algebraically.</p>
<p>Each fold excludes the target and all its extensions. All 24 targets come from one application. These results describe within-study prediction. They cannot establish an AI effect on total delivery effort.</p>
<p><a href="https://doi.org/10.1007/s10664-026-10889-1">Borg et al. (2026)</a> · <a href="https://github.com/codescene-research/echoes-of-ai-emse-2025">Original replication package</a></p></section></html>"""
(out/'Echoes_Findings.html').write_text(html,encoding='utf-8')
