"""METR Early. Independent, paired developer bootstrap. Times in minutes."""
from pathlib import Path
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parent
out=root/'results';out.mkdir(exist_ok=True)
df=pd.read_csv(root/'inputs/early.csv')
dev=df.dev_id.to_numpy()
a=df.ai_treatment.to_numpy()
p=df.predicted_time_no_ai.to_numpy()
q=df.predicted_time_ai_allowed.to_numpy()
x=np.log(p)
ini=df.initial_implementation_time.to_numpy()
post=df.post_review_implementation_time.to_numpy()
ok=np.isfinite(post)
assert len(df)==df.issue_id.nunique()==246 and len(set(dev))==16
assert (a.sum(),(~ok).sum(),a[~ok].sum())==(136,16,9)
assert min(p.min(),q.min(),ini.min())>0 and (post[ok]>=0).all()
def regression(t,w):
    # Frisch-Waugh-Lovell, weighted by cluster multiplicities
    def center(v):return v-(w@v/w.sum(1))[:,None]
    u=center(x);r=center(a);r-=u*((w*r*u).sum(1)/(w*u*u).sum(1))[:,None]
    b=(r*w*np.log(t)).sum(1)/(r*w*r).sum(1)
    return 100*np.expm1(-b)
def ppml(t,w):
    # Profile both arm intercepts; Newton solve for the common slope.
    b=np.ones(len(w));target=(t*w*x).sum(1)
    for step in range(60):
        z=np.exp(b[:,None]*(x-x.mean()))
        score=target.copy();h=0;scale=[]
        for arm in [0,1]:
            v=w*(a==arm);s=(v*t).sum(1);m=v*z;den=m.sum(1)
            mean=(m@x)/den
            score-=s*mean;h+=s*((m@(x*x))/den-mean**2)
            scale.append(s/den)
        if np.max(abs(score/h))<1e-11:break
        b+=np.clip(score/h,-1,1)
    else:raise ArithmeticError('PPML did not converge')
    return 100*(scale[0]/scale[1]-1)
def evaluate(w):
    def agg(y,g,valid=1):
        m=w*(a==g)*valid
        return (m@np.nan_to_num(y))/m.sum(1)
    def byarm(y):
        return np.where(a, y[1][:,None],y[0][:,None])
    means=[agg(post,g,ok) for g in [0,1]]
    mu=byarm(means)
    def total(fill):return ini+np.where(ok,post,fill)
    t=total(mu)
    gain=regression(t,w);first=regression(ini,w)
    def median(g):
        ix=np.where(ok&(a==g))[0];ix=ix[np.argsort(post[ix])]
        c=np.cumsum(w[:,ix],1);n=c[:,-1]
        return sum(post[ix[(c<=k[:,None]).sum(1)]] for k in [(n-1)//2,n//2])/2
    med=byarm([median(g) for g in [0,1]])
    pool=(w@np.nan_to_num(post))/(w@ok)
    ratio=[(w*(a==g)*t).sum(1)/(w@(p*(a==g))) for g in [0,1]]
    exp=100*np.expm1(w@np.log(p/q)/w.sum(1))
    d=dict(expected=exp,primary=gain,gap_pp=exp-gain,time_change=100*(1/(1+gain/100)-1),
           zero=regression(total(0),w),pooled=regression(total(pool[:,None]),w),
           median=regression(total(med),w),complete=regression(total(0),w*ok),
           ppml=ppml(t,w),normalized_minutes=100*(ratio[0]/ratio[1]-1),
           initial=first,shift_pp=gain-first,post_mean_diff_min=means[1]-means[0],
           post_relative=100*(means[1]/means[0]-1),
           post_positive_diff_pp=100*(agg(post>0,1,ok)-agg(post>0,0,ok)),
           positive_mean_diff_min=agg(post,1,post>0)-agg(post,0,post>0))
    for k in [0,.5,1,2,4]:d['ai_missing_x'+str(k)]=regression(total(mu*np.where(a,k,1)),w)
    return pd.DataFrame(d)
ids=pd.unique(dev);rng=np.random.default_rng(20260922)
weights=rng.choice(len(ids),size=(20000,len(ids)),replace=True)
counts=np.array([np.bincount(z,minlength=len(ids)) for z in weights])
idx=pd.Index(ids).get_indexer(dev)
point=evaluate(np.ones((1,len(df)))).iloc[0]
boot=pd.concat([evaluate(batch[:,idx]) for batch in np.array_split(counts,100)],ignore_index=True)
assert np.isfinite(boot).all().all()
summary=pd.DataFrame(dict(estimate=point,lo=boot.quantile(.025),hi=boot.quantile(.975),draws=len(boot)))
summary.rename_axis('metric').to_csv(out/'early.csv')
