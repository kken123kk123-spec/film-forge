"""Render a 3:4 poster from the live terrain. Run inside a project copy."""
import argparse,subprocess
from render import compile_engine
from pathlib import Path
from PIL import Image
import math,titles as g
def launch(im):
    img=im.copy()
    g.W,g.H=img.size
    a=g.panel()
    g.letters(a,'用代码造一座山',(1080,350),232,'black',g.A,13,stroke=0)
    g.letters(a,'Film Forge   ·   Codex Skill',(1080,544),78,'avenir',g.G,6)
    matte=Image.new('L',(1,g.H))
    matte.putdata([round(255*.72*math.exp(-((i-168)/561)**2)) for i in range(g.H)])
    overlay=Image.new('RGBA',img.size,(3,9,21))
    overlay.putalpha(matte.resize(img.size))
    img.alpha_composite(overlay)
    img.alpha_composite(g.shadow(a,.64))
    return img.convert('RGB')

def cover(colour='cyan'):
    w,h=2160,2880
    mode=6 if colour=='cyan' else 5
    data=subprocess.check_output(['./engine','film.metal',str(w),str(h),'91','1','60',str(mode),'3','1.04'])
    picture=Image.frombytes('RGBA',(w,h),data)
    dest=Path('gallery')/('cover-'+colour+'.jpg')
    dest.parent.mkdir(exist_ok=True)
    launch(picture).save(dest,quality=96,subsampling=0)
    print(dest)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--colour',choices=('cyan','gold'),default='cyan')
    args=parser.parse_args()
    compile_engine()
    cover(args.colour)
