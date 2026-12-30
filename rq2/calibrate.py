"""Loss-specific multipliers fitted only on complete Early tasks."""
from compare import read,save
import numpy as np
rng=np.random.default_rng(20261229)
r=[x for x in read('early') if x['post_review_implementation_time']]
ids=sorted(set(x['dev_id'] for x in r))
d,a,p,q,y=np.array([(ids.index(x['dev_id']),int(float(x['ai_treatment'])),float(x['predicted_time_no_ai']),float(x['predicted_time_ai_allowed']),float(x['initial_implementation_time'])+float(x['post_review_implementation_time'])) for x in r]).T
d=d.astype(int)
assert len(y)==230 and (p>0).all() and (q>0).all()
s=np.zeros((16,2,7))
for i in range(len(d)):
    v=np.log(p[i]);s[d[i],int(a[i])]+=[1,v,y[i],v*v,v*y[i],p[i],q[i]]
def weighted(w,z):
    # Minimize sum of absolute task losses by a weighted median of y/z.
    k=np.flatnonzero(a==1)
    k=k[np.argsort(y[k]/z[k])]
    u=np.cumsum(w[:,d[k]]*z[k],axis=1)
    return (y[k]/z[k])[np.argmax(u>=u[:,[-1]]/2,axis=1)]
def fit(w):
    n,x,t,xx,xy,h,j=np.einsum('bd,daj->baj',w,s).transpose(2,0,1)
    c=x.sum(1)/n.sum(1)
    b=(xy-x*t/n)/(xx-x*x/n)
    v=t/n+b*(c[:,None]-x/n)
    m=v[:,1]/v[:,0];ctrl=t[:,0]/h[:,0]
    return np.stack([np.ones(len(w)),np.ones(len(w)),ctrl,m,ctrl*m,t[:,1]/h[:,1],t[:,1]/j[:,1],weighted(w,p),weighted(w,q)],axis=1)
names=['P','Q','C0_P','Std_P','C0_Std_P','Total_P','Total_Q','L1_P','L1_Q']
out=[];paired=[];factors=[];omit=[]
for wave in ['Early','LateNew']:
    early=wave=='Early'
    key='dev_id' if early else 'developerId'
    rows=[x for x in read('held' if early else 'transfer') if x['total'] and x.get('isPanelDeveloper','False')=='False']
    devs=ids if early else sorted(set(x[key] for x in rows))
    train=np.vstack([np.ones(16),rng.multinomial(16,[1/16]*16,size=20000)])
    test=train if early else np.vstack([np.ones(len(devs)),rng.multinomial(len(devs),[1/len(devs)]*len(devs),size=20000)])
    err=np.zeros((len(train),len(names)));cnt=np.zeros(len(train));signed=np.zeros_like(err);absdev=np.zeros(len(names))
    if not early:fixed=fit(train)
    per=[]
    for u,dev in enumerate(devs):
        if early:
            w=train.copy();w[:,u]=0;f=fit(w)
        else:f=fixed
        assert np.isfinite(f).all() and (f>0).all()
        if early or u==0:factors.append(dict(fold=dev if early else 'all_early',**dict(zip(names,f[0]))))
        total=np.zeros(len(names))
        for x in rows:
            if x[key]!=dev:continue
            pp=float(x['M0' if early else 'Transfer_M0']);qq=float(x['M3' if early else 'Transfer_M3'])
            diff=f*np.array([pp,qq,pp,pp,pp,pp,qq,pp,qq])-float(x['total'])
            err+=test[:,u,None]*abs(diff);signed+=test[:,u,None]*diff
            cnt+=test[:,u];total+=diff[0]
        absdev+=abs(total)
        per.append(total)
    for i,k in [(6,1),(6,0),(7,0),(8,1),(4,2)]:
        o=np.array(per)
        net=np.abs(o.sum(0)-o)
        delta=net[:,i]-net[:,k]
        omit.append(dict(sample=wave,model=names[i],ref=names[k],omissions=len(o),closer=int((delta<0).sum()),min_h=delta.min()/60,max_h=delta.max()/60))
    err/=cnt[:,None]
    for i,m in enumerate(names):
        out.append(dict(sample=wave,rule=m,n=int(cnt[0]),mae_min=err[0,i],signed_h=signed[0,i]/60,abs_dev_h=absdev[i]/60))
    for i,k in [(1,0),(2,0),(3,0),(4,0),(4,2),(4,3),(5,0),(6,1),(7,0),(8,1),(8,7),(6,5),(8,6),(7,5)]:
        dif=err[:,i]-err[:,k];lo,hi=np.quantile(dif[1:],[.025,.975])
        paired.append(dict(sample=wave,model=names[i],reference=names[k],delta=dif[0],lower=lo,upper=hi))
save('omissions',omit);save('calibration',out);save('deltas',paired);save('factors',factors)
