"""Recompute RQ1 from the supplied observations, then check archived estimates."""
import os,subprocess,sys
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
import pandas as pd,numpy as np
for file in ('early','late','linked','budget'):
    subprocess.run([sys.executable,file+'.py'],check=True)
def load(k):return pd.read_csv('results/'+k+'.csv')
b=load('boundary')
b['restriction']=b.initial_matched-b.initial_clean
b['additional_total_tasks']=b.total_eligible-b.total_matched
np.testing.assert_allclose(b.restriction+b.shift_pp+b.additional_total_tasks,b.shift_clean_pp)
b.to_csv('results/decomposition.csv',index=False)
s=pd.read_csv('inputs/echo_sensitivity.csv').set_index('method')
np.testing.assert_allclose(s.loc[['clock_only','reported_only'],'shift_pp'],[-21.313799548,9.485351305])
np.testing.assert_allclose(load('alternatives').shift_pp,s.loc[['equal_link','drop_collision'],'shift_pp'])
for name in ['early','boundary','selection','echo','budgets','asymmetric_zeros','effects']:
    out=load(name)
    ref=pd.read_csv('checks/'+name+'.csv')
    for col in ref:
        if pd.api.types.is_numeric_dtype(ref[col]):
            np.testing.assert_allclose(out[col],ref[col],rtol=0,atol=1e-7)
        else:
            assert list(out[col])==list(ref[col])
print('All checks passed')
