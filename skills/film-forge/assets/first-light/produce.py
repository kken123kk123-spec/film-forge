"""Run inside the project copy. The renderer regenerates each plate in place."""
import argparse,sys,subprocess
from pathlib import Path
base=Path(__file__).resolve().parent

def run(*args):
    print('>',*args,flush=True)
    subprocess.run(args,cwd=base,check=True)
py=sys.executable

def make(plan,title,crf):
    run(py,'cut.py',plan,title+'.mp4','--crf',str(crf))
    inspect(title)

def inspect(title):
    run(py,'review.py',title+'.mp4',title+'-qc','--expect','1800','--audio','--count','30')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['proof','film','nature','guide'])
    mode=p.parse_args().mode
    if mode=='proof':
        run(py,'lake_preview.py')
        sys.exit()
    guide=mode in ['film','guide']
    nature=mode in ['film','nature']
    outputs=(['social','clean'] if guide else [])+(['nature'] if nature else [])
    for prefix in outputs:
        if (base/(prefix+'.mp4')).exists():p.error(f'{prefix}.mp4 already exists. Choose a clean project copy.')
    if guide:
        run(py,'-c','from titles import cards; cards()')
    plates=['dawn','flight','return']+(['build','inserts'] if guide else [])+(['summit'] if nature else [])
    run(py,'render.py',*plates)
    run('bash','dunes/render.sh')
    run('bash','coast/render.sh')
    run(py,'audio/score.py')
    if nature:make('landscape.json','nature',15)
    if guide:
        make('edit.json','clean',14)
        run(py,'titles.py')
        inspect('social')
    if mode=='film':run(py,'posters.py')
