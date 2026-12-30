"""E7 and E8. Out-of-developer predictions, paired bootstrap with full refits."""
from pathlib import Path
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parent
out=root/'analysis';out.mkdir(exist_ok=True)
data=pd.read_csv(root/'inputs/early.csv')
dev=data.dev_id.to_numpy()
a=data.ai_treatment.to_numpy()==1
p=data.predicted_time_no_ai.to_numpy()
q=data.predicted_time_ai_allowed.to_numpy()
u=data.initial_implementation_time.to_numpy()
v=data.post_review_implementation_time.to_numpy()
complete=np.isfinite(v); target=a&complete
ids,ix=np.unique(dev,return_inverse=True)
assert len(ids)==16 and target.sum()==127 and a.sum()==136
names=['M0','M1','M2','M3','M4','M5','M6','M7','M8','M9','M10']
def predict(hold,w):
    # Every row of w is a vector of developer multiplicities.
    train=(dev!=hold);test=a&~train
    assert np.all(w[:,ids==hold]==0)
    def weight(mask):
        z=w[:,ix[mask]]
        return z/z.sum(1,keepdims=True)
    def line(mask,y):
        z=weight(mask);x=p[mask];m=z@x;n=z@y[mask]
        b=(z@(x*y[mask])-m*n)/(z@(x*x)-m*m)
        return n[:,None]+b[:,None]*(p[test]-m[:,None])
    z=weight(train)
    g=np.expm1(z@np.log(p[train]/q[train]))[:,None]
    # Experimental productivity, fitted on training developers only.
    mu=[]
    for arm in (False,True):
        m=train&complete&(a==arm)
        mu.append(weight(m)@v[m])
    obs=u[train]+np.where(complete[train],v[train],np.where(a[train],mu[1][:,None],mu[0][:,None]))
    x=np.log(p[train]);t=a[train].astype(float)
    xc=x-(z@x)[:,None];tc=t-(z@t)[:,None]
    residual=tc-xc*((z*xc*tc).sum(1)/(z*xc*xc).sum(1))[:,None]
    beta=(z*residual*np.log(obs)).sum(1)/(z*residual**2).sum(1)
    ge=np.expm1(-beta[:,None])
    init=line(train&a,u)
    post=line(train&target,v)
    pooled=line(train&target,u+v)
    same=line(train&target,u)+post
    assert np.allclose(pooled,same,atol=1e-8)
    base=np.broadcast_to(p[test],init.shape)
    # Naive gain subtraction, inverse mapping, personal estimate, and four benchmarks.
    m=train&target;vals=(u+v)[m];order=np.argsort(vals)
    cum=w[:,ix[m]][:,order].cumsum(1);n=cum[:,-1]
    med=sum(vals[order[(cum<=k[:,None]).sum(1)]] for k in [(n-1)//2,n//2])/2
    return np.maximum(0,np.stack([base,base*(1-g),base/(1+g),np.broadcast_to(q[test],init.shape),
                    init,init+post,pooled,np.broadcast_to(med[:,None],init.shape),base*(1-ge),base/(1+ge),base+mu[1][:,None]],axis=2))
def loo(weights):
    for j,d in enumerate(ids):
        w=weights.copy();w[:,j]=0
        yield j, (dev==d)&a, predict(d,w)
one=np.ones((1,len(ids)),int)
pred=np.zeros((len(a),len(names)));rad=np.zeros_like(pred);folds=[]
for j,mask,b in loo(one):
    pred[mask]=b[0];res=[]
    # Inner folds omit both the outer developer and the calibration developer.
    for k,h in enumerate(ids):
        if j==k:continue
        w=one.copy();w[:,[j,k]]=0
        z=(dev==h)&a
        res.extend(np.abs(predict(h,w)[0][complete[z]]-(u+v)[z&complete,None]))
    rad[mask]=np.quantile(res,.90,axis=0,method='higher')
    folds.append([ids[j],sum(a&~mask),sum(target&~mask),mask.sum(),sum(mask&target),100*np.expm1(np.mean(np.log(p[dev!=ids[j]]/q[dev!=ids[j]])))])
pd.DataFrame(folds,columns=['held_dev','train_initial','train_total','test_initial','test_total','gain_pct']).to_csv(out/'folds.csv',index=False)
records=data.loc[a,['issue_id','dev_id','initial_implementation_time','post_review_implementation_time']].copy()
records['total']=(u+v)[a]
metrics=[];perdev=[]
for k,name in enumerate(names):
    lo=np.maximum(0,pred[:,k]-rad[:,k]);hi=pred[:,k]+rad[:,k]
    records[name]=pred[a,k];records[name+'_lo']=lo[a];records[name+'_hi']=hi[a]
    for label,mask,y in [('total',target,u+v),('initial',a,u),('matched_initial',target,u),('missing_as_zero',a,u+np.nan_to_num(v))]:
        err=pred[mask,k]-y[mask];ab=abs(err)
        macro=np.mean([ab[dev[mask]==d].mean() for d in ids])
        metrics.append([label,name,len(ab),ab.mean(),np.sqrt(np.mean(err**2)),np.median(ab),100*ab.sum()/y[mask].sum(),err.mean(),macro,err.sum()/60])
    for d in ids:
        mask=target&(dev==d)
        perdev.append([d,name,mask.sum(),abs(pred[mask,k]-(u+v)[mask]).mean(),np.mean(((u+v)[mask]>=lo[mask])&((u+v)[mask]<=hi[mask])),(hi-lo)[mask].mean()])
records.to_csv(out/'predictions.csv',index=False)
metrics=pd.DataFrame(metrics,columns='endpoint model n MAE RMSE MedAE WAPE_pct bias macro_MAE sum_error_hours'.split())
metrics.to_csv(out/'metrics.csv',index=False)
perdev=pd.DataFrame(perdev,columns='developer model n MAE coverage width'.split())
perdev.to_csv(out/'developer.csv',index=False)
print(metrics[metrics.endpoint=='total'].round(2).to_string(index=False))
# Resample whole developers. All copies of the held developer stay out of training.
rng=np.random.default_rng(20261228)
W=rng.multinomial(len(ids),np.ones(len(ids))/len(ids),size=20000)
assert np.all((W>0).sum(1)>=3)
def scores(weights):
    tot=0;port=0;signed=0
    for j,m,b in loo(weights):
        losses=abs(b[:,complete[m],:]-(u+v)[target&m,None])
        errors=(b[:,complete[m],:]-(u+v)[target&m,None]).sum(1)
        port=port+weights[:,j,None]*abs(errors)
        signed=signed+weights[:,j,None]*errors
        tot=tot+weights[:,j,None]*losses.sum(axis=1)
    n=weights[:,ix[target]].sum(1)[:,None]
    return np.stack([tot/n,port/n,signed/n],axis=1)
allpoint=scores(one)[0];point=allpoint[0]
assert np.allclose(point,metrics[metrics.endpoint=='total'].MAE)
allboot=np.vstack([scores(w) for w in np.array_split(W,80)])
boot=allboot[:,0,:];assert np.isfinite(allboot).all()
M=perdev.pivot(index='developer',columns='model',values='MAE')
diffs=[]
pairs=[(2,0),(2,1),(3,0),(4,0),(5,0),(5,3),(5,4),(5,6),(5,7),(6,0),(6,3),(6,7),(9,8),(9,0),(10,0),(5,10),(5,1),(5,2)]
for k,h in pairs:
    lo,hi=np.quantile(boot[:,k]-boot[:,h],[.025,.975])
    diffs.append([names[k],names[h],point[k]-point[h],lo,hi,sum(M[names[k]]<M[names[h]])])
contr=pd.DataFrame(diffs,columns='model reference MAE_delta lower upper dev_wins'.split())
contr.to_csv(out/'paired.csv',index=False);print(contr.round(2).to_string(index=False))
records.to_csv(root/'inputs/held.csv',index=False)
