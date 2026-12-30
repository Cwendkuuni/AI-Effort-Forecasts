"""Recompute paired workload errors using the saved task and PR forecasts."""
from pathlib import Path
import os
import numpy as np
import pandas as pd
import census
os.chdir(Path(__file__).resolve().parent)
Path('results').mkdir(exist_ok=True)
def read(n):return pd.read_csv('inputs/'+n+'.csv')
def save(rows,n):
    frame=pd.DataFrame(rows)
    frame.to_csv('results/'+n+'.csv',index=False)
    return frame
def check(n,x,eps=1e-7):
    ref=pd.read_csv('checks/'+n+'.csv')
    np.testing.assert_allclose(x[ref.select_dtypes('number').columns],ref.select_dtypes('number'),atol=eps,rtol=0)
    for k in ref.select_dtypes(exclude='number'):assert list(ref[k])==list(x[k])
levels=[];omit=[];f=read('factors').set_index('fold')
for wave,source,dev,prefix in [('Early','held','dev_id',''),('LateNew','transfer','developerId','Transfer_')]:
    x=read(source).dropna(subset=['total'])
    if prefix:x=x[~x.isPanelDeveloper]
    assert (len(x),x[dev].nunique())==((388,41) if prefix else (127,16))
    models={'M'+str(i):x[prefix+'M'+str(i)] for i in range(11)}
    folds=pd.Series('all_early',index=x.index) if prefix else x[dev].astype(str)
    for key in ['Total_P','Total_Q','L1_P','L1_Q']:
        models[key]=models['M3' if key.endswith('Q') else 'M0']*folds.map(f[key])
    err=pd.DataFrame(models).sub(x.total,axis=0)/60
    assert err.notna().all().all()
    grouped=err.groupby(x[dev]).sum()
    for model in err:
        a=err[model].abs().sum();d=grouped[model].abs().sum();s=err[model].sum()
        assert a+1e-8>=d and d+1e-8>=abs(s)
        levels.append(dict(wave=wave,model=model,n=len(x),developers=len(grouped),actual_h=x.total.sum()/60,mae_min=60*a/len(x),task_abs_h=a,dev_abs_h=d,net_abs_h=abs(s),signed_h=s,within_offset_h=a-d,between_offset_h=d-abs(s)))
    for ident in grouped.index:
        e=err[x[dev]!=ident]
        for c,r in [('M2','M0'),('M3','M0'),('M2','M1'),('Total_Q','M3'),('Total_Q','M0')]:
            omit.append(dict(wave=wave,held=ident,rule=c,ref=r,delta_mae=60*(e[c].abs()-e[r].abs()).mean(),delta_net=abs(e[c].sum())-abs(e[r].sum())))
v=save(levels,'levels');check('levels',v[v.model.str.startswith('M')])
for _,r in pd.read_csv('checks/calibration.csv').query("rule in ['Total_P','Total_Q','L1_P','L1_Q']").iterrows():
    w=v[(v.wave==r['sample'])&(v.model==r.rule)].iloc[0]
    np.testing.assert_allclose([w.mae_min,w.signed_h,w.dev_abs_h],[r.mae_min,r.signed_h,r.abs_dev_h],atol=1e-7)
o=save(omit,'developers')
print(v.query("wave=='LateNew' and model in ['M0','M2','M3','Total_Q','L1_Q']").round(3).to_string(index=False))
print(o[o.wave=='LateNew'].groupby(['rule','ref']).agg(closer=('delta_net',lambda s:(s<0).sum()),better=('delta_mae',lambda s:(s<0).sum())))
x=read('review')
assert x.rows.sum()==8530 and len(x)==39
rng=np.random.default_rng(20261228)
Y=x.actual.to_numpy()/60
N=x.rows.to_numpy()
P=x.plan.to_numpy()/60
idx=np.argsort(rng.random((10000,len(x))),axis=1)[:,:10]
A=Y[idx];B=N[idx];C=P[idx]
rr=(Y.sum()-A.sum(1))/(N.sum()-B.sum(1))
rep=[]
for rule,forecast in [('count',rr[:,None]*B),('plan',C)]:
    residual=forecast-A
    for metric,arr in [('mae_h',abs(residual).mean(1)),('abs_total_h',abs(residual.sum(1))),
                  ('wape_pct',100*abs(residual).sum(1)/A.sum(1)),('abs_net_pct',100*abs(residual.sum(1))/A.sum(1))]:
        l,med,h=np.quantile(arr,[.1,.5,.9])
        rep.append(dict(rule=rule,metric=metric,p10=l,median=med,p90=h))
check('repeated_holdout',save(rep,'repeated_holdout'))
rate=rr[:,None]*B-A;plan=C-A
pa=abs(plan).mean(1)<abs(rate).mean(1)
pt=abs(plan.sum(1))<abs(rate.sum(1))
assert (abs(plan.sum(1))!=abs(rate.sum(1))).all() and (abs(plan).mean(1)!=abs(rate).mean(1)).all()
print(save(pd.crosstab(pa,pt).reset_index(),'rankings'))
print('plan wins',pa.sum(),pt.sum())
inventory=read('inventory')
assert inventory.total.sum()==361296 and inventory[inventory.month.between('2025-04','2026-02')].total.sum()==260200
z=read('predictions')
assert z.id.is_unique and len(z)==63547 and z.repo_id.nunique()==12001
raw=read('monthly')
main=raw.query('h==48 and k==20').copy()
monthly=[]
for month,b in z.groupby('month'):
    err=b[['history','reviews']].sub(b.merged.astype(int),axis=0)
    row=dict(month=month,n=len(b),merges=b.merged.sum())
    for i,k in enumerate(err):
        row['b'+str(i)]=(err[k]**2).mean()
        row['abs'+str(i)]=abs(err[k].sum())
        row['repo'+str(i)]=err[k].groupby(b.repo_id).sum().abs().sum()*100/len(b)
    monthly.append(row)
m=save(monthly,'monthly')
for k in ['b0','b1','abs0','abs1','repo0','repo1']:
    np.testing.assert_allclose(m[k],main[k],rtol=0,atol=1e-5)
    print(k,m[k].mean(),np.average(m[k],weights=m.n))
print('per 100',100*(m.abs0/m.n).mean(),100*(m.abs1/m.n).mean())
diff=m.abs1-m.abs0
save(dict(omitted=m.month,delta=(diff.sum()-diff)/(len(diff)-1)),'months_removed')
print(diff.round(2).tolist(),diff.iloc[:-1].mean())
sensitivity=[]
for (h,k),m in raw.groupby(['h','k']):
    sensitivity.append(dict(hours=h,weight=k,months=len(m),n=m.n.sum(),merges=m.actual.sum(),
        better_brier=(m.b1<m.b0).sum(),better_repo=(m.repo1<m.repo0).sum(),better_total=(m.abs1<m.abs0).sum(),
        opposite=((m.b1<m.b0)&(m.abs1>m.abs0)).sum(),
        brier0=np.average(m.b0,weights=m.n),brier1=np.average(m.b1,weights=m.n),
        monthly_mae0=m.abs0.mean(),monthly_mae1=m.abs1.mean(),
        wape0=100*m.abs0.sum()/m.actual.sum(),wape1=100*m.abs1.sum()/m.actual.sum()))
loss=(z.reviews-z.merged.astype(int))**2-(z.history-z.merged.astype(int))**2
g=loss.groupby(z.repo_id).agg(['sum','size']).to_numpy()
rng=np.random.default_rng(20261228);bs=[]
for i in range(100):
    a=g[rng.integers(len(g),size=(100,len(g)))].sum(axis=1)
    bs.extend(a[:,0]/a[:,1])
lo,hi=np.percentile(bs,[2.5,97.5])
check('paired',save([dict(n=len(z),repos=z.repo_id.nunique(),delta=loss.mean(),lower=lo,upper=hi)],'paired'))
check('sensitivity',save(sensitivity,'sensitivity'))
census.main()
check('portfolios',pd.read_csv('results/portfolios.csv'))
import splits, plots, tables, scales
print('All checks passed')
