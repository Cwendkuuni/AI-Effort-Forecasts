"""Retrospective checks. Positive differences indicate deterioration. No threshold tuning on test developers."""
from pathlib import Path
import numpy as np,pandas as pd
root=Path(__file__).resolve().parent
def read(n):return pd.read_csv(root/'inputs'/(n+'.csv'))
def evaluate(z,out):
 out.mkdir(parents=True,exist_ok=False)
 rows=[];sens=[];leave=[];folds=[];ci=[]
 for group,d in z.items():
    i=pd.factorize(d.dev)[0];k=i.max()+1
    p,q,y=[d[c].to_numpy(float) for c in ['M0','M2','total']]
    assert np.isfinite([p,q,y]).all() and (p>0).all() and (y>0).all()
    def policy(t):return np.where(p>t,q,p)
    def score(f):return np.abs(f-y).mean()
    grid=[0,60,120,180,240,300,360,480,np.inf]
    for t in grid:
        f=policy(t)
        sens.append([group,t,sum(p>t),score(f),score(f)-score(p),(f-y).sum()/60])
    chosen=policy(240);mask=p>240
    rules={'M0':p,'M2':q,'Selective':chosen}
    if group=='Discovery':
        cv=np.zeros_like(p)
        for j in range(k):
            # prefer less intervention when training scores tie
            test=i==j
            t=min(grid,key=lambda t:(abs(policy(t)-y)[~test].mean(),-t))
            cv[test]=policy(t)[test]
            folds.append([j+1,test.sum(),t])
        rules['LODO_selection']=cv
    for name,f in rules.items():
        err=f-y
        rows.append([group,name,len(p),k,mask.sum(),len(set(i[mask])),sum(p==240),score(f),score(f)-score(p),score(f)-score(q),err.sum()/60,abs(err.sum())/60,np.maximum(-.75*err,.25*err).mean()])
    for name,base in [('M0',p),('M2',q)]:
        delta=abs(chosen-y)-abs(base-y)
        for j in range(k):
            keep=i!=j
            leave.append([group,name,j+1,keep.sum(),mask[keep].sum(),delta[keep].mean()])
        rng=np.random.default_rng(216240)
        w=rng.multinomial(k,np.full(k,1/k),size=20000)
        vals=(w@np.bincount(i,weights=delta))/(w@np.bincount(i))
        ci.append([group,name,delta.mean(),*np.quantile(vals,[.025,.975]),np.mean((w@np.bincount(i,weights=mask.astype(float)))==0)])
 def write(name,data,cols):
    pd.DataFrame(data,columns=cols.split()).to_csv(out/(name+'.csv'),index=False)
 write('scores',rows,'group rule n dev above240 dev_above240 exactly240 MAE delta_M0 delta_M2 signed_h abs_total_h pinball75')
 write('thresholds',sens,'group threshold_min affected MAE delta_M0 signed_h')
 write('omit_developer',leave,'group reference omitted n affected delta')
 write('selection_folds',folds,'fold n threshold_min')
 write('conditional_bootstrap',ci,'group ref delta low high share_draws_without_affected_tasks')
 print(pd.read_csv(out/'scores.csv').round(3).to_string(index=False))
if __name__=='__main__':
 import sys
 h=read('held').dropna(subset=['total']).rename(columns={'dev_id':'dev'})
 t=read('transfer').rename(columns=lambda c:c.removeprefix('Transfer_')).rename(columns={'developerId':'dev'})
 a=read('early')
 for dev,d in h.groupby('dev'):
    train=a[a.dev_id!=dev]
    m=np.exp(-np.log(train.predicted_time_no_ai/train.predicted_time_ai_allowed).mean())
    np.testing.assert_allclose(d.M2,d.M0*m)
 m=np.exp(-np.log(a.predicted_time_no_ai/a.predicted_time_ai_allowed).mean())
 np.testing.assert_allclose(t.M2,t.M0*m)
 cohorts={'Discovery':t[~t.isPanelDeveloper],'Returning':t[t.isPanelDeveloper],'Early':h}
 assert list(map(len,cohorts.values()))==[388,71,127]
 evaluate(cohorts,Path(sys.argv[1]) if len(sys.argv)>1 else root/'rerun')
