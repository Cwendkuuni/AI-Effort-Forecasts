import pandas as pd,numpy as np
d=pd.read_csv('inputs/links.csv')
def summarize(d):
    x=d.dropna().groupby('solution').agg(ai=('ai_a','first'),initial=('initial_seconds','first'),evolution=('evolution_seconds','mean'),n=('solution','size'))
    x[['initial','evolution']]/=60
    return x
q=summarize(d)
assert len(q)==45 and q.n.sum()==64 and q.ai.sum()==24
print(q.groupby('ai').mean())
q.to_csv('results/solutions.csv')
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
rng=np.random.default_rng(20261228)
def boot(x):
    return x[rng.integers(len(x),size=(50000,len(x)))].mean(axis=1)
dist=metrics(*map(boot,split(q)))
point=metrics(*[x.mean(axis=0) for x in split(q)])
res=pd.DataFrame([[k,v,*np.percentile(dist[k],[2.5,97.5])] for k,v in point.items()],columns=['metric','estimate','lo','hi'])
res.to_csv('results/echo.csv',index=False)
print(res.round(3))
alt={}
for name,t in [('equal_link',q.loc[q.index.repeat(q.n)]),('drop_collision',summarize(d[~d.collision]))]:
    alt[name]=metrics(*[x.mean(axis=0) for x in split(t)])
pd.DataFrame(alt).T.to_csv('results/alternatives.csv')
print(pd.DataFrame(alt).T.shift_pp)
