"""First Light · film typography. Uses system fonts on macOS and Pillow for alpha overlays."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
import math,subprocess,sys,os,functools
base=Path(__file__).resolve().parent
os.chdir(base)
A=(255,247,226)
G=(255,218,161)
W,H=1080,1350
F=Path('/System/Library/Fonts')
def font(f,size):
    code={'song':('Supplemental/Songti.ttc',1),'black':('Supplemental/Songti.ttc',0),'sans':('Hiragino Sans GB.ttc',2),'didot':('Supplemental/Didot.ttc',0),'it':('Supplemental/Baskerville.ttc',2),'avenir':('Avenir Next.ttc',2),'mono':('Menlo.ttc',0)}[f]
    return ImageFont.truetype(str(F/code[0]),size,index=code[1])
def letters(im,st,xy,size,f='song',color=A,track=0,anchor='center',stroke=0):
    dr=ImageDraw.Draw(im);ft=font(f,size)
    y=xy[1]
    widths=[dr.textlength(s,font=ft) for s in st]
    width=sum(widths)+track*(len(st)-1)
    x=xy[0]-width*.5 if anchor=='center' else xy[0]
    if x<0 or x+width>W:raise ValueError((st,x,width))
    for c,l in zip(st,widths):
        dr.text((round(x),y),c,font=ft,fill=color,anchor='lm',stroke_width=stroke)
        x+=l+track
def panel():
    return Image.new('RGBA',(W,H))
def shadow(im,amount=.86):
    mask=im.getchannel('A')
    sh=Image.new('RGBA',im.size,(3,8,16))
    s1=mask.filter(ImageFilter.GaussianBlur(6))
    s2=mask.filter(ImageFilter.GaussianBlur(18))
    sh.putalpha(ImageChops.add(s1,s2).point(lambda i:round(i*amount)))
    return Image.alpha_composite(sh,im)
def scrim(a,y,strength,r):
    b=Image.new('RGBA',(W,H),(3,10,22))
    mask=Image.new('L',(1,H))
    mask.putdata([round(255*strength*math.exp(-((i-y)/r)**2)) for i in range(H)])
    b.putalpha(mask.resize((W,H)))
    return Image.alpha_composite(b,a)
def head():
    a=panel()
    letters(a,'用代码造一座山',(540,168),80,'song',A,9,stroke=1)
    return scrim(shadow(a,.66),83,.57,218)

def chapter(i,body):
    a=panel()
    y=1005
    letters(a,f'{i:02d}',(103,y+1),62,'it',G,1)
    ImageDraw.Draw(a).line((157,y+2,211,y+2),G,width=2)
    letters(a,body,(240,y),59,'song',A,5,'left',1)
    return shadow(a,.90)

def closing():
    a=panel()
    letters(a,'山湖初醒',(540,922),98,'song',A,21,stroke=1)
    letters(a,'Film Forge    ·    Codex Skill',(540,1036),44,'avenir',G,2)
    return scrim(shadow(a,.90),945,.51,193)

# Integer frame edges at 60 fps. Keep the swing past the wall and the sunset clear.
def cards():
    cues=[
      (150,255,'用线勾出山脊'),
      (255,360,'让山谷成形'),
      (360,450,'光从左边来'),
      (450,561,'雪留在缓坡上'),
      (561,690,'沿岸种下落叶松'),
      (690,789,'湖里多了一座山'),
      (789,870,'贴着山崖飞'),
      (1098,1198,'等星星亮起')]
    z=[(head(),.15,2.32,.38,.39)]
    for i,(start,stop,body) in enumerate(cues,1):
        z.append((chapter(i,body),start/60,stop/60,.20 if i!=8 else .28,.18 if i<7 else .30))
    return z+[(closing(),26.80,29.91,.60,.44)]

def fade_image(image,value):
    if value>=1:return image
    smooth=value*value*(3.-2.*value)
    tmp=image.copy()
    tmp.putalpha(image.getchannel('A').point(lambda k:round(k*smooth)))
    return tmp

@functools.lru_cache(maxsize=1)
def lower_left():
    # One continuous pool of shade under all cues. A fade per cue pumps the exposure.
    matte=scrim(panel(),1004,.30,157)
    x=Image.new('L',(W,1))
    x.putdata([round(255*min(1.,max(0.,(1030-i)/390))) for i in range(W)])
    matte.putalpha(ImageChops.multiply(matte.getchannel('A'),x.resize((W,H))))
    return matte

def layer(c,t,cache):
    for im,u,v,fade,end in c:
        if not u<=t<v:continue
        a=min(1.,(t-u)/fade if fade else 1.,(v-t)/end if end else 1.)
        if a>=1 and u in cache:return cache[u]
        title=fade_image(im,a)
        if c[1][1]<=t<c[-2][2]:
            a0,b0=(c[1][1],c[-3][2]) if u<c[-2][1] else (u,v)
            opacity=min(1.,(t-a0)/fade,(b0-t)/end)
            title=Image.alpha_composite(fade_image(lower_left(),opacity),title)
        if a>=1:cache[u]=title
        return title
    return None

def sample(t):
    data=subprocess.check_output(['ffmpeg','-v','error','-ss',str(t),'-i','clean.mp4','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
    return Image.frombytes('RGB',(W,H),data).convert('RGBA')

def test(c):
    o=Image.new('RGB',(340*4,425*3))
    for j,t in enumerate([.36,3.2,5.61,7.10,8.93,10.91,12.65,13.69,15.33,17.5,19.3,28.7]):
        im=sample(t)
        overlay=layer(c,t,{})
        if overlay:im.alpha_composite(overlay)
        o.paste(im.resize((340,425),Image.Resampling.LANCZOS),(j%4*340,j//4*425))
    o.save('proof.jpg',quality=95)

def make(c):
    cmd=['ffmpeg','-v','error','-y','-i','clean.mp4','-thread_queue_size','8','-f','rawvideo','-pix_fmt','rgba','-s','1080x1350','-r','60','-i','-',
         '-filter_complex','[0:v][1:v]overlay=x=0:y=0:shortest=1,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[video]',
         '-map','[video]','-map','0:a:0','-c:a','copy','-c:v','libx264','-preset','medium','-threads','6','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart','social.mp4']
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        blank=panel().tobytes()
        cache,encoded={},{}
        for j in range(1800):
            frame=layer(c,j/60,cache)
            if frame is None:buf=blank
            elif id(frame) in encoded:buf=encoded[id(frame)]
            else:
                buf=frame.tobytes()
                if any(frame is obj for obj in cache.values()):encoded[id(frame)]=buf
            p.stdin.write(buf)
        p.stdin.close()
        if p.wait():raise RuntimeError('Title render failed')
if __name__=='__main__':
    c=cards()
    test(c)
    if '--test' not in sys.argv:make(c)
