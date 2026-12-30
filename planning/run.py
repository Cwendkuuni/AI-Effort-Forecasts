"""Exploratory paired checks of a fixed snapshot. All times in minutes unless labeled."""
import os
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
import numpy as np,pandas as pd
from rules import predict
os.chdir(Path(__file__).resolve().parent)
Path('results').mkdir(exist_ok=True)
def read(s):return pd.read_csv('inputs/'+s+'.csv')
def save(s,x):pd.DataFrame(x).to_csv('results/'+s+'.csv',index=False)
e=read('early').rename(columns=dict(dev_id='id',ai_treatment='a',predicted_time_no_ai='p',predicted_time_ai_allowed='q',initial_implementation_time='u',post_review_implementation_time='v'))
l=read('late').rename(columns=dict(developerId='id',estimatedTimeWithoutAI='p',estimatedTimeWithAI='q',initialImplementationTime='u',postReviewImplementationTime='v'))
l['a']=l.treatmentAssignment.eq('AI-allowed').astype(int)
l['y']=l.u+l.v
full=l.query("status=='complete' and p>0 and q>0 and u>0")
new=full[~full.isPanelDeveloper]
x=new.query('a==1')
panel=full.query('isPanelDeveloper and a==1')
assert len(x)==388 and len(panel)==71 and len(new)==687
def arr(z):return np.array(z)
def design(t):return (arr(t.a)==1,arr(t.p),arr(t.q),arr(t.u),arr(t.v),arr(t.v.notna()),pd.factorize(t.id)[0])
train=np.arange(len(e)+len(new))<len(e)
C=design(pd.concat([e,new]))
K=e.id.nunique()
def factors(w):
    # Evaluate at the first positive P. All three rules scale every P identically.
    return predict(w,train,~train,C)[:,0,[2,8,9]]/new.p.iloc[0]
f=factors(np.ones((1,K),int))[0]
P,Y=arr(x.p),arr(x.y)
for j,m in enumerate([2,8,9]):
    np.testing.assert_allclose(f[j]*P,read('transfer').query('not isPanelDeveloper')['Transfer_M'+str(m)])
g=1/f[0]-1
metrics=[]
def score(group,d,models):
 for target in ['u','y']:
    y=arr(d[target])
    for name,q in models.items():
        a=q-y
        assert min(q)>0 and min(y)>0
        metrics.append(dict(group=group,n=len(y),dev=d.id.nunique(),target=target,model=name,mae=abs(a).mean(),mdae=np.median(abs(a)),rmse=np.mean(a*a)**.5,mean_log_ratio=np.log(q/y).mean(),mean_abs_log=np.abs(np.log(q/y)).mean(),pinball75=np.maximum(-.75*a,.25*a).mean(),signed_h=a.sum()/60,dev_abs_h=pd.Series(a).groupby(arr(d.id)).sum().abs().sum()/60))
for name,d in [('New',x),('Returning',panel),('Disallowed',new.query('a==0'))]:
    p=arr(d.p)
    models=dict(M0=p,M1=p*(1-g),M2=p*f[0],M8=p*f[1],M9=p*f[2])
    if name=='New':models.update(Peng=p*.442,Paradis=p*.79,Cui_stress=p/1.2608,posthoc=p*np.where(p>240,f[0],1))
    score(name,d,models)
h=read('held').dropna(subset=['total']).rename(columns={'dev_id':'id','initial_implementation_time':'u','total':'y'})
score('Early',h,{m:arr(h[m]) for m in ['M0','M1','M2','M8','M9']})
save('metrics',metrics)
# Refitted paired cluster intervals. Resample each wave independently.
B=20000;out=[]
def interval(label,pt,sim):
    v=np.asarray(sim);a,b=np.nanquantile(v,[.025,.975])
    out.append(dict(contrast=label,point=pt,low=a,high=b,valid=np.isfinite(v).sum()))
def aggregate(f,w,d):
    t=arr(d.p);y=arr(d.y)
    n=w.sum(1)
    def calc(q):
        r=q-y
        dev=pd.factorize(d.id)[0]
        M=np.eye(dev.max()+1)[dev]
        # w is constant on each cluster
        return (np.sum(abs(r)*w,1)/n,(r*w).sum(1)/60,abs((r*w)@M).sum(1)/60)
    a,s,v=calc(t);b,r,u=calc(t*f[:,0,None]);c,_,_=calc(t*f[:,2,None]);j,_,_=calc(t*f[:,1,None])
    return np.array([b-a,c-a,c-j,s,r,r-s,abs(r)-abs(s),u-v,388*(abs(r)-abs(s))/n]).T
rng=np.random.default_rng(82145)
def weights(rng,d):
    ix,ids=pd.factorize(d.id);k=len(ids)
    return rng.multinomial(k,np.ones(k)/k,size=100)[:,ix]
blocks=[];arms=[];rng2=np.random.default_rng(3811)
for _ in range(B//100):
    fb=factors(rng.multinomial(K,np.ones(K)/K,size=100))
    blocks.append(aggregate(fb,weights(rng,x),x))
    w=weights(rng2,new);delta=abs(fb[:,0,None]*arr(new.p)-arr(new.y))-abs(arr(new.p)-arr(new.y))
    def arm(a):
        wt=w*(arr(new.a)==a)
        return (wt*delta).sum(1)/wt.sum(1)
    arms.append(np.stack([arm(1),arm(0),arm(1)-arm(0)],1))
point=aggregate(f[None,:],np.ones((1,len(x))),x)[0]
for k,n in enumerate('M2_M0_mae M9_M0_mae M9_M8_mae M0_signed_h M2_signed_h delta_signed_h delta_abs_h delta_dev_abs_h delta_abs_h_scaled388'.split()):
    interval(n,point[k],np.vstack(blocks)[:,k])
def change(d):return (abs(d.p*f[0]-d.y)-abs(d.p-d.y)).mean()
a,b=change(x),change(new.query('a==0'))
for i,v in enumerate([a,b,a-b]):interval(['allowed','disallowed','arm_difference'][i],v,np.vstack(arms)[:,i])
z=l.query("isPanelDeveloper and status not in ['ditched','cheating','corrupted'] and u>0 and p>0")
m=z.index.isin(panel.index.union(full.query('isPanelDeveloper and a==0').index))
assert len(z)==165 and m.sum()==137 and z[~m].status.eq('incomplete').all()
def gain(d,y,w):
    t=np.log(arr(d.p));a=arr(d.a)
    c=t-(w@t/w.sum(1))[:,None];r=a-(w@a/w.sum(1))[:,None]
    r-=c*((w*c*r).sum(1)/(w*c*c).sum(1))[:,None]
    return 100*np.expm1(-(w*r@np.log(arr(y)))/(w*r*r).sum(1))
def decomp(w):
    a=gain(z,z.u,w);b=gain(z[m],z[m].u,w[:,m]);c=gain(z[m],z[m].y,w[:,m])
    return np.stack([a-b,b-c,a-2*b+c],1)
rng=np.random.default_rng(34621)
db=np.vstack([decomp(weights(rng,z)) for _ in range(B//100)])
for i,v in enumerate(decomp(np.ones((1,len(z))))[0]):interval(['restriction_pp','revision_pp','contrast_pp'][i],v,db[:,i])
save('intervals',out)
print(pd.DataFrame(out).round(3).to_string(index=False))
print(z.id.nunique(),z[m].id.nunique(),panel.id.nunique(),f)
# Duration strata use pre-assignment estimates only. Post hoc.
bands=[]
for lo,hi in [(0,60),(60,120),(120,240),(240,np.inf)]:
 d=x[(x.p>lo)&(x.p<=hi)]
 bands.append(dict(lower_exclusive=lo,upper_inclusive=hi,n=len(d),dev=d.id.nunique(),delta=change(d),delta_abs_hours=change(d)*len(d)/60))
save('bands',bands)
# Sign flips are a fixed-forecast sensitivity under cluster symmetry, not a randomization test.
flips=[]
for j,k in [(2,0),(2,1),(9,0)]:
 t=(abs(h['M'+str(j)]-h.y)-abs(h['M'+str(k)]-h.y)).groupby(h.id).sum().to_numpy()
 s=2*((np.arange(2**len(t))[:,None]>>np.arange(len(t)))%2)-1
 flips.append(dict(model=j,ref=k,p=np.mean(abs(s@t)>=abs(t.sum())-1e-8)))
save('signflip',flips)
# Training-only comparators using P as the sole input. Unconstrained LAD via linear programming.
from scipy.optimize import linprog
from scipy.stats import skew
def fit(d,p):
    a=arr(d.M0);b=arr(d.y);n=len(a)
    F=[lambda t:t,np.log,np.sqrt];I=[lambda t:t,np.exp,np.square]
    def choose(x):return np.argmin([abs(skew(fun(x))) for fun in F])
    i,j=choose(a),choose(b)
    coef=np.polyfit(F[i](a),F[j](b),1)
    lm=I[j](np.polyval(coef,F[i](p)))
    X=np.column_stack([np.ones(n),a])
    lp=linprog(np.r_[0,0,np.ones(n)],A_ub=np.block([[X,-np.eye(n)],[-X,-np.eye(n)]]),b_ub=np.r_[b,-b],bounds=[(None,None)]*2+[(0,None)]*n,method='highs')
    assert lp.success
    return np.maximum(0,np.column_stack([lm,lp.x[0]+lp.x[1]*p])),b
refs=[]
for label,d in [('Early',h),('New',x)]:
 y=arr(d.y);p=arr(d.M0 if label=='Early' else d.p)
 models={m:arr(d[m]) if label=='Early' else arr(read('transfer').query('not isPanelDeveloper')['Transfer_'+m]) for m in ['M0','M2','M9']}
 alt=np.zeros((len(p),2));random_loss=np.zeros(len(p))
 for dev in (h.id.unique() if label=='Early' else [None]):
    mask=arr(h.id==dev) if dev is not None else np.ones(len(d),bool)
    alt[mask],history=fit(h[h.id!=dev] if dev is not None else h,p[mask])
    random_loss[mask]=abs(y[mask,None]-history).mean(1)
 models.update(ATLM_style=alt[:,0],LAD_LP=alt[:,1])
 for name,q in models.items():
    loss=abs(q-y);delta=loss-abs(p-y)
    refs.append(dict(sample=label,model=name,mae=loss.mean(),random_mae=random_loss.mean(),sa_train=1-loss.mean()/random_loss.mean(),paired_d=delta.mean()/delta.std(ddof=1) if name!='M0' else 0,signed_h=(q-y).sum()/60))
save('baselines',refs)
# Whole-P scenarios only. The optimum is fitted to test outcomes and is diagnostic.
def point(m):
 r=P*m-Y
 return [100*(1/m-1),m,abs(r).mean(),r.sum()/60]
ix=np.argsort(Y/P);opt=(Y/P)[ix][np.searchsorted(P[ix].cumsum(),P.sum()/2)]
anchors={'Early':f[2],'M0':1,'Paradis':.79,'M2':f[0],'Peng':.442,'Cui_stress':1/1.2608,'Task optimum':opt,'Total optimum':Y.sum()/P.sum()}
cols=['gain','multiplier','mae','signed_h']
pd.DataFrame([[name,*point(v)] for name,v in anchors.items()],columns=['label']+cols).to_csv('results/anchors.csv',index=False)
curve=pd.DataFrame([point(1/(1+v/100)) for v in np.arange(-20,130.01,.1)],columns=cols)
save('curve',curve)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'STIXGeneral','font.size':9,'pdf.fonttype':42,'axes.linewidth':.55})
fig,axs=plt.subplots(2,1,figsize=(5.4,3.55),sharex=True)
for ax,var,yl in zip(axs,['mae','signed_h'],['Task MAE (min)','Signed total (h)']):
 ax.plot(curve.gain,curve[var],color='#175477',lw=1.6)
 ax.axhline(point(1)[cols.index(var)],ls=':',lw=.8,color='.45')
 ax.spines[['top','right']].set_visible(False)
 ax.grid(axis='y',alpha=.16);ax.set_ylabel(yl);ax.set_xlim(-22,136)
 if var=='signed_h':ax.axhline(0,color='.45',lw=.6)
 for i,label in enumerate(['Early','M0','Paradis','M2','Peng']):
    xx,_,ma,sh=point(anchors[label]);yy=ma if var=='mae' else sh
    ax.scatter(xx,yy,s=17,c='#a3472e' if i%2==0 else '#174766',zorder=4)
    if var=='mae':
        ax.annotate(label,(xx,yy),xytext=[(4,0),(1,7),(-24,10),(4,6),(-19,4)][i],textcoords='offset points',fontsize=8)
 ax.set_ylim((99,131) if var=='mae' else (-780,290))
axs[1].set_xticks([-20,0,20,40,60,80,100,120])
axs[1].set_xlabel('Equivalent throughput change applied to the full estimate (%)')
fig.subplots_adjust(left=.14,bottom=.15,right=.98,top=.98,hspace=.12)
fig.savefig('results/claims.pdf',metadata={'CreationDate':None});fig.savefig('results/claims.png',dpi=180)
# Matched calendar partitions. Grouping by task creation date, not work dates.
date=pd.to_datetime(read('dates').createdAt.loc[x.index])
assert not date.isna().any()
week=date.dt.to_period('W-SUN')
month=date.dt.to_period('M')
dev=x.id
groups={'Task':x.index,'Developer-week':list(zip(dev,week)),'Developer-month':list(zip(dev,month)),'Developer':dev,'Week':week,'Month':month,'Pool':np.zeros(len(x))}
def matrix(g):
    ix,lv=pd.factorize(pd.Series(g));return np.eye(len(lv))[ix]
D=matrix(dev);n=D.shape[1];assert n==41
cells={}
for label,key in groups.items():
    G=matrix(key)
    if label in ['Week','Month','Pool']:
        cells[label]=(D.T@(G*P[:,None]),D.T@(G*Y[:,None]),None)
    else:cells[label]=(P@G,Y@G,(D.T@G>0).astype(float))
def losses(w,c):
    out=[]
    for key,(p,y,d) in cells.items():
        def score(t):
            if d is None:return abs(t*(w@p)-w@y).sum(1)/60
            return (abs(t*p-y)*(w@d)).sum(1)/60
        a0=score(1);a2=score(c[:,0:1])
        out.append(a2-a0)
    p=w@(D.T@P);y=w@(D.T@Y)
    m9=(c[:,2]*p-y)/60
    return np.column_stack(out+[m9,abs(m9)-abs(p-y)/60])
rng=np.random.default_rng(82145)
reps=[]
for _ in range(200):
    fb=factors(rng.multinomial(K,np.ones(K)/K,size=100))
    w=rng.multinomial(n,np.ones(n)/n,size=100)
    reps.append(losses(w,fb))
bounds=np.quantile(np.vstack(reps),[.025,.975],axis=0).T
rows=[]
for j,(name,grouper) in enumerate(groups.items()):
    G=matrix(grouper);p=P@G;y=Y@G
    r=y/p
    order=r.argsort()
    mid=r[order][np.searchsorted(p[order].cumsum(),p.sum()/2)]
    a0=abs(p-y).sum()/60;a2=abs(p*f[0]-y).sum()/60
    rows.append([name,len(p),a0,a2,a2-a0,*bounds[j],mid])
table=pd.DataFrame(rows,columns='unit groups M0 M2 delta lower upper median'.split())
save('calendar',table);print(table.round(4).to_string(index=False),bounds[-2:])
save('m9_intervals',pd.DataFrame(bounds[-2:],columns=['low','high'],index=['signed','absolute_change']).reset_index())
# Paper-specific estimands and in-sample diagnostic.
def pp():
    x=np.log(arr(e.p));a=arr(e.a)
    t=arr(e.u+e.v.fillna(e.groupby('a').v.transform('mean')))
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
    return 1/(1+ppml(t,np.ones((1,len(t))))[0]/100)
late=1/(1+gain(new,new.y,np.ones((1,len(new))))[0]/100)
# Standardize the two fitted lines at the same pooled log-P mean.
complete=e.dropna(subset=['v'])
t=np.log(complete.p)
means=[]
for arm in (0,1):
    chosen=complete.a.eq(arm)
    slope,intercept=np.polyfit(t[chosen]-t.mean(),(complete.u+complete.v)[chosen],1)
    means.append(intercept)
std=means[1]/means[0]
assert abs(std-1.329893909083122)<1e-10
models={'Base':1,'Early log':f[2],'Early PPML':pp(),'Early standardized':std,'Late fitted':late,'Median':opt,'Mean':Y.sum()/P.sum()}
dt=pd.DataFrame([[name,*point(v)] for name,v in models.items()],columns=['model']+cols)
save('estimands',dt);print(dt)
diff=abs(P*f[2]-Y)-abs(P-Y)
tot=diff@D
loo=(diff.sum()-tot)/(len(x)-D.sum(0))
diag=dict(top3=np.sort(tot)[-3:].sum()/diff.sum(),long=diff[P>240].sum()/diff.sum(),minloo=loo.min(),maxloo=loo.max(),largest=Y.max(),without=np.delete(P-Y,Y.argmax()).sum()/60)
# Restricted wild cluster bootstrap-t for Early coefficient, imputation fixed.
X=np.column_stack([np.ones(len(e)),np.log(e.p),e.a])
y=np.log(arr(e.u+e.v.fillna(e.groupby('a').v.transform('mean'))))
Z=X[:,:2];fitted=Z@np.linalg.lstsq(Z,y,rcond=None)[0];res=y-fitted
A=np.linalg.pinv(X);clusters=matrix(e.id)
def tstat(z):
    b=z@A.T;u=z-b@X.T
    return b[...,2]/np.linalg.norm((u*A[2])@clusters,axis=-1)
t0=tstat(y);count=0
for start in range(0,65536,512):
    signs=2*((np.arange(start,start+512)[:,None]>>np.arange(16))%2)-1
    count+=np.sum(abs(tstat(fitted+res*(signs@clusters.T)))>=abs(t0)-1e-10)
diag['wild_p']=count/65536
print(diag);save('diagnostics',[diag])
# Keep full precision before classifying group signs.
bydate=[]; detail=[]
for field in ('createdAt','lastModified'):
    dates=pd.to_datetime(read('dates')[field].loc[x.index])
    assert dates.notna().all()
    for period,freq in [('Week','W-SUN'),('Month','M')]:
        per=dates.dt.to_period(freq)
        for tag,key in [(period,per),('Developer-'+period.lower(),list(zip(dev,per)))]:
            G=matrix(key);p=P@G;y=Y@G
            a=(p-y)/60;b=(p*f[0]-y)/60
            bydate.append([field,tag,len(p),sum(a<0),sum(b<0),abs(b).sum()-abs(a).sum()])
            if tag==period:
                for t,u,v in zip(pd.unique(per),a,b):detail.append([field,tag,str(t),u,v])
save('periods',pd.DataFrame(detail,columns=['date','unit','period','M0_signed_h','M2_signed_h']))
save('date_sensitivity',pd.DataFrame(bydate,columns=['date','unit','groups','M0_deficits','M2_deficits','delta_h']))
save('bootstrap_center',table[['unit','delta']].assign(bootstrap_median=np.median(np.vstack(reps)[:,:7],axis=0)))
cross=[]
fig,axs=plt.subplots(1,2,figsize=(5.55,2.38),sharey=True)
for ax,(wave,t,u) in zip(axs,[('Early',arr(h.M0),arr(h.y)),('Late',P,Y)]):
    r=u/t;ix=r.argsort()
    mid=r[ix][np.searchsorted(t[ix].cumsum(),t.sum()/2)]
    mean=u.sum()/t.sum()
    cross.append([wave,len(t),mid,mean,(mid*t.sum()-u.sum())/60])
    ax.step(np.r_[0,r[ix],max(3,r.max())],np.r_[0,t[ix].cumsum()/t.sum(),1],where='post',label='Task',color='#175477',lw=1.3)
    if wave=='Late':
        G=matrix(groups['Week']);p=P@G;y=Y@G;r=y/p;ix=r.argsort()
        ax.step(np.r_[0,r[ix],max(3,r.max())],np.r_[0,p[ix].cumsum()/p.sum(),1],where='post',label='Week',color='#b65524',lw=1.2)
        ax.axvline(f[0],ls='-.',color='#37745a',lw=1,label='M2 (0.7516)')
    ax.axhline(.5,ls=':',lw=.8,color='.3')
    ax.axvline(mean,ls='--',color='.2',lw=.9,label='Weighted mean')
    ax.set(xlim=(0,3),ylim=(0,1.02),title=wave)
    ax.legend(frameon=False,fontsize=7.6,loc='lower right')
    ax.spines[['top','right']].set_visible(False)
axs[0].set_ylabel('Share of estimated hours')
fig.supxlabel('Recorded / estimated hours',fontsize=9,y=.02)
fig.subplots_adjust(left=.1,bottom=.22,right=.98,top=.87,wspace=.13)
fig.savefig('results/ratios.pdf',metadata={'CreationDate':None})
save('cross_wave',pd.DataFrame(cross,columns=['wave','tasks','task_factor','total_factor','task_factor_signed_h']))
np.testing.assert_allclose(table.iloc[-1,4:7].astype(float),[285.94,90.56,445.98],atol=.005)
np.testing.assert_allclose(dt.iloc[1].mae-dt.iloc[0].mae,13.49,atol=.005)
late_ci=[]
for name,d in [('all',full),('returning',full[full.isPanelDeveloper]),('new',new)]:
    if name=='returning':
        late_ci.append([name,*np.quantile(-db[:,1],[.025,.975])]);continue
    rng=np.random.default_rng(42)
    draws=[]
    for i in range(200):
        w=weights(rng,d)
        draws.extend(gain(d,d.y,w)-gain(d,d.u,w))
    late_ci.append([name,*np.quantile(draws,[.025,.975])])
print(late_ci);save('late_boundary',pd.DataFrame(late_ci,columns=['sample','low','high']))
def fmt(q):return ('%.2f'%q).replace('-','$-$')
with open('results/calendar.tex','w') as stream:
    for label,k,a,b,d,lo,hi,med in rows:
        print(f'{label} & {k} & {a:.2f} & {b:.2f} & ${d:+.2f}$ & $[{lo:.2f},{hi:.2f}]$ & {med:.3f} '+r'\\',file=stream)
with open('results/estimands.tex','w') as stream:
    for name,g,m,mae,sh in dt.values:
        name={'Base':'Unadjusted (M0)','Median':'Late weighted median (oracle)','Mean':'Late weighted mean (oracle)','Late fitted':'Late log (in sample)'}.get(name,name)
        print(f'{name} & {m:.4f} & {mae:.2f} & ${mae-dt.mae[0]:+.2f}$ & ${0 if abs(sh)<1e-6 else sh:+.2f}$ '+r'\\',file=stream)
