"""Reconstruct five source snapshots, run paired analyses and verify published results."""
from pathlib import Path
import argparse,os,subprocess,sys,shutil,tempfile,hashlib,json,time
start=time.monotonic()
root=Path(__file__).resolve().parent
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('output',type=Path)
cli.add_argument('--cache',type=Path,default=root/'source-data')
cli.add_argument('--diagrams',action='store_true')
cli.add_argument('--paper',type=Path,help='Optional manuscript directory for figure and table comparison')
args=cli.parse_args()
if not __debug__:raise RuntimeError('Assertions required')
import pyarrow
dst=args.output.resolve()
cache=args.cache.resolve()
if dst.exists():cli.error(f'Output already exists: {dst}. Choose a new directory to preserve previous results.')
if dst in cache.parents or cache==dst:cli.error('Keep source data outside the output directory.')
if args.paper and not args.diagrams:cli.error('--paper requires --diagrams')
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
def run(script,*params):
    print('Running',script,flush=True)
    subprocess.run([sys.executable,'-B',str(root/script),*map(str,params)],check=True)
run('reproduce.py','--verify-only')
for name in ['metr','cesaw']:run('tools/fetch.py',name,cache/name)
# Work in scratch copies to avoid modifying the distributed upstream code.
with tempfile.TemporaryDirectory() as scratch:
    tmp=Path(scratch)
    params=[]
    def add(source,path):
        location=tmp/'overlay'/source
        run('tools/prepare.py',source,path,location)
        params.extend(['--overlay',location])
    add('metr',cache/'metr');add('cesaw',cache/'cesaw/CESAW.tgz')
    for key,module in [('echo','rq1/upstream_echo'),('aidev','rq3/upstream')]:
        unit=tmp/key
        shutil.copytree(root/module,unit,ignore=shutil.ignore_patterns('data','results','.venv','*.parquet'))
        src=cache/key;src.mkdir(parents=True,exist_ok=True)
        if key=='echo':
            (unit/'data').mkdir()
            for line in (unit/'inputs.sha256').read_text().splitlines():
                name=Path(line.split()[1]).name
                if (src/name).exists():shutil.copyfile(src/name,unit/'data'/name)
        else:os.environ['AIDEV_DIR']=str(src)
        run(unit/'analyze.py')
        if key=='echo':
            for p in (unit/'data').glob('*.csv'):
                if not (src/p.name).exists():shutil.copyfile(p,src/p.name)
        else:run(unit/'verify.py')
        add(key,unit/'results')
    run('reproduce.py',dst,*params,*(['--diagrams'] if args.diagrams else []))
    for k in ('echo','aidev'):shutil.copytree(tmp/k/'results',dst/'upstream'/k)
if args.paper:run('tools/compare_paper.py',dst,args.paper.resolve())
files={}
for group in ['metr','cesaw','echo','aidev']:
    for path in sorted((cache/group).iterdir()):
        if path.is_file() and path.name.endswith(('.csv','.tgz','.parquet')):
            with path.open('rb') as f:files[str(path.relative_to(cache))]=hashlib.file_digest(f,'sha256').hexdigest()
(dst/'sources.json').write_text(json.dumps(dict(seconds=round(time.monotonic()-start,2),pyarrow=pyarrow.__version__,paper_checked=bool(args.paper),files=files),indent=2)+'\n')
print('Source reconstruction passed',dst)
