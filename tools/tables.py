"""Rebuild numerical rows and compare with frozen manuscript values."""
from pathlib import Path
import numpy as np
import pandas as pd
import csv,shutil,json,re,sys

def read(f):return pd.read_csv(f)
def matrix(k,rows):
    data[k]=rows
def build():
    ae=read('rq1/results/early.csv').set_index('metric')
    e=read('rq1/inputs/early.csv')
    l=read('rq1/inputs/late.csv')
    l=l[~l.status.isin(['cheating','corrupted'])]
    c=l[l.status.eq('complete')]
    t=c[(c.estimatedTimeWithoutAI>0)&(c.estimatedTimeWithAI>0)&(c.initialImplementationTime+c.postReviewImplementationTime>0)]
    m=t[t.initialImplementationTime>0]
    def counts(d):
        a=int(d.ai_treatment.sum() if 'ai_treatment' in d else d.treatmentAssignment.eq('AI-allowed').sum())
        return [len(d),len(d)-a,a]
    saved=20-20/1.30
    matrix(3,[[h,100*d if d is not None else None,f,100-saved+h*(d or 0)+f] for h,d,f in [(0,None,0),(10,.2,0),(10,.2,3),(10,saved/10,0),(80,saved/80,0)]])
    matrix(4,[counts(d) for d in [e,e.dropna(subset=['post_review_implementation_time']),l,c,t,m,m[~m.isPanelDeveloper]]])
    b=read('rq1/results/boundary.csv').set_index('cohort')
    ci=read('planning/results/late_boundary.csv').set_index('sample')
    matrix(6,[[len(e),ae.loc['initial','estimate'],ae.loc['primary','estimate'],*ae.loc['shift_pp',['estimate','lo','hi']]]]+[
        [*b.loc[i,['n_matched','initial_matched','total_matched','shift_pp']],*ci.loc[j]] for i,j in [('All','all'),('Panel','returning'),('New','new')]])
    sol=read('rq1/results/solutions.csv')
    sol['total']=sol.initial+sol.evolution
    means=sol.groupby('ai').mean()
    contrasts=read('rq1/results/echo.csv').set_index('metric')
    matrix(7,[[means.loc[True,k],means.loc[False,k],*contrasts.loc[k+'_reduction_pct']] for k in ['initial','evolution','total']])
    h=read('rq2/analysis/paired.csv').set_index(['model','reference'])
    z=read('rq2/analysis/transfers.csv').query("cohort=='New_refit'").set_index(['model','comparator'])
    matrix(8,[[*h.loc[p,['MAE_delta','lower','upper']],*z.loc[p,['delta_MAE','low','high']]] for p in [('M2','M1'),('M2','M0'),('M3','M0'),('M9','M0'),('M9','M8')]])
    matrix(13,[[len(e) if k!='complete' else e.post_review_implementation_time.count(),*ae.loc[k,['estimate','lo','hi']]] for k in ['primary','zero','pooled','median','complete']])
    q=read('rq3/results/rankings.csv').set_index('row_0').reindex(index=[True,False],columns=['True','False']).values
    q=np.vstack((q,q.sum(0)))
    matrix(16,np.c_[q,q.sum(1)].tolist())
    matrix(17,[[v.task_mean,v.developer_mean,*([v.lower,v.upper] if v.sample=='Early' else [])] for v in read('validity_checks/forecast_checks.csv').itertuples()])
    w=read('threshold/rerun/scores.csv').set_index(['group','rule'])
    matrix(18,[[*w.loc[(k,'M0'),['n','above240','dev_above240']],*[w.loc[(k,j),'MAE'] for j in ('M0','M2','Selective')],*[w.loc[(k,j),'signed_h'] for j in ('M0','Selective')]] for k in ['Discovery','Returning','Early']])
def extract(root):
    # Read only result rows from the typeset tables. Drop rule identifiers.
    out={}
    for i,filename,starts,skip in [
      (3,'3.model',['No other activity','Review only','Review and a new audit','Review at break-even','All other work at break-even'],1),
      (4,'4.methods',['Early, initial','Early, post','Late, assignments','Late, completed','Late, positive total','Late, positive initial','Late, new'],1),
      (6,'5.1.rq1',['Early','Late',r'\quad Returning',r'\quad New'],1),
      (7,'5.1.rq1',['Initial implementation','Manual extension alone','Initial plus one extension'],1),
      (8,'5.2.rq2',['M2 vs.','M3 vs.','M9 vs.'],1),
      (13,'appendix-a',['Within-arm mean','Zero','Pooled mean','Within-arm median','Complete cases'],1),
      (16,'appendix-c',['Recorded plans','Pooled rate','Total'],1),
      (17,'appendix-d',['Early','Late'],2),
      (18,'appendix-e',['Late new','Late returning','Early'],1)]:
        rows=[]
        for line in (root/'Sections'/(filename+'.tex')).read_text().splitlines():
            if '&' not in line or not line.strip().startswith(tuple(starts)):continue
            fields=line.split('&')
            text=' '.join(fields[skip:])
            if i in (4,16):text=text.replace(',','')
            vals=re.findall(r'[-+]?\d+(?:\.\d+)?',text)
            if i==3 and '---' in text:vals.insert(1,None)
            rows.append([' '.join(fields[:skip]).strip(),vals])
        out[str(i)]=rows
    return out
headers={
3:'scenario affected_h change_pct new_h revised_h',
4:'sample tasks disallowed allowed',
6:'sample tasks initial_pct total_pct change_pp low_pp high_pp',
7:'stage ai_min manual_min reduction_pct low_pct high_pct',
8:'contrast early_min early_low early_high late_min late_low late_high',
13:'imputation tasks gain_pct low_pct high_pct',
16:'project_winner plans_win_total rate_wins_total total',
17:'contrast task_mean_min developer_mean_min lower_bound_min upper_bound_min',
18:'cohort tasks affected_tasks affected_developers baseline_mae_min revised_mae_min selective_mae_min baseline_signed_h selective_signed_h'}
def clean(s):return ' '.join(s.replace(r'\quad ','').replace('\\','').split())
data={}
refpath=Path(__file__).with_name('targets.json')
if __name__=='__main__':
    build()
    ref=json.loads(refpath.read_text())
    output=Path('tables');output.mkdir(exist_ok=True)
    records=[]
    for k,rows in data.items():
        labels=ref[str(k)]
        assert len(rows)==len(labels),(k,rows,labels)
        for (name,expected),row in zip(labels,rows):
            assert len(row)==len(expected),(k,name,row,expected)
            for column,(x,y) in enumerate(zip(row,expected),1):
                if y is None:
                    assert x is None
                    continue
                prec=len(y.split('.')[1]) if '.' in y else 0
                assert f'{x:.{prec}f}'==f'{float(y):.{prec}f}',(k,name,column,x,y)
                records.append([k,clean(name),headers[k].split()[column],x,y,'PASS'])
        with (output/f'table_{k:02}.csv').open('w',newline='') as stream:
            writer=csv.writer(stream)
            names=headers[k].split()
            writer.writerow(names)
            for (name,_),row in zip(labels,rows):
                writer.writerow([clean(name),*row,*(['']*(len(names)-len(row)-1))])
    for k,path in {19:'planning/results/gaps',9:'planning/results/estimands',10:'planning/results/calendar',11:'rq3/results/workloads',14:'rq2/analysis/rules',15:'rq2/analysis/calibration'}.items():
        shutil.copyfile(path+'.tex',output/f'table_{k:02}.tex')
    pd.DataFrame(records,columns=['table','row','field','computed','printed','status']).to_csv(output/'checks.csv',index=False)
    print(len(records),'rounded entries verified in nine tables')
