"""Audit Late, reproduce archived estimates and explore measurement sensitivity."""
from pathlib import Path
import numpy as np,pandas as pd
O=Path('results');O.mkdir(exist_ok=True)
raw=pd.read_csv('inputs/late.csv')
raw['id']=raw.index
raw['a']=raw.treatmentAssignment.eq('AI-allowed').astype(int)
raw['p']=raw.estimatedTimeWithoutAI;raw['q']=raw.estimatedTimeWithAI
raw['u']=raw.initialImplementationTime;raw['v']=raw.postReviewImplementationTime
raw['t']=raw.u+raw.v
complete=raw[raw.status=='complete']
assert len(raw)==raw.id.nunique()==1134 and len(complete)==828 and complete.v.notna().all() and (complete.v==0).sum()==527
assert raw.groupby('developerId').isPanelDeveloper.nunique().max()==1
valid=raw[~raw.status.isin(['cheating','corrupted'])]
total=complete.query('t>0 and p>0 and q>0')
matched=total.query('u>0')
old=raw.query("status!='ditched' and u>0 and p>0")
assert (len(old),len(total),len(matched))==(900,827,824)
raw.groupby(['status','isPanelDeveloper','a']).agg(tasks=('id','size'),developers=('developerId','nunique'),zeros=('v',lambda x:x.eq(0).sum()),missing=('v',lambda x:x.isna().sum())).to_csv(O/'flow.csv')
def sub(d,j):return d if j==0 else d[d.isPanelDeveloper==(j==1)]
def draws(d,seed,n):
    ix,ids=pd.factorize(d.developerId);k=len(ids)
    rng=np.random.default_rng(seed)
    yield np.ones((1,len(d)))
    for _ in range(n//250):
        z=rng.integers(k,size=(250,k))
        wt=np.zeros((250,k));np.add.at(wt,(np.arange(250)[:,None],z),1)
        yield wt[:,ix]
def gain(d,y,w):
    x=np.log(d.p.to_numpy());a=d.a.to_numpy()
    c=x-(w@x/w.sum(1))[:,None];r=a-(w@a/w.sum(1))[:,None]
    r-=c*((w*c*r).sum(1)/(w*c*c).sum(1))[:,None]
    beta=(w*r@np.log(np.asarray(y)))/(w*r*r).sum(1)
    return 100*np.expm1(-beta)
def stat(d,w,extended=True):
    t=d.t.to_numpy();p=d.p.to_numpy();a=d.a.to_numpy()
    g=gain(d,t,w)
    u=d.u.to_numpy();v=d.v.to_numpy();first=gain(d,u,w)
    def mean(z,k,m=1):
        ww=w*(a==k)*m
        den=ww.sum(1);return np.divide(ww@z,den,out=np.full(len(den),np.nan),where=den>0)
    def diff(z,m=1):return mean(z,1,m)-mean(z,0,m)
    ratio=100*((mean(t,0)/mean(p,0))/(mean(t,1)/mean(p,1))-1)
    values=[first,g,g-first,ratio,diff(v),100*diff((v>0).astype(float)),diff(v,v>0)]
    for k in (5,15,30):
        values.append(gain(d,t+k*(v==0),w))
    return np.array(values).T
def resample(d,seed,n,extended):
    z=np.vstack([stat(d,w,extended) for w in draws(d,seed,n)])
    assert np.isfinite(z[:,:6]).all() and np.isfinite(z[:,7:]).all()
    if extended: counts.append([len(d),int(np.isfinite(z[1:,6]).sum()),*np.quantile(z[1:,2],[.05,.95])])
    return z[0],np.nanpercentile(z[1:],[2.5,97.5],axis=0)
def single(d,y):return gain(d,y,np.ones((1,len(d))))[0]
counts=[];rows=[];comp=[];effects=[];attr=[];arms=[];het=[];zeros=[];grid=[]
def trimmean(x,r,high):
    v=np.sort(x)
    if high:v=v[::-1]
    count=len(x)*(1-r);w=np.clip(count-np.arange(len(x)),0,1)
    return np.average(v,weights=w)
for j,label in enumerate(['All','Panel','New']):
    d=sub(total,j);m=sub(matched,j);z=sub(old,j)
    vals,bci=resample(m,42,5000,True)
    clean=z[~z.status.isin(['corrupted','cheating'])]
    oldg=single(z,z.u);cg=single(clean,clean.u)
    comp.append([label,len(z),oldg,len(clean),cg,len(m),vals[0],vals[1],vals[2],*bci[:,2],single(d,d.t),single(d,d.t)-oldg,single(d,d.t)-cg])
    metrics=['initial','total','paired_shift_pp','normalized_minutes','post_diff_minutes','post_positive_diff_pp','positive_minutes_diff','zeros_plus_5','zeros_plus_15','zeros_plus_30']
    for k,key in enumerate(metrics):effects.append([label,key,vals[k],*bci[:,k],counts[-1][1] if k==6 else 5000])
    for arm,q in m.groupby('a'):
        arms.append([label,arm,len(q),q.v.eq(0).sum(),q.v.mean(),q.v[q.v>0].mean(),q.v.sum()/q.u.sum()])
    for k in (0,5,15,30,60):
        for arm in (0,1):
            zeros.append([label,arm,k,single(m,m.t+k*(m.v==0)*(m.a==arm))])
    for ident in m.developerId.unique():
        rest=m[m.developerId!=ident];tg=single(rest,rest.t)
        het.append([label,ident,tg,tg-single(rest,rest.u)])
    # Randomized tasks, excluding flagged rows. Trim on the same positive-total selection criterion.
    f=sub(valid,j)
    for cohort in [f]:
        rates=cohort.groupby('a').status.apply(lambda s:s.eq('complete').mean())
        sel=cohort.groupby('a').apply(lambda x: x.id.isin(d.id).mean(),include_groups=False)
        score=np.log(d.t/d.p);hi=int(sel[1]>sel[0]);r=1-sel[1-hi]/sel[hi]
        bounds=sorted([100*np.expm1((1-2*hi)*(trimmean(score[d.a==hi],r,b)-score[d.a!=hi].mean())) for b in (True,False)])
        attr.append([label,len(f),rates[0],rates[1],sel[0],sel[1],hi,r,100*np.expm1(score[d.a==0].mean()-score[d.a==1].mean()),*bounds])
for name,cols,records in [
('boundary','cohort n_old initial_old n_clean initial_clean n_matched initial_matched total_matched shift_pp low high total_eligible shift_old_pp shift_clean_pp',comp),
('effects','cohort metric estimate low high bootstrap_valid',effects),('post','cohort ai n zeros mean mean_positive post_over_initial',arms),
('asymmetric_zeros','cohort changed_arm add_minutes gain',zeros),('influence','cohort omitted gain shift_pp',het),
('selection','cohort n completion0 completion1 selection0 selection1 trimmed_arm fraction gain_ratio gain_low gain_high',attr)]:
    frame=pd.DataFrame(records,columns=cols.split());frame.to_csv(O/(name+'.csv'),index=False)
