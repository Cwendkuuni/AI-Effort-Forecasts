from pathlib import Path
import pandas as pd
from decimal import Decimal, ROUND_HALF_UP
def val(v):
    return str(Decimal(str(round(v,9))).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))
p=Path(__file__).resolve().parent/'results'
v=pd.read_csv(p/'levels.csv')
with open(p/'workloads.tex','w') as f:
    for s,w in [('Early','Early'),('Late','LateNew')]:
        if s=='Late':print(r'\midrule',file=f)
        for r in v.query("wave==@w and model in ['M0','M1','M2','M3','L1_Q','Total_Q']").itertuples():
            rule={'Total_Q':r'$c_{\mathrm{total}}Q$','L1_Q':r'$c_{\mathrm{task}}Q$'}.get(r.model,r.model)
            print(' & '.join([s,rule]+['$'+val(x)+'$' for x in [r.mae_min,r.task_abs_h,r.dev_abs_h,r.signed_h]])+r' \\',file=f)
