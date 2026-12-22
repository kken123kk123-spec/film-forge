"""Assemble a lake shader from validated settings and render deterministic preview stills."""
from pathlib import Path
import json, sys, subprocess
from PIL import Image

BOUNDS={'snowline':(.6,3.), 'gold_bias':(-.6,.6), 'lake_wind':(0.,3.),
        'mist':(0.,3.), 'cloud_drift':(-.2,.2)}

def assemble():
    cfg=json.loads(Path('look.json').read_text())
    if not isinstance(cfg,dict) or set(cfg)!=set(BOUNDS):
        raise ValueError('look.json needs exactly '+', '.join(BOUNDS))
    lines=[]
    for key,(lo,hi) in BOUNDS.items():
        x=cfg[key]
        if type(x) not in (int,float) or not lo<=x<=hi:
            raise ValueError(f'{key} must be between {lo} and {hi}')
        lines.append(f'#define FF_{key.upper()} ({float(x)}f)')
    for path in ['alpine.metal','light.msl','weather.msl','camera.msl','post.metal']:
        lines.append(Path(path).read_text())
    Path('film.metal').write_text('\n'.join(lines))

def image(t,w,q,mode,ev=1):
    if w%4 or w<=0 or w>6400: raise ValueError('Width must be a positive multiple of 4 up to 6400')
    if not 0<=t<30 or 20<=t<25: raise ValueError('Lake scene covers [0,20) and [25,30) seconds')
    if mode==2 and not 2.5<=t<13.5: raise ValueError('Mode 2 is for 2.50–13.49 s')
    if mode==3 and not 0<=t<2.5: raise ValueError('Mode 3 covers [0,2.5) seconds')
    frame=min(int(round(t*60)),149 if mode==3 else 809 if mode==2 else 1199 if t<20 else 1799)
    h=w*5//4
    d=subprocess.check_output(['./engine','film.metal',str(w),str(h),str(frame),'1','60',str(mode),str(q),str(ev)])
    return Image.frombytes('RGBA',(w,h),d).convert('RGB')

def proof():
    from render import compile_engine
    compile_engine()
    takes=[(.7,0),(3,0),(5.55,0),(7.23,0),(9.4,0),(11.7,0),(14,0),(15.57,0),(17.72,0),(19.4,0),(10.21,2),(25.29,0)]
    out=Image.new('RGB',(1440,1350))
    for j,(time,mode) in enumerate(takes):
        out.paste(image(time,360,2,mode), (j%4*360,j//4*450))
    out.save('proof-lake.jpg',quality=95)
if __name__=='__main__':
    if len(sys.argv)==1:proof()
    else:
        from render import compile_engine
        compile_engine()
        w,q,m=map(int,sys.argv[1:4])
        frames=[image(float(t),w,q,m) for t in sys.argv[4:]]
        out=Image.new('RGB',(w*len(frames),w*5//4))
        for i,im in enumerate(frames):out.paste(im,(w*i,0))
        out.save('test.jpg',quality=96)
