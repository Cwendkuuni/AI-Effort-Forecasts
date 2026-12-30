"""Frozen temporal pilot. No tokens required. See README for the estimand."""
from pathlib import Path
import numpy as np,pandas as pd,os,json,hashlib,urllib.request,shutil
os.chdir(Path(__file__).resolve().parent)
if not __debug__: raise RuntimeError('Assertions required')
root=Path(os.environ.get('AIDEV_DIR','data'));root.mkdir(exist_ok=True)
out=Path('results');out.mkdir(exist_ok=True)
def save(x,n):
    x=pd.DataFrame(x);x.to_csv(out/(n+'.csv'),index=False,float_format='%.9f')
    return x
for line in Path('inputs.sha256').read_text().splitlines():
    sha,name=line.split();f=root/name
    if not f.exists():
        tmp=f.with_suffix('.partial')
        for rev in ['bca8e3b64560e12556e53cf36fef6e1c24303797','v5','main']:
            try:
                print('Downloading',name,rev,flush=True)
                with urllib.request.urlopen('https://huggingface.co/datasets/hao-li/AIDev/resolve/'+rev+'/'+name,timeout=180) as src,tmp.open('wb') as dst:shutil.copyfileobj(src,dst)
                with tmp.open('rb') as src:assert hashlib.file_digest(src,'sha256').hexdigest()==sha
                tmp.replace(f);break
            except Exception as e:print(type(e).__name__)
    with f.open('rb') as src:assert hashlib.file_digest(src,'sha256').hexdigest()==sha,name
def read(n,cols):return pd.read_parquet(root/(n+'.parquet'),columns=cols.split())
p=read('pull_request','id repo_id number user agent created_at closed_at merged_at html_url').set_index('id')
assert len(p)==361296 and p.index.is_unique
repos=read('repository','id full_name')
assert repos.id.is_unique
for k in ['created_at','closed_at','merged_at']:p[k]=pd.to_datetime(p[k],utc=True)
D=pd.Timedelta(days=1)
allmonths=p.created_at.dt.strftime("%Y-%m")
save(pd.DataFrame({"month":allmonths,"full30":p.created_at+30*D<pd.Timestamp("2026-04-01",tz="UTC")}).groupby("month").agg(total=("full30","size"),eligible=("full30","sum")).reset_index(),"inventory")
p=p.loc[p.created_at<"2026-03-01"].copy()
p['month']=p.created_at.dt.strftime('%Y-%m')
p['end']=p.created_at+30*D
assert p.end.max()<pd.Timestamp('2026-04-01',tz='UTC')
p['merged']=p.merged_at.le(p.end)&p.merged_at.ge(p.created_at)
p['stop']=p[['end','closed_at','merged_at']].min(axis=1)
r=read('pr_reviews','pr_id user user_type submitted_at pull_request_review_id')
r['ts']=pd.to_datetime(r.submitted_at,utc=True)
r=r.join(p[['user','created_at','stop']],on='pr_id',rsuffix='_author',how='inner')
r=r[(r.ts>=r.created_at)&(r.ts<=r.stop)&r.user.notna()&(r.user.str.lower()!=r.user_author.str.lower())]
r=r.drop_duplicates(['pr_id','pull_request_review_id'])
for name,typ in [('user_review','User'),('bot_review','Bot')]:
    p[name]=r[r.user_type==typ].groupby('pr_id').ts.min()
p['reviewed']=p.user_review.notna()
p['both']=p.reviewed&p.merged
assert len(p)==262166
months=pd.period_range('2025-04','2026-02',freq='M')
summary=[];pool=[];sensitivity=[]
for h in (48,24,72):
    lm=p.created_at+pd.Timedelta(hours=h)
    d=p[p.stop>lm].copy()
    d['dual']=np.where(d.user_review.le(lm.loc[d.index]),'user','none')
    d['dual']+=np.where(d.bot_review.le(lm.loc[d.index]),'+bot','')
    for month in months:
        key=str(month)
        train=d[(d.month>=str(month-3))&(d.month<str(month-1))]
        test=d[d.month==key].copy()
        assert len(train) and len(test) and train.end.max()<test.created_at.min()
        test['global']=train.merged.mean()
        def rate(keys,parent):
            z=test[keys].join(train.groupby(keys).merged.agg(['sum','size']),on=keys)
            return (z['sum'].fillna(0)+k*test[parent])/(z['size'].fillna(0)+k)
        for k in (20,5,100):
            test['history']=rate(['repo_id'],'global')
            test['sig']=rate(['dual'],'global')
            test['reviews']=rate(['repo_id','dual'],'sig')
            y=test.merged.astype(int)
            pred=test[['history','reviews']]
            err=pred.sub(y,axis=0)
            b=(err**2).mean()
            repo=err.groupby(test.repo_id).sum().abs().sum()*100/len(y)
            totals=err.sum()
            row=dict(month=key,h=h,k=k,n=len(test),train=len(train),repos=test.repo_id.nunique(),actual=y.sum(),
                history=pred.history.sum(),reviews=pred.reviews.sum(),b0=b.history,b1=b.reviews,
                repo0=repo.history,repo1=repo.reviews,abs0=abs(totals.history),abs1=abs(totals.reviews))
            summary.append(row)
            if h==48 and k==20:
                pool.append(test[['month','repo_id','dual','merged','history','reviews']].reset_index())
raw=save(summary,'monthly')
for (h,k),m in raw.groupby(['h','k']):
    sensitivity.append(dict(hours=h,weight=k,months=len(m),n=m.n.sum(),merges=m.actual.sum(),
        better_brier=(m.b1<m.b0).sum(),better_repo=(m.repo1<m.repo0).sum(),better_total=(m.abs1<m.abs0).sum(),
        opposite=((m.b1<m.b0)&(m.abs1>m.abs0)).sum(),
        brier0=np.average(m.b0,weights=m.n),brier1=np.average(m.b1,weights=m.n),
        monthly_mae0=m.abs0.mean(),monthly_mae1=m.abs1.mean(),
        wape0=100*m.abs0.sum()/m.actual.sum(),wape1=100*m.abs1.sum()/m.actual.sum()))
print(save(sensitivity,'sensitivity').round(5).to_string(index=False))
z=pd.concat(pool,ignore_index=True)
assert z.id.is_unique
save(z,'predictions')
m=raw[(raw.h==48)&(raw.k==20)]
assert np.allclose(m.b1.tail(2),[.204156663,.207750446])
print(m.round(4).to_string(index=False))
print('test',z.repo_id.nunique(),len(p[p.month>='2025-04']),p[p.month>='2025-04'].repo_id.nunique())
# Predictive unit is a PR. Resample all test months of a repository jointly.
loss=(z.reviews-z.merged.astype(int))**2-(z.history-z.merged.astype(int))**2
g=loss.groupby(z.repo_id).agg(['sum','size']).to_numpy()
rng=np.random.default_rng(20261228);bs=[]
for i in range(100):
    a=g[rng.integers(len(g),size=(100,len(g)))].sum(axis=1)
    bs.extend(a[:,0]/a[:,1])
lo,hi=np.percentile(bs,[2.5,97.5])
print(save([dict(n=len(z),repos=z.repo_id.nunique(),delta=loss.mean(),lower=lo,upper=hi)],'paired'))
# Independent feasibility frame selected only from the development period
dev=p[(p.month>='2025-07')&(p.month<'2025-12')]
frame=dev.groupby('repo_id').agg(n=('agent','size'),agents=('agent','nunique'),months=('month','nunique'))
frame=frame[(frame.n>=20)&(frame.months>=3)].join(repos.set_index('id'))
frame=frame[frame.full_name.notna()].sort_index()
frame=frame.sample(frac=1,random_state=20261228).reset_index()
frame['rank']=np.arange(1,len(frame)+1)
print(len(frame),'candidates')
save(frame.head(150),'release_screen')
