"""Paint stencils, pit panels and cloth, generated on demand."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from racecourse import TEAMS
import math,random
base=Path(__file__).resolve().parent/'plates'
base.mkdir(exist_ok=True)
def font(px, style='italic'):
    fname={'mono':'Mono-Regular','bold':'Sans-Bold','italic':'Sans-BoldItalic','reg':'Sans-Regular'}[style]
    for root in ('/usr/share/fonts/liberation/', '/usr/share/fonts/truetype/liberation2/', '/usr/share/fonts/truetype/liberation/'):
        path=Path(root+'Liberation'+fname+'.ttf')
        if path.exists():return ImageFont.truetype(str(path),int(px))
    return ImageFont.truetype({'mono':'consola','bold':'arialbd','reg':'arial','italic':'arialbi'}[style]+'.ttf',int(px))
def word(text,style='italic'):
    im=Image.new('L',(6600,608)); d=ImageDraw.Draw(im)
    d.text((3028,297),text,fill=255,font=font(400 if len(text)<20 else 220,style),anchor='mm')
    return im.crop(im.getbbox())
def save(im,n):
    im.save(base/(n+'.png'),optimize=True)
for i,(name,num) in enumerate(TEAMS):
    if not i:continue
    for tag,title in [('name',name),('team',' '.join(name)+'    /    R A C I N G'),('number',num),('spec',name[0]+'X '+num)]:
        save(word(title,'bold' if tag=='team' else 'italic'),name+tag)
    im=Image.new('L',(600,360));d=ImageDraw.Draw(im)
    if i==1:
        for x in (0,155,310):d.polygon([(x,336),(x+175,20),(x+291,20),(x+112,336)],fill=255)
    elif i==2:
        d.polygon([(8,340),(173,18),(290,18),(348,186),(435,18),(592,18),(428,340),(301,340),(249,165),(167,340)],fill=255)
    else:
        d.ellipse((125,10,475,360),fill=255)
        for k in range(5):d.rectangle((0,210+k*29,600,213+k*30),fill=0)
        for k in range(2):d.polygon([(21+k*475,55),(103+k*475,180),(21+k*475,306)],fill=255)
    save(im,name+'mark')
for name,title,accent,bg in [('gp','A U R O R A    G P','#FF4629','#0a1422'),('sprint','S P R I N T','#ffc026','#083995'),('laps','CIRCUITO   AURORA','#00ecbd','#002f35'),('grip','V E C T O R','#1b1c1d','#ef4826')]:
    im=Image.new('RGB',(3072,384),bg);d=ImageDraw.Draw(im)
    for x in [-178,-74,30,134,2465,2569,2673,2777,2881,2985]:
        d.polygon([(x,384),(x+257,0),(x+319,0),(x+62,384)],fill=accent)
    mask=word(title).resize((1792 if name!='sprint' else 1232,196),Image.Resampling.LANCZOS)
    im.paste('#fff6df',((im.width-mask.width)//2,94,(im.width+mask.width)//2,290),mask)
    save(im,name)
for name in ('50','100','150','200','DRS'):
    im=Image.new('RGB',(768,448),'#f8f2e9')
    mask=word(name,'bold').resize((644,312),Image.Resampling.LANCZOS)
    im.paste('#13131a',(62,65,706,377),mask)
    save(im,'board'+name)
print('Race markings complete')

# Branchlets rendered into small transparent spray masks for the distant
# foliage. Each crown in the scene is an arrangement of multiple sprays.
def woodland(seed):
    rng=random.Random(4792+seed)
    r=rng.uniform
    w,h=1536,1256
    im=Image.new('RGBA',(w,h))
    pen=ImageDraw.Draw(im)
    def at(x,y):return (x*w,y*h)
    def sprig(x,y,s):
        # branchlets divide with dense sprays on the sunlit upper surfaces
        for k in range(27):
            a=r(0,math.tau);b=math.sqrt(r(0,1))*s
            u=x+math.sin(a)*b;v=y+math.cos(a)*b*.74
            value=r(.284,.823)*(1.43 if v<y else .751)
            pen.line([at(x,y),at(u,v)],fill=(38,32,18,255),width=2)
            for _ in range(96):
                ang=r(0,math.tau);rad=r(0,1)**.683*s*.34
                cx,cy=at(u+rad*math.cos(ang),v+rad*math.sin(ang))
                g=max(.117,min(1.2,value*r(.618,1.246)*(1.314 if math.sin(ang)<0 else .881)))
                color=(int(24+103*g),int(32+111*g),int(19+49*g),255)
                l=r(2.26,8.14)
                pen.ellipse([cx-.91*l,cy-.667*l,cx+.91*l,cy+.667*l],fill=color)
    ends=[]
    def layer(x,y,a,s,n):
        u,v=x+math.sin(a)*s,y-math.cos(a)*s
        pen.line([at(x,y),at(u,v)],fill=(54,46,31,255),width=int(1+1.85**n))
        if n>0:
            for i in range(3):
                layer(u,v,a+(i-1)*r(.33,.827),s*r(.56,.739),n-1)
        else:ends.append((u,v,r(.048,.082)))
    layer(.50,.986,r(-.06,.06),.284,4)
    for u,v,rad in sorted(ends,key=lambda p:-p[1]):
        sprig(u,v,rad)
    im=im.crop(im.getbbox())
    save(im.resize((1024,1024),Image.Resampling.LANCZOS),'spray'+str(seed))
for seed in range(4):woodland(seed)
# Enlarged drafting annotation on the extended bench. Ruler graduations,
# line weights and the lane reference all share physical coordinates.
def measured():
    w,h=4096,3072
    im=Image.new('L',(w,h));d=ImageDraw.Draw(im)
    def px(x,y):return round(w*(.5+x/8)),round(h*(.5-y/6))
    def line(a,b,c,e,weight=5,ink=246):
        d.line((px(a,b),px(c,e)),fill=ink,width=weight)
    def label(x,y,txt,size):
        d.text(px(x,y),txt,font=font(size,'mono'),fill=243,anchor='mm')
    for side in (-1,1):
        def lat(y):return y*side
        for q in [-4.0,-2.,0.,2.]:
            line(q,lat(1.21),q+1.692,lat(1.21),5,162)
            line(q+1.783,lat(1.21),q+1.901,lat(1.21),6,197)
            line(q,lat(1.08),q,lat(1.722),5,222)
            for f in (-1,1):
                d.polygon([px(q,lat(1.418)),px(q+f*.203,lat(1.378)),px(q+f*.203,lat(1.458))],fill=242)
            line(q,lat(1.418),q+2,lat(1.418),4)
            a='2000' if q%4==0 else ('A–A' if side==1 else '1 : 10')
            label(q+.985,lat(1.601),a,91)
            for r in range(1,20):
                h0=1.239 if r%5 else 1.307
                if r%2 or r==10:line(q+r*.1,lat(1.208),q+r*.1,lat(h0),4,175)
        for k in range(-2,2):
            q=2*k+.713
            line(q-1.13,lat(.68),q+1.218,lat(.68),5,169)
            line(q,lat(.48),q,lat(.94),4,159)
            x0,y0=px(q,lat(.68))
            d.ellipse((x0-44,y0-44,x0+44,y0+44),outline=217,width=6)
            for z in (.344,.361):line(q-.58,lat(z),q+.236,lat(z),3,106)
            for j in range(4):
                line(q-.548+j*.183,lat(.481),q-.418+j*.183,lat(.684),9,207)
        for y0 in (1.806,1.851,2.626):line(-4,lat(y0),4,lat(y0),4,169)
        line(-3.4,lat(2.212),-1.573,lat(2.212),8)
        label(.428,lat(2.156),'VX–27    /    1 : 1',118)
        for j in range(-6,8):
            x1=j*.617
            line(x1,lat(2.384),x1+.251,lat(2.384),6,202)
    for j in range(25):
        q=-4+j/3
        line(q,0,q+.274,0,6,156)
    save(im,'datum')
measured()
