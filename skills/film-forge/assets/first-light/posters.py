"""Create two 4:5 covers, seven high resolution stills, plus a production contact sheet."""
from pathlib import Path
from PIL import Image,ImageDraw
import titles as g
from render import compile_engine
from lake_preview import image
out=Path('gallery')
def cover(im,code):
    a=g.panel()
    if code:
        g.letters(a,'FILM FORGE   /   CODEX SKILL',(1080,201),65,'avenir',g.G,12)
        g.letters(a,'用代码造一座山',(1080,433),229,'song',g.A,11,stroke=2)
        d=ImageDraw.Draw(a)
        for x in (145,1845):d.line((x,199,x+170,199),fill=g.G,width=4)
        im.alpha_composite(g.scrim(g.shadow(a),155,.64,494))
    else:
        g.letters(a,'山湖初醒',(1080,302),241,'song',g.A,39,stroke=1)
        g.letters(a,'First Light',(1080,552),151,'it',g.G,3)
        im.alpha_composite(g.scrim(g.shadow(a),132,.59,491))
    im.convert('RGB').save(out/('code-cover.jpg' if code else 'film-cover.jpg'),quality=97,subsampling=0)

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    compile_engine()
    g.W,g.H=2160,2700
    for name,t,mode in [('dawn',.74,0),('lake',25.24,0),('summit',3.91,2),('autumn',1.85,3),('cliff',15.38,0),('sunset',17.69,0),('stars',19.50,0)]:
        im=image(t,2160,3,mode)
        im.save(out/(name+'.jpg'),quality=96,subsampling=0)
        if name=='dawn':
            cover(im.convert('RGBA'),True)
            cover(im.convert('RGBA'),False)
    g.W,g.H=1080,1350
    tile=Image.new('RGB',(2160,1800))
    for j,t in enumerate([3.34,5.74,7.15,8.98,12.97,15.41,17.55,19.34,25.26]):
        panel=image(t,720,3,0)
        tile.paste(panel.crop((0,100,720,700)),(720*(j%3),600*(j//3)))
    tile.save(out/'progress.jpg',quality=96,subsampling=0)

    from cover import cover as vertical_cover
    vertical_cover()
