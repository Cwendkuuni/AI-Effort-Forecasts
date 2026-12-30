"""Numerical snapshot checks. Each ID identifies a numerical test."""
import pandas as pd
from pathlib import Path
if not __debug__:raise RuntimeError('Assertions required')
rows=[]
def check(key,source,metric,value,target):
    actual=round(float(value),2)
    if actual!=target:raise ValueError((key,metric,actual,target))
    rows.append([key,source,metric,actual,target,'PASS'])
src='rq1/results/decomposition.csv'
p=pd.read_csv(src).set_index('cohort').loc['Panel']
check(3,src,'Sample restriction (pp)',-p.restriction,10.87)
check(3,src,'Revisions (pp)',-p.shift_pp,3.28)
src='rq1/results/echo.csv'
e=pd.read_csv(src).set_index('metric')
check(4,src,'Added mean advantage (min)',e.estimate.initial_diff-e.estimate.total_diff,35.30)
check(4,src,'Shift (pp)',e.estimate.shift_pp,-5.91)
assert e.lo.shift_pp<0<e.hi.shift_pp
src='rq1/results/budgets.csv'
b=pd.read_csv(src).query('gain==30').set_index('growth')
for g,v in [(0,2.81),(30,0.21)]:check(5,src,f'Saving at {g}% review growth (%)',b.loc[g,'percent_saved'],v)
src='rq2/analysis/changes.csv'
c=pd.read_csv(src).set_index(['wave','model','reference'])
check(6,src,'Closer than M1',c.loc[('Early',2,1),'closer'],88)
check(7,src,'Farther than M0',c.loc[('Late (new)',2,0),'farther'],214)
src='rq2/analysis/transfers.csv'
m=pd.read_csv(src).query("cohort=='New_refit' and model=='M2' and comparator=='M0'").iloc[0]
for k,v in [('delta_MAE',-5.83),('low',-14.03),('high',3.18)]:check(7,src,k+' (min)',m[k],v)
src='rq3/results/levels.csv'
d=pd.read_csv(src)
early=d.query("wave=='Early'").set_index('model')
late=d.query("wave=='LateNew'").set_index('model')
for name,v in [('M0',64.64),('M1',72.35),('M2',68.99)]:check(6,src,name+' early MAE (min)',early.loc[name,'mae_min'],v)
assert early.mae_min.iloc[:11].idxmin()=='M0' and late.mae_min.iloc[:11].idxmin()=='M3'
for name,v in [('M0',62.88),('M2',348.82),('M3',454.80),('Total_Q',35.03),('L1_Q',157.99)]:
    check(8 if name.startswith('M') else 9,src,name+' shortfall (h)',-late.loc[name,'signed_h'],v)
check(9,src,'Developer absolute error (h)',late.loc['Total_Q','dev_abs_h'],375.07)
src='rq3/results/rankings.csv'
r=pd.read_csv(src,index_col=0)
check(10,src,'Overlapping splits',r.to_numpy().sum(),10000)
check(10,src,'Plan wins locally, rate wins total',r.loc[True,'False'],4510)
def values(name):return pd.read_csv('planning/results/'+name+'.csv')
r=values('intervals').set_index('contrast')
for key,expected in {'M2_M0_mae':[-5.83,-14.03,3.18],'M9_M0_mae':[13.49,1.02,35.71],
                     'delta_abs_h':[285.94,90.56,445.98],'delta_dev_abs_h':[68.60,-41.82,189.22],
                     'M0_signed_h':[-62.88,-233.45,113.60]}.items():
    assert r.loc[key,'valid']==20000
    for field,v in zip(['point','low','high'],expected):
        check('interval','planning/results/intervals.csv',key+' '+field,r.loc[key,field],v)
d=values('diagnostics').iloc[0]
for k,y in [('top3',52.71),('long',87.84),('wild_p',5.20)]:
    check('sensitivity','planning/results/diagnostics.csv',k+' (%)',d[k]*100,y)
for row,expected in zip(values('cross_wave').itertuples(),[-32.01,-305.54],strict=True):
    assert row.task_factor<row.total_factor
    check('calibration','planning/results/cross_wave.csv',row.wave+' task-optimal balance',row.task_factor_signed_h,expected)
for row,expected in zip(values('date_sensitivity').itertuples(),[154.34,-10.94,198.30,11.11,162.84,-1.71,178.64,8.66],strict=True):
    check('calendar','planning/results/date_sensitivity.csv',row.date+' '+row.unit,row.delta_h,expected)
for (date,unit),pair in {('createdAt','Week'):(13,22),('createdAt','Month'):(3,6),('lastModified','Week'):(12,20),('lastModified','Month'):(3,6)}.items():
    sample=values('periods').query('date==@date and unit==@unit')
    for model,target in zip(['M0','M2'],pair):
        check('deficits','planning/results/periods.csv',date+' '+unit+' '+model,(sample[model+'_signed_h']<0).sum(),target)
for unit,target in [('Week',102.14),('Month',167.56)]:
    check('bootstrap','planning/results/bootstrap_center.csv',unit,values('bootstrap_center').set_index('unit').loc[unit,'bootstrap_median'],target)
gaps=values('gaps')
for row,expected in zip(gaps.itertuples(),[(.13,.03,.30),(.14,.03,.20),(.27,.16,.43),(.08,.02,.23),(.15,.03,.42),(.39,.22,.80)],strict=True):
    assert row.loo_min>0
    for field,v in zip(['gap','gap_lo','gap_hi'],expected):
        check('gap','planning/results/gaps.csv',row.cohort+' '+row.assignment+' '+field,getattr(row,field),v)
pd.DataFrame(rows,columns=['check_id','source','metric','observed','expected','status']).to_csv('findings.csv',index=False)
print(len(rows),'checks including paired intervals passed')
