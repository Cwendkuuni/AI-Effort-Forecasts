"""Rebuild or import analysis inputs, verify each against the reference, write a separate overlay."""
import argparse,hashlib,io,tarfile
from pathlib import Path
import pandas as pd
import numpy as np
if not __debug__:raise RuntimeError('Assertions required')
root=Path(__file__).resolve().parents[1]
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('source',choices=['metr','cesaw','echo','aidev','cesaw-tables'])
cli.add_argument('input',type=Path)
cli.add_argument('output',type=Path)
args=cli.parse_args()
src=args.input
if args.output.exists():raise FileExistsError(args.output)
tables={}
def add(frame,*paths):
    for name in paths:
        ref=pd.read_csv(root/name)
        result=frame[ref.columns].reset_index(drop=True)
        pd.testing.assert_frame_equal(result,ref,check_dtype=False,check_exact=False,atol=1e-8,rtol=1e-10,obj=name)
        tables[name]=result
def checked(path,digest):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Unexpected SHA-256 for '+str(path))
    return raw
if args.source=='metr':
    for name,file,digest in [('early','early.csv','1493fc46dc379b15d2c39273fa7a7ee98767ff0d90dea113f300d7338f165746'),
                              ('late','data.csv','fa238b373596d5c7538f4203dd1cb316f66c1b460b11485eded6bc74430b3ceb')]:
        x=pd.read_csv(io.BytesIO(checked(src/file,digest)))
        add(x,f'planning/inputs/{name}.csv')
        if name=='late':add(x,'planning/inputs/dates.csv')
        add(x,*[f'rq{i}/inputs/{name}.csv' for i in [1,2]])
if args.source=='echo':
    add(pd.read_csv(src/'links.csv'),'rq1/inputs/links.csv')
    add(pd.read_csv(src/'sensitivity.csv'),'rq1/inputs/echo_sensitivity.csv')
if args.source=='aidev':
    for name in ['inventory','monthly','predictions']:
        add(pd.read_csv(src/(name+'.csv')),f'rq3/inputs/{name}.csv')
if args.source=='cesaw':
    raw=checked(src,'4d9fba951c119c3ec832ef3aeffd85ad5ff1730b7243dd2b6c9c34074a35c9e4')
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        def read(name):
            return pd.read_csv(archive.extractfile('data/CESAW_'+name+'_fact.csv.xz'),compression='xz',keep_default_na=False)
        t,s=read('task'),read('time')
    assert t.shape==(61817,12) and s.shape==(203621,15)
    a,p,l=t.task_actual_time_minutes,t.task_plan_time_minutes,s.time_log_delta_minutes
    k='project_key'
    f=t.phase_short_name
    c=f.eq('Code')
    r=f.isin(['Code Review','Code Inspect'])
    u=f.isin(['Work','Misc','Task',chr(92)+'N'])
    b=f.isin(['Ident','Reqts','HLD','Design','Code','Test Devel','Documentation'])
    x=pd.DataFrame(dict(actual=a,planned=p,code=a*c,planned_code=p*c,review=a*r,
                          construction=a*b,generic=a*u,design_code=a*f.isin(['Design','Code']))).groupby(t[k]).sum()
    x['share']=x.code/x.actual
    x['plan_share']=x.planned_code/x.planned
    assert len(x)==45 and (x.code>0).sum()==36 and (x.planned>0).all() and x.code.sum()==950221
    assert (x.planned_code.gt(0)==x.code.gt(0)).all()
    # Use the unique observed organization for each project with logs.
    org=s.groupby(k).organization.agg(lambda v:'|'.join(sorted(set(v)-{''})) or '?')
    assert not org.str.contains('[|]').any()
    x['org']=org.reindex(x.index,fill_value='?')
    x['log_total']=l.groupby(s[k]).sum()
    x['log_code']=(l*s.phase_short_name.eq('Code')).groupby(s[k]).sum()
    x['log_share']=x.log_code/x.log_total
    x['minutes_difference']=x.actual-x.log_total
    assert x.log_total.count()==39 and x.log_total.sum()==l.sum()
    projects=x.reset_index()
    d=t[t.phase_short_name.isin(['Code Review','Code Inspect'])].copy()
    d['reviews']=d.phase_short_name.eq('Code Review').astype(int)
    d['review_min']=d.reviews*d.task_actual_time_minutes
    d['positive_plan']=(d.task_plan_time_minutes>0).astype(int)
    x=d.groupby(k).agg(rows=('reviews','size'),reviews=('reviews','sum'),review_min=('review_min','sum'),
                       actual=('task_actual_time_minutes','sum'),plan=('task_plan_time_minutes','sum'),positive=('positive_plan','sum'))
    x['inspects']=x.rows-x.reviews
    x['inspect_min']=x.actual-x.review_min
    x['org']=org.reindex(x.index,fill_value='?')
    x['minutes_per_row']=x.actual/x.rows
    assert len(x)==39 and x.rows.sum()==8530 and x.actual.sum()==676896
    reviews=x.reset_index()
if args.source=='cesaw-tables':
    projects=pd.read_csv(src/'projects.csv')
    reviews=pd.read_csv(src/'review.csv')
if args.source.startswith('cesaw'):
    add(projects,'rq1/inputs/projects.csv','rq3/inputs/projects.csv')
    add(reviews,'rq2/inputs/review.csv','rq3/inputs/review.csv')
args.output.mkdir(parents=True)
for path,df in tables.items():
    out=args.output/path
    out.parent.mkdir(parents=True,exist_ok=True)
    df.to_csv(out,index=False)
    print(path,len(df),'rows verified')
