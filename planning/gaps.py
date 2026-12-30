"""Descriptive calibration gaps within METR cohorts and assignment arms."""
from pathlib import Path
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parent
def read(name):return pd.read_csv(root/'inputs'/(name+'.csv'))
early=read('early').rename(columns={'dev_id':'id','predicted_time_no_ai':'p','ai_treatment':'arm'})
early['y']=early.initial_implementation_time+early.post_review_implementation_time
early=early.dropna(subset=['y'])
late=read('late').rename(columns={'developerId':'id','estimatedTimeWithoutAI':'p'})
late=late.query("status=='complete' and p>0 and estimatedTimeWithAI>0 and initialImplementationTime>0").copy()
late['arm']=late.treatmentAssignment.eq('AI-allowed').astype(int)
late['y']=late.initialImplementationTime+late.postReviewImplementationTime
rows=[];loo=[]
for wave,data in [('Early',early),('Late new',late[~late.isPanelDeveloper]),('Late returning',late[late.isPanelDeveloper])]:
 for arm in [1,0]:
    d=data[data.arm==arm].copy()
    assert ((d.p>0)&(d.y>0)).all()
    d=d.iloc[np.argsort((d.y/d.p).values,kind='stable')]
    ix,ids=pd.factorize(d.id,sort=True)
    p=d.p.values;y=d.y.values;k=len(ids)
    def fit(w):
        freq=w[:,ix]
        cumulative=np.cumsum(freq*p,axis=1)
        total=cumulative[:,-1]
        med=(y/p)[(2*cumulative>=total[:,None]).argmax(1)]
        avg=(freq*y).sum(1)/total
        return np.column_stack([med,avg,avg-med])
    point=fit(np.ones((1,k)))[0]
    drop=fit(1-np.eye(k))
    seed=27001+len(rows)
    rng=np.random.default_rng(seed)
    sim=np.vstack([fit(rng.multinomial(k,np.full(k,1/k),size=250)) for _ in range(80)])
    name='Allowed' if arm else 'Disallowed'
    record=dict(cohort=wave,assignment=name,tasks=len(d),developers=k,seed=seed)
    for j,key in enumerate(['task','total','gap']):
        record[key]=point[j]
        record[key+'_lo'],record[key+'_hi']=np.quantile(sim[:,j],[.025,.975])
    record.update(loo_min=drop[:,2].min(),loo_max=drop[:,2].max(),opposite_pct=100*np.mean((sim[:,0]-1)*(sim[:,1]-1)<0))
    rows.append(record)
    for dev,v in zip(ids,drop):loo.append([wave,name,dev,*v])
out=root/'results';out.mkdir(exist_ok=True)
df=pd.DataFrame(rows);print(df.round(4).to_string(index=False))
df.to_csv(out/'gaps.csv',index=False)
pd.DataFrame(loo,columns=['cohort','assignment','omitted','task','total','gap']).to_csv(out/'gap_omissions.csv',index=False)
with open(out/'gaps.tex','w') as f:
    for r in rows:
        cells=[r['cohort'],r['assignment'],str(r['tasks']),str(r['developers'])]
        for key in ['task','total','gap']:
            cells.append(r'$%.2f\,[%.2f,%.2f]$'%(r[key],r[key+'_lo'],r[key+'_hi']))
        print(' & '.join(cells)+r' \\',file=f)
