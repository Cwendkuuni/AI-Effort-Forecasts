"""Recompute rates from the 29 training projects directly, with no subtraction."""
import numpy as np,pandas as pd
from pathlib import Path
p=Path(__file__).resolve().parent
x=pd.read_csv(p/'inputs/review.csv')
r=np.random.default_rng(20261228)
idx=r.random((10000,len(x))).argsort(axis=1)
train=idx[:,10:];test=idx[:,:10]
a,n,b=[x[col].to_numpy() for col in ['actual','rows','plan']]
rate=a[train].sum(1)/n[train].sum(1)
u=rate[:,None]*n[test]-a[test]
v=b[test]-a[test]
first=np.abs(v).sum(1)<np.abs(u).sum(1)
second=np.abs(v.sum(1))<np.abs(u.sum(1))
assert first.sum()==9996 and second.sum()==5487 and (first&~second).sum()==4510
np.testing.assert_array_equal(pd.crosstab(first,second).values,pd.read_csv(p/'results/rankings.csv').values[:,1:])
print('Direct training sums agree:',first.sum(),second.sum(),(first&~second).sum())
