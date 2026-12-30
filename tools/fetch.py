"""Retrieve the two public METR Git blobs or the CESAW archive by verified content."""
from pathlib import Path
import argparse,urllib.request,base64,json,hashlib
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('source', choices=['metr','cesaw'])
cli.add_argument('folder',type=Path)
args=cli.parse_args()
args.folder.mkdir(exist_ok=True,parents=True)
def get(url):
    print(url)
    with urllib.request.urlopen(url,timeout=180) as response:return response.read()
def cache(name,url,digest,blob=False):
    dest=args.folder/name
    if dest.exists():raw=dest.read_bytes()
    else:
        raw=get(url)
        if blob:raw=base64.b64decode(json.loads(raw)['content'])
    if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Unexpected input '+name)
    if not dest.exists():
        with dest.open('xb') as f:f.write(raw)
    print(dest,'verified')
if args.source=='metr':
    cache('early.csv','https://api.github.com/repos/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs/git/blobs/b61294d8214aa723d2b15986ab050e516955004a','1493fc46dc379b15d2c39273fa7a7ee98767ff0d90dea113f300d7338f165746',True)
    cache('data.csv','https://api.github.com/repos/METR/Measuring-Late-2025-AI-on-OSS-Devs/git/blobs/96ce351cc1bbdb3d3bfc863d4beca038754392d2','fa238b373596d5c7538f4203dd1cb316f66c1b460b11485eded6bc74430b3ceb',True)
else:
    cache('CESAW.tgz','https://raw.githubusercontent.com/Derek-Jones/Software-estimation-datasets/c2677b2d63343e80b4cfb024dbbbe1634d88e7e8/CESAW.tgz','4d9fba951c119c3ec832ef3aeffd85ad5ff1730b7243dd2b6c9c34074a35c9e4')
