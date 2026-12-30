import numpy as np
names=['M0','M1','M2','M3','M4','M5','M6','M7','M8','M9','M10']
def predict(w,train,test,context):
    a,p,q,u,v,complete,ix=context
    target=a&complete
    # Every row of w is a vector of developer multiplicities.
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
