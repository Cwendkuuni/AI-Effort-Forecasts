"""Usage: python tools/compare_paper.py OUTPUT LATEX_ROOT. Requires pdftoppm."""
import subprocess,sys
sys.dont_write_bytecode=True
from pathlib import Path
run,src=map(Path,sys.argv[1:])
def raster(path):
    return subprocess.check_output(['pdftoppm','-scale-to','750','-singlefile',str(path)])
figures={'RQ1_budget':'RQ1_budget','RQ2_changes':'RQ2_changes','RQ3_offsets':'RQ3_offsets'}
figures.update({k:k for k in ['Concept_horizontal','Study_design','claims','ratios']})
for dst,generated in figures.items():
    if raster(src/'figures'/(dst+'.pdf'))!=raster(run/'figures'/(generated+'.pdf')):
        raise ValueError('Rendered figure differs: '+dst)
    print('Rendered match',dst)
for dst,generated in [('rq3/results/gaps','planning/results/gaps'),('rq2/analysis/rules','rq2/analysis/rules'),('rq2/analysis/calibration','rq2/analysis/calibration'),('rq3/results/workloads','rq3/results/workloads'),('rq2/analysis/estimands','planning/results/estimands'),('rq3/results/calendar','planning/results/calendar')]:
    if (src/(dst+'.tex')).read_bytes()!=(run/(generated+'.tex')).read_bytes():raise ValueError(dst)
    print('Table match',dst)
import json
from tables import extract
if extract(src)!=json.loads(Path(__file__).with_name('targets.json').read_text()):
    raise ValueError('Mismatch in hand-typeset numerical rows')
if not (run/'tables/checks.csv').exists():raise ValueError('Missing calculated table checks')
print('Printed rows match in Tables 3, 4, 6, 7, 8, 14, 17, 18 and 19')
