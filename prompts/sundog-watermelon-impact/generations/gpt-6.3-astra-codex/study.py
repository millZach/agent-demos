"""A color and composition study drawn here, before layout in Blender."""
from PIL import Image,ImageDraw,ImageFilter
import numpy as np,random,math
rng=random.Random(803)
rand=rng.uniform
w,h=864,1080
yy,xx=np.mgrid[:h,:w]
g=np.exp(-((xx-112)**2+(yy-333)**2)/(345**2))
a=np.clip(yy/493,0,1)
pixels=(1-a[...,None])*[53,110,132]+a[...,None]*[251,216,176]+g[...,None]*[107,77,36]
img=Image.fromarray(np.uint8(np.clip(pixels,0,255)))
d=ImageDraw.Draw(img)
d.ellipse((76,292,157,373),'#fffbd8')
for k,clr in enumerate(['#ba9380','#a3765e','#77503f','#bd8052','#e7ae70']):
    line=[(0,h)]
    for x in range(0,w+16,16):
        z=419+66*k+math.sin(x/123+k)*50+math.sin(x/46)*31+rand(-16,16)
        if k==0 and 470<x<751: z-=124
        line.append((x,z))
    d.polygon(line+[(w,h)],clr)
for i in range(750):
    x,y=rand(0,w),rand(710,h)
    d.ellipse((x,y,x+rand(4,51),y+rand(1,13)),rng.choice(['#af7450','#e9bb86','#926854','#f7c184']))
img=img.filter(ImageFilter.GaussianBlur(15))
d=ImageDraw.Draw(img,'RGBA')
d.polygon([(332,657),(417,700),(410,h),(322,h)],'#986242')
d.polygon([(417,700),(515,674),(526,h),(410,h)],'#492a21')
for i in range(120):
    x=rand(326,511); y=rand(705,1100); off=4 if x>417 else -4
    d.line([(x,y),(x+off,y+rand(13,151))],rng.choice(['#f9b45f58','#210c0685','#1809076f']),rng.randint(1,4))
for i in range(155):
    x,y=376+rand(-330,410),492+rand(-315,180); r=rand(1,7)
    d.ellipse((x-r,y-r,x+r,y+r),rng.choice(['#ffded0ae','#fffad1d0','#ec4c27aa']))
d.ellipse((182,358,637,724),'#213815')
for j in range(-3,4):
    d.arc((182+abs(j)*26,358,637-abs(j)*26,722),0,180,'#6b8422',14)
d.polygon([(175,589),(256,528),(263,585),(416,546),(461,595),(568,513),(694,540),(718,315),(190,303)],'#f16738')
for k in range(220):
    a=rand(-3.6,0.38); b=math.sqrt(rand(.01,1))
    x=432+271*math.cos(a)*b; y=537+192*math.sin(a)*b; r=rand(5,54)
    d.polygon([(x+rand(-r,r),y+rand(-r,r)) for _ in range(5)],rng.choice(['#de1e17','#ff6e43','#b7100b','#f82c23','#d01b11']))
for k in range(36):
    a=rand(-3.82,.46); r=rand(86,367)
    x=420+r*math.cos(a); y=553+r*math.sin(a)
    x1=420+(r+113)*math.cos(a+.07); y1=553+(r+113)*math.sin(a+.07)
    d.polygon([(x,y),(x1,y1),(x1+5,y1),(x+rand(16,62),y+19)],rng.choice(['#ec33188e','#ff58346a','#ffe06166']))
for x,y,a,t in [(125,297,-.6,92),(301,175,.46,94),(610,276,.86,87),(704,456,2.16,111),(600,653,-1.14,67),(154,575,.96,53),(517,356,-2.5,59)]:
    for j,color in enumerate(['#33491c','#b7ce70','#fff5b6','#f83d2a','#bb140b']):
        shape=[(-1,0),(-.9,-.37),(0,-.68),(.54,-.49),(1,0),(.2,.17)]
        def p(u,v):
            v+=j*.134
            return (x+t*(u*math.cos(a)-v*math.sin(a)),y+t*(v*math.cos(a)+u*math.sin(a)))
        d.polygon([p(u,v) for u,v in shape],color)
for k in range(610):
    a=rand(-3.85,.53); r=rand(133,457)
    x=402+r*math.cos(a); y=560+r*math.sin(a); b=rand(.4,5.6)
    d.ellipse((x-b,y-b,x+b,y+b),rng.choice(['#ff5625a6','#f83d1de9','#ffe8bcda','#ff7f35a3']))
    if k%7==0: d.line([(x,y),(x+2*b*math.cos(a),y+2*b*math.sin(a))],'#291009',3)
img.save("impact-study.png")

