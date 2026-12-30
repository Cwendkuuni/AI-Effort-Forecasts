"""Reproduce the analyses in a new directory and compare regenerated outputs."""
from pathlib import Path
import argparse,sys,shutil,subprocess,hashlib,os,json,platform,time
base=Path(__file__).resolve().parent
if not __debug__: raise RuntimeError('Assertions must be enabled')
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('output',nargs='?',type=Path,default=base/'reproduced')
cli.add_argument('--verify-only',action='store_true')
cli.add_argument('--diagrams',action='store_true',help='Regenerate diagrams using ReportLab and Liberation Sans')
cli.add_argument('--overlay',type=Path,action='append',default=[],help='Directory produced by tools/prepare.py, repeat for each source')
args=cli.parse_args()
manifest=base/'SHA256SUMS'
entries=manifest.read_text().splitlines()
if not entries:raise RuntimeError('Empty manifest')
for line in entries:
    sha,name=line.split('  ',1)
    if hashlib.sha256((base/name).read_bytes()).hexdigest()!=sha:raise ValueError(name)
print('Integrity OK',len(entries),'files',flush=True)
if args.verify_only:sys.exit(0)
dest=args.output.resolve()
folders=['planning','threshold','rq1','rq2','rq3','validity_checks','model_checks','methods_checks','design','figures']
if any(base/f in dest.parents for f in folders):raise ValueError('Choose an output outside module directories')
if dest.exists():cli.error(f'Output already exists: {dest}. Choose a new directory to preserve previous results.')
dest.mkdir(parents=True,exist_ok=False)
for folder in folders:
    shutil.copytree(base/folder,dest/folder,ignore=shutil.ignore_patterns('__pycache__','.venv','data','*.parquet'))
# Remove saved outputs before running so that a skipped computation cannot pass by accident.
patterns=['planning/results/*','rq1/results/*','rq2/analysis/*','rq2/*.csv',
          'rq2/inputs/held.csv','rq2/inputs/transfer.csv','rq3/inputs/held.csv','rq3/inputs/transfer.csv',
          'rq3/inputs/factors.csv','rq3/results/*','validity_checks/*.csv']
outputs=[p.relative_to(base) for pattern in patterns for p in base.glob(pattern) if p.is_file()]
for path in outputs:(dest/path).unlink()
for fig in (dest/'figures').glob('*.pdf'):
    if args.diagrams or fig.stem not in ['Concept_horizontal','Study_design']:fig.unlink()
import pandas as pd
overrides=[]
for folder in args.overlay:
    files=list(folder.glob('rq[123]/inputs/*.csv'))+list(folder.glob('planning/inputs/*.csv'))
    if not files:raise ValueError(folder)
    for f in sorted(files):
        key=f.relative_to(folder)
        if key in outputs or str(key) in overrides:raise ValueError(key)
        pd.testing.assert_frame_equal(pd.read_csv(base/key),pd.read_csv(f),check_dtype=False,check_exact=False,atol=1e-8,rtol=1e-10)
        shutil.copyfile(f,dest/key)
        overrides.append(str(key))
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
os.environ.update(MPLBACKEND='Agg',PYTHONHASHSEED='0',PYTHONOPTIMIZE='0')
start=time.monotonic()
if args.diagrams:
    candidates=[Path(os.getenv('FONT_DIR','.')),Path('/usr/share/fonts/truetype/liberation'),Path('/usr/share/fonts/truetype/liberation2'),Path.home()/'Library/Fonts',Path('/Library/Fonts')]
    for font in candidates:
        if all((font/('LiberationSans-'+style+'.ttf')).is_file() for style in ('Regular','Bold')):
            os.environ['FONT_DIR']=str(font.resolve());break
    else:raise SystemExit('Set FONT_DIR to the directory containing LiberationSans-Regular.ttf and LiberationSans-Bold.ttf or omit --diagrams.')
def call(script,*args):
    print('Running',script,flush=True)
    subprocess.run([sys.executable,'-B',script,*args],cwd=dest,check=True)
call('methods_checks/replay.py','methods_checks/fixture')
call('model_checks/verify.py')
for n in range(1,4):
    if n==3:
        for name in ['inputs/held.csv','inputs/transfer.csv','factors.csv']:
            shutil.copyfile(dest/'rq2'/name,dest/'rq3/inputs'/Path(name).name)
    call('rq%d/run.py'%n)
call('model_checks/check_discussion.py')
for name in ['held','transfer']:
    shutil.copyfile(dest/'rq2/inputs'/(name+'.csv'),dest/'planning/inputs'/(name+'.csv'))
shutil.copytree(dest/'planning/inputs',dest/'threshold/inputs')
call('threshold/run.py')
call('planning/run.py')
call('planning/gaps.py')
for k in ('ratios','claims'):
    shutil.copyfile(dest/'planning/results'/(k+'.pdf'), dest/'figures'/(k+'.pdf'))
for name in ['check','verify','check_conclusion']:call('validity_checks/'+name+'.py')
call(str(base/'tools/tables.py'))
if args.diagrams:
    for name in ['concept','pipeline']:call('design/'+name+'.py')
for path in outputs:
    if path.suffix=='.pdf' and 'months' not in path.name:shutil.copyfile(dest/path,dest/'figures'/path.name)
import pandas as pd,numpy as np,matplotlib
for path in outputs:
    a,b=base/path,dest/path
    assert b.stat().st_size>0,path
    if path.suffix=='.csv' and a.read_bytes()!=b.read_bytes():
        pd.testing.assert_frame_equal(pd.read_csv(a),pd.read_csv(b),check_dtype=False,check_exact=False,atol=1e-7,rtol=1e-9,obj=str(path))
    if path.suffix=='.tex':assert a.read_text()==b.read_text(),path
call(str(base/'tools/check_findings.py'))
for name in ['Concept_horizontal','Study_design','RQ1_budget','claims','RQ2_changes','ratios','RQ3_offsets']:
    assert (dest/'figures'/(name+'.pdf')).read_bytes().startswith(b'%PDF')
from importlib.metadata import version
report=dict(dependencies={n:version(n) for n in ['numpy','pandas','matplotlib','scipy','reportlab']},
            numerical_entries=len(pd.read_csv(dest/'tables/checks.csv')),checks=len(pd.read_csv(dest/'findings.csv')),
            python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,matplotlib=matplotlib.__version__,
            overlays=overrides,regenerated=sorted(map(str,outputs)),seconds=round(time.monotonic()-start,2),diagrams=args.diagrams)
(dest/'run.json').write_text(json.dumps(report,indent=2)+'\n')
print('Offline reproduction complete',flush=True)
