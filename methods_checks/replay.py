"""Recompute the 11 point forecasts with the original released project rules.py. No bootstrap."""
import sys,csv,importlib.util
from pathlib import Path
import numpy as np
root=Path(sys.argv[1]);late=root/'METR_Late_Replication'
spec=importlib.util.spec_from_file_location('forecast_rules',late/'rules.py')
rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)
def read(p):
 with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
e=read(late/'early.csv')
q=read(late/'results/predictions.csv')
ids,ix=np.unique([r['dev_id'] for r in e],return_inverse=True)
a,p,s,u,v=np.array([[float(r[k] or 'nan') for k in ('ai_treatment','predicted_time_no_ai','predicted_time_ai_allowed','initial_implementation_time','post_review_implementation_time')] for r in e]).T
a=a==1
def replay(label,train,target,features,expected):
 a,p,s,u,v,ix=features
 def fit(u,v):
  return rules.predict(np.ones((1,len(ids)),int),train,target,(a,p,s,u,v,np.isfinite(v),ix))[0]
 z=fit(u,v)
 np.testing.assert_allclose(z,expected,rtol=1e-11,atol=1e-8)
 np.testing.assert_array_equal(z,fit(np.where(train,u,999999.),np.where(train,v,999999.)))
 return len(z),np.max(abs(z-expected))
held={r['issue_id']:r for r in read(root/'METR_Early_E1_E8/analysis/predictions.csv')}
n=0;worst=0
for j in range(len(ids)):
 train=ix!=j;test=~train&a&np.isfinite(v)
 expected=np.array([[float(held[e[i]['issue_id']][k]) for k in rules.names] for i in np.flatnonzero(test)])
 count,err=replay('Early',train,test,(a,p,s,u,v,ix),expected)
 n+=count;worst=max(err,worst)
print('Early held developers:',len(ids),'scored tasks:',n,'maximum deviation (min):',worst)
raw={r['id']:r for r in read(late/'data.csv')}
more=np.array([[float(raw[r['id']][k]) for k in ('estimatedTimeWithoutAI','estimatedTimeWithAI','initialImplementationTime','postReviewImplementationTime')] for r in q]).T
tr=np.arange(len(e)+len(q))<len(e)
allx=(np.r_[a,np.ones(len(q),bool)],*[np.r_[x,y] for x,y in zip((p,s,u,v),more)],np.r_[ix,np.zeros(len(q),int)])
count,err=replay('Late',tr,~tr,allx,np.array([[float(r['Transfer_'+k]) for k in rules.names] for r in q]))
print('Late AI-allowed:',count,'including new cohort:',sum(r['isPanelDeveloper']=='False' for r in q),'maximum deviation (min):',err)
print('All 11 point rules unchanged after replacing held-out durations. Evaluation membership held fixed.')
