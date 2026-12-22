"""Original RINGTIDE graphics. Uses system fonts on macOS and Pillow for alpha overlays."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
import math,subprocess,sys,os,functools
base=Path(__file__).resolve().parent
os.chdir(base)
A=(255,247,226)
G=(255,204,137)
W,H=1080,1920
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
def emblem(im,x,y,scale=1.0):
    a=Image.new('RGBA',(320,320))
    d=ImageDraw.Draw(a)
    d.ellipse((86,86,234,234),outline=G,width=7)
    d.ellipse((16,127,304,193),outline=G,width=6)
    d.ellipse((252,118,277,143),fill=G)
    a=a.rotate(31,Image.Resampling.BICUBIC)
    r=round(42*scale)
    im.alpha_composite(a.resize((r*2,r*2),Image.Resampling.LANCZOS),(x-r,y-r))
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
def group(label,y,topline,botline):
    a=panel()
    letters(a,label,(540,y),34,'avenir',G,6)
    letters(a,topline,(540,y+90),74,'song',A,3)
    if botline:letters(a,botline,(540,y+182),37,'sans',A,3)
    return scrim(shadow(a),y+58,.58 if y>800 else .56 if y<240 else .14,184)
def cards():
    a=panel();emblem(a,248,273,.94)
    letters(a,'FILM FORGE   /   CODEX',(588,272),33,'avenir',G,6)
    letters(a,'用代码造一颗星球',(540,410),105,'song',A,5,stroke=1)
    b=panel();letters(b,'连配乐也是代码写的',(540,546),47,'sans',A,5)
    c=group('01    /    PARTICLES',224,'450 万颗微粒，聚成星环','')
    d=group('02    /    LIGHT',255,'让行星的影子落在环上','')
    e=group('03    /    TERRAIN',1216,'从等高线到云海','')
    f=panel()
    letters(f,'环潮',(540,1186),128,'song',A,46)
    letters(f,'RINGTIDE',(540,1300),33,'avenir',G,15)
    g=panel()
    letters(g,'$film-forge',(540,1414),59,'mono',G,1)
    letters(g,'Codex Skill 与本片源码同步发布',(540,1493),42,'sans',A,2)
    return [
        (shadow(a),0,3.67,0,.39),(shadow(b),.65,3.55,.31,.36),
        (c,5.78,9.35,.38,.36),(d,10.43,13.65,.37,.38),
        (e,16.28,19.34,.32,.42),
        (shadow(f),28.06,32.,.43,0),(shadow(g),28.57,32.,.35,0)
    ]
def sample(t):
    data=subprocess.check_output(['ffmpeg','-v','error','-ss',str(t),'-i','clean.mp4','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
    return Image.frombytes('RGB',(W,H),data).convert('RGBA')
def test(cards):
    o=Image.new('RGB',(360*5,640))
    for j,t in enumerate([1.1,8.13,11.55,17.51,30.33]):
        im=sample(t)
        for a,u,v,fade,end in cards:
            if u<=t<v:im.alpha_composite(a)
        o.paste(im.resize((360,640),Image.Resampling.LANCZOS),(j*360,0))
    o.save('proof.png')
def make(cards):
    prefix=Path('gfx')
    prefix.mkdir(exist_ok=True)
    cmd=['ffmpeg','-v','error','-y','-i','clean.mp4']
    graph=[];tag='0:v'
    for j,(a,u,v,fade,end) in enumerate(cards):
        x,y,x1,y1=a.getbbox()
        x,y=x//2*2,y//2*2
        g=prefix/f'{j}.png'
        a.crop((x,y,(x1+1)//2*2,(y1+1)//2*2)).save(g)
        cmd+=['-loop','1','-framerate','30','-i',str(g)]
        pipe=f'[{j+1}:v]format=rgba'
        if fade:pipe+=f',fade=t=in:st={u}:d={fade}:alpha=1'
        if end:pipe+=f',fade=t=out:st={v-end}:d={end}:alpha=1'
        graph.append(pipe+f'[t{j}]')
        yexpr=str(y) if not fade else f'{y}+24*pow(1-clip((t-{u})/{fade},0,1),3)'
        graph.append(f"[{tag}][t{j}]overlay=x={x}:y='{yexpr}':shortest=1:enable='between(t,{u},{v})'[o{j}]")
        tag=f'o{j}'
    graph.append(f'[{tag}]setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[video]')
    cmd+=['-filter_complex',';'.join(graph),'-map','[video]','-map','0:a:0','-c:a','copy','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart','social.mp4']
    subprocess.run(cmd,check=True)
if __name__=='__main__':
    c=cards()
    if '--test' in sys.argv:test(c)
    else:make(c)
