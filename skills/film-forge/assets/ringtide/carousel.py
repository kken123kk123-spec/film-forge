"""Design additional 3:4 release pages from rendered film frames."""
from titles import *
import titles
from pathlib import Path
out=Path('cards')
out.mkdir(exist_ok=True)
K=(8,15,23)
B=(183,204,211)
I=(246,239,223)
titles.W=1080
def crop(t,y=460,h=850):
    if t in ('wire','light'):
        from render import build
        build()
        code=Path('full.metal').read_text()
        v='0.' if t=='wire' else '1.'
        code=code.replace('float reveal=ss(16.26,18.37,t);','float reveal='+v+';')
        code=code.replace('if(t<18.75)','if(true)')
        name=Path('compare.metal')
        name.write_text(code)
        data=subprocess.check_output(['./engine',str(name),'1080','1920','576','1','30','2','2'])
        name.unlink()
        return Image.frombytes('RGBA',(1080,1920),data).crop((0,y,1080,y+h))
    return sample(t).crop((0,y,1080,y+h))
def texture(im,level=1):
    return im
def header(a,k,label):
    emblem(a,91,76,.9)
    letters(a,'FILM FORGE',(148,76),32,'avenir',G,5,'left')
    letters(a,label,(804,76),28,'avenir',G,4)
    letters(a,'0'+str(k),(978,76),40,'it',A,1)
    ImageDraw.Draw(a).line((62,140,1018,140),fill=(*G,137),width=2)
def basecard():
    return Image.new('RGBA',(1080,1440),K)
def write(a,num):
    a.convert('RGB').save(out/f'0{num}-Ringtide.jpg',quality=95,subsampling=0,optimize=True)
def body(a,title,rows,y=1028):
    letters(a,title,(61,y),73,'song',I,1,'left')
    for i,row in enumerate(rows):
        letters(a,row,(64,y+117+63*i),40,'sans',B,0,'left')
def stacked(num,kind,title,rows,t1,t2,y1,y2,lab1,lab2):
    a=basecard()
    a.alpha_composite(crop(t1,y1,368),(0,178))
    a.alpha_composite(crop(t2,y2,368),(0,552))
    layer=basecard();layer.putalpha(0)
    for y,lab in [(500,lab1),(874,lab2)]:
        letters(layer,lab,(65,y),32,'mono',A,2,'left')
    a.alpha_composite(shadow(layer))
    header(a,num,kind)
    body(a,title,rows)
    write(a,num)
stacked(2,'MATCH CUT','让星尘接住一颗行星',[
'先让微粒旋成椭圆，给行星留出位置。',
'两边的星环都向右上方倾斜约 24°。',
'到第 10 秒，借着重拍切换两个世界。'],9.90,10.02,762,751,'09.90 s','10.03 s')
stacked(3,'TERRAIN','山和等高线来自同一组数',[
'先计算地形高度，把等高的位置描成线。',
'固定第 576 帧的机位，加入岩石和云雾。',
'看右侧的山脊，两张图的轮廓能重合。'],'wire','light',438,438,'576  /  CONTOUR','576  /  LIGHT')
def single(num,kind,t,y,title,rows):
    a=basecard();header(a,num,kind);a.alpha_composite(crop(t,y,744),(0,176));body(a,title,rows);write(a,num)
single(4,'SOUND',25.73,658,'先留一瞬安静，再让太阳升起',[
'配乐用 Python 合成，每分钟 120 拍。',
'第 22 秒前短暂收声，镜头切回海面。',
'再过两小节，最强的一拍落在日出上。'])
single(5,'RENDER',30.22,165,'把这颗星球带回你的工程',[
'安装后，在 Codex 输入 $film-forge。',
'用 Apple 芯片 Mac 预览《环潮》。',
'第一步可以只改浪高，保持机位不变。'])
