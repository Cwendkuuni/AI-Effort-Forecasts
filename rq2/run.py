import os,sys,subprocess
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
for f in ['heldout','transfer','calibrate','summarize']:
    subprocess.run([sys.executable,f+'.py'],check=True)
