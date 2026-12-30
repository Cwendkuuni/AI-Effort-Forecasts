"""Use equal monthly weights for both squared losses."""
from pathlib import Path
import pandas as pd
p=Path(__file__).resolve().parent/'results'
m=pd.read_csv(p/'monthly.csv')
out=[]
for k in ['0','1']:
    b=m['b'+k]
    a=m['abs'+k]/m.n
    out.append(dict(rule='history' if k=='0' else 'reviews',mean_brier=b.mean(),mean_squared_rate_error=(a**2).mean(),mae_per_100=100*a.mean(),mean_squared_count_error=(m['abs'+k]**2).mean()))
z=pd.DataFrame(out)
print(z.to_string(index=False))
z.to_csv(p/'scales.csv',index=False)
