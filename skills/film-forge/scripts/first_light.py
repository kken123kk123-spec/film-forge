#!/usr/bin/env python3
"""Copy and render First Light in a new project folder. macOS Metal is needed to render."""
import argparse, shutil, subprocess, sys
from pathlib import Path
from importlib.util import find_spec

here=Path(__file__).resolve().parent
root=here.parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('output',type=Path,help='New writable directory for all source files and local renders')
p.add_argument('--mode',choices=['copy','proof','film','nature','guide'],default='proof',
               help='film builds all three deliverables. proof builds twelve test frames.')
a=p.parse_args()
dest=a.output.resolve()
if dest.exists() or dest.is_relative_to(root):
    p.error('Choose a new folder outside the skill')
if a.mode!='copy':
    if sys.platform!='darwin':
        p.error('This renderer needs an Apple silicon Mac. Use --mode copy to read the source elsewhere.')
    missing=[i for i in ['clang++'] if not shutil.which(i)]
    modules=['PIL']
    if a.mode!='proof':
        missing.extend(i for i in ['ffmpeg','ffprobe','bash'] if not shutil.which(i))
        modules+=['numpy','scipy']
    missing.extend(i for i in modules if not find_spec(i))
    if missing:p.error('Missing dependencies: '+', '.join(missing))
shutil.copytree(root/'assets/first-light',dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.DS_Store'))
for name in ('cut.py','review.py'):
    shutil.copyfile(here/name,dest/name)
print('First Light project',dest,flush=True)
if a.mode!='copy':
    subprocess.run([sys.executable,'produce.py',a.mode],cwd=dest,check=True)
