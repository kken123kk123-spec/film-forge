"""Typeset covers directly from the Metal renderer, excepting external footage."""
import titles as T
from titles import Image,ImageDraw,font,letters,emblem,shadow,A,G,scrim
import subprocess,os,math
from pathlib import Path
from render import build
def plate(w,h,t,mode,ev=1,alternate=False):
    data=subprocess.check_output(['./engine','banner.metal' if alternate else 'full.metal',str(w),str(h),str(round(t*30)),'1','30',str(mode),'2',str(ev)])
    return Image.frombytes('RGBA',(w,h),data)
def save(im,out):
    im.convert('RGB').save(out,quality=96,subsampling=0,optimize=True)
def assemble():
    build()
    path=Path('covers')
    path.mkdir(exist_ok=True)
    for h in [1920,1440]:
        tall=h==1920
        im=plate(1080,h,.81,0)
        a=Image.new('RGBA',im.size)
        y=298 if tall else 192
        emblem(a,263,y,1.05)
        letters(a,'CODEX   /   FILM FORGE',(586,y),34,'avenir',G,5)
        letters(a,'用代码造一颗星球',(540,y+157),108,'song',A,4,stroke=1)
        letters(a,'450 万颗微粒  ·  一段原创配乐',(540,y+292),42,'sans',A,2)
        im.alpha_composite(shadow(a))
        save(im,path/('cover-9x16.jpg' if tall else 'cover-3x4.jpg'))
    # Landscape camera offset moves the ring system into the right third.
    s=Path('full.metal').read_text().replace('P(.06-.07*m,.11+.02*m)','P(.446+.052*m,.015)').replace('6.3+m*1.8','5.12+m*.71').replace('-.19+.048*m,-.079+.019*m','.125+.068*m,-.249+.02*m')
    Path('banner.metal').write_text(s)
    T.W,T.H=1920,1080
    im=plate(1920,1080,29.2,4,1,True)
    a=Image.new('RGBA',im.size)
    emblem(a,166,322,1.31)
    letters(a,'C O D E X   S K I L L',(248,322),31,'avenir',G,4,'left')
    letters(a,'Film Forge',(118,485),149,'didot',A,-4,'left')
    letters(a,'用代码造一颗星球',(131,668),66,'song',A,4,'left')
    im.alpha_composite(shadow(a))
    save(im,path/'film-forge-16x9.jpg')
    Path('banner.metal').unlink()
if __name__=='__main__':assemble()
