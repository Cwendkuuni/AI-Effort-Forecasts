"""Transfer from the Early sample and a separate Late leave-developer-out benchmark."""
import numpy as np,pandas as pd
from pathlib import Path
from rules import names,predict
O=Path('results')
early=pd.read_csv('inputs/early.csv').rename(columns=dict(dev_id='developerId',ai_treatment='a',predicted_time_no_ai='p',predicted_time_ai_allowed='q',initial_implementation_time='u',post_review_implementation_time='v'))
late=pd.read_csv('inputs/late.csv').rename(columns=dict(estimatedTimeWithoutAI='p',estimatedTimeWithAI='q',initialImplementationTime='u',postReviewImplementationTime='v'))
late['a']=late.treatmentAssignment.eq('AI-allowed').astype(int)
late=late.query("status=='complete' and u>0 and p>0 and q>0").copy()
assert len(late)==824
def context(t):
    return (t.a.to_numpy()==1,t.p.to_numpy(),t.q.to_numpy(),t.u.to_numpy(),t.v.to_numpy(),t.v.notna().to_numpy(),pd.factorize(t.developerId)[0])
test=late.a.eq(1).to_numpy()
targets=late[test].copy().reset_index(drop=True)
targets['total']=targets.u+targets.v
Y=targets.total.to_numpy()
assert len(Y)==459 and targets.isPanelDeveloper.sum()==71
combined=pd.concat([early,targets],ignore_index=True)
train=np.arange(len(combined))<len(early)
C=context(combined);K=early.developerId.nunique()
def transfer(w):
    return predict(w,train,~train,C)
pred=transfer(np.ones((1,K),int))[0]
# Hard check that held labels, even if changed arbitrarily, cannot affect transfer.
perturbed=combined.copy();perturbed.loc[~train,['u','v']]=999999
np.testing.assert_array_equal(pred,predict(np.ones((1,K),int),train,~train,context(perturbed))[0])
# Joint training and test bootstrap only for new developers. Preserve all copies of each developer.
contr=[];m=~targets.isPanelDeveloper.to_numpy();ix,ids=pd.factorize(targets.developerId[m]);k=len(ids)
rng=np.random.default_rng(82145);scores=[];portfolio=[];bias=[];mapping=np.eye(k)[ix]
for b in range(200):
    w=rng.multinomial(K,np.ones(K)/K,size=100)
    z=transfer(w)[:,m,:]
    wd=rng.multinomial(k,np.ones(k)/k,size=100);testwt=wd[:,ix]
    err=z-Y[m,None]
    portfolio.append((abs(mapping.T@err)*wd[:,:,None]).sum(1)/testwt.sum(1)[:,None])
    bias.append((err*testwt[:,:,None]).sum(1)/testwt.sum(1)[:,None])
    scores.append((abs(err)*testwt[:,:,None]).sum(1)/testwt.sum(1)[:,None])
boot=np.vstack(scores);assert np.isfinite(boot).all()
for k,h in [(2,1),(2,0),(3,0),(4,0),(5,0),(5,3),(5,6),(6,0),(9,8),(9,0),(10,0),(5,10)]:
    loss=abs(pred[m]-Y[m,None])
    contr.append(['New_refit',names[k],names[h],(loss[:,k]-loss[:,h]).mean(),*np.quantile(boot[:,k]-boot[:,h],[.025,.975]),None,len(ids)])
pd.DataFrame(contr,columns='cohort model comparator delta_MAE low high developer_wins developers'.split()).to_csv('analysis/transfers.csv',index=False)
for j,name in enumerate(names):targets['Transfer_'+name]=pred[:,j]
targets.to_csv('inputs/transfer.csv',index=False)
