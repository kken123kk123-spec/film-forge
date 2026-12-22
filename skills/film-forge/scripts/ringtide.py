#!/usr/bin/env python3
"""Create a local editable copy and render the RINGTIDE sample on macOS Metal."""
from pathlib import Path
import argparse, os, shutil, subprocess, sys, importlib.util
here=Path(__file__).resolve().parent
root=here.parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('output',type=Path,help='new project directory')
p.add_argument('--mode',choices=['copy','proof','draft','film'],default='proof')
a=p.parse_args()
dest=a.output.resolve()
if dest.exists():p.error('Choose a new directory to preserve earlier renders and edits')
if dest.is_relative_to(root):p.error('Choose a project outside the skill')
if a.mode!='copy':
    if sys.platform!='darwin':p.error('This scene needs an Apple silicon Mac. Use --mode copy for source only. For a cross-platform sample use field.py.')
    tools=['clang++','ffmpeg','ffprobe','bash']
    missing=[x for x in tools if not shutil.which(x)]
    for module in (['PIL'] if a.mode=='proof' else ['PIL','scipy','numpy']):
        if not importlib.util.find_spec(module):missing.append(module)
    if missing:p.error('Missing: '+', '.join(missing))
shutil.copytree(root/'assets/ringtide',dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.DS_Store'))
for f in ['cut.py','review.py']:
    shutil.copyfile(here/f,dest/f)
print('RINGTIDE project',dest,flush=True)
def run(*cmd,**variables):
    subprocess.run(cmd,cwd=dest,env={**os.environ,**variables},check=True)
if a.mode=='copy':sys.exit(0)
py=sys.executable
if a.mode=='proof':
    run(py,'-c','from render import build; build()')
    run(py,'peek.py','378','0.5','10.0','17.5','20','26.5','30')
    run('bash','dust/render.sh','previews',WIDTH='378',START='138',STOP='139',COUNT='650000',SAMPLES='2')
else:
    draft=a.mode=='draft'
    width='360' if draft else '1080'
    run(py,'render.py','--width',width,'--quality','1' if draft else '2')
    run('bash','dust/render.sh',WIDTH=width,COUNT='420000' if draft else '4500000',SAMPLES='2' if draft else '12')
    run(py,'audio/score.py')
    run(py,'cut.py','edit.json','clean.mp4','--crf','15')
    if not draft:run(py,'titles.py')
    run(py,'review.py','clean.mp4' if draft else 'social.mp4','review','--expect','960','--audio','--count','25')
