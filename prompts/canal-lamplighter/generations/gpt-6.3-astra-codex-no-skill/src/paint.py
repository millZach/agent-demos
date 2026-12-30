# Vector paint for the portrait, copper locks, flame lens and fabrics
import cairo as cr, numpy as np, math, random
from PIL import Image
random.seed(18)
s=cr.ImageSurface(cr.FORMAT_ARGB32,2048,2048)
c=cr.Context(s)
def col(h):
    h=h.lstrip('#'); h=h+'ff' if len(h)==6 else h
    return tuple(int(h[k:k+2],16)/255. for k in range(0,len(h),2))
def setc(v):
    if type(v)==str: c.set_source_rgba(*col(v))
    else: c.set_source(v)
def grad(x,y,r,b,cs,rad=False):
    v=cr.RadialGradient(x,y,0,x,y,r) if rad else cr.LinearGradient(x,y,r,b)
    for p,h in cs:v.add_color_stop_rgba(p,*col(h))
    return v
def oval(x,y,w,h,v):
    c.save(); c.translate(x,y);c.scale(w,h);c.arc(0,0,1,0,math.tau);setc(v);c.fill();c.restore()
def rect(x,y,w,h,v):
    setc(v);c.rectangle(x,y,w,h);c.fill()
def path(*p):
    c.new_path()
    for z in p:
        if len(z)==2:c.line_to(*z)
        else:c.curve_to(*z)
def fill(v,*p):path(*p);setc(v);c.fill()
def line(v,w,*p):path(*p);c.set_line_width(w);setc(v);c.stroke()
def blush(x,y,w,h,v):
    c.save(); c.translate(x,y); c.scale(w,h);oval(0,0,1,1,grad(0,0,1,0,[(0,v),(1,v[:6]+'00')],True));c.restore()
rect(0,0,2048,2048,'ffffff')
# Portrait space follows the linework of the supplied expression.
c.save()
c.rectangle(0,0,1024,1024);c.clip()
c.translate(512,500);c.scale(3.4,3.4)
rect(-160,-160,320,340,grad(0,-146,0,157,[(0,'d78670'),(.25,'f5bda1'),(.46,'ffe4ce'),(.72,'ffdbc1'),(1,'ffd3b5')]))
for k in [-1,1]:
    c.save();c.scale(k,1)
    blush(77,35,49,29,'f48e785b')
    blush(57,-15,49,24,'ce634765')
    blush(56,0,47,31,'fff0df6b')
    blush(56,17,42,15,'fff6e0a8')
    for i in range(4):
        x=64+i*4;y=27+math.sin(i*1.5)*2
        line('f89b832d',.9,(x,y),(x-2.2,y+4.5))
    # taper of the brow and lid fold
    fill('682e21',(22,-37),(31,-50,53,-61,93,-44),(67,-50,40,-47,22,-37))
    fill('a65136',(25,-40),(37,-52,58,-56,86,-46),(59,-51,38,-46,25,-40))
    fill('bc7458',(24,-17),(35,-35,64,-34,84,-22),(59,-31,40,-32,24,-17))
    fill('b85f4c',(32,-13),(40,-27,64,-30,78,-20),(58,-26,41,-20,32,-13))
    fill('ffd4b5',(25,1),(38,-25,69,-32,94,-8),(87,4,88,16,69,20),(51,27,34,22,25,1))
    path((26,0),(32,-13,54,-28,78,-16),(88,-11,92,-10,94,-9),(88,9,79,21,64,22),(46,25,30,19,26,0))
    c.save();c.clip()
    rect(15,-34,90,65,grad(0,-22,0,23,[(0,'9c7968'),(.43,'d4bcae'),(.45,'f9ebdf'),(.72,'fffcf8'),(1,'fffffa')]))
    oval(56.6,1,17.65,21.35,'291d15')
    oval(56.6,1,16,19.85,grad(0,-19,0,20,[(0,'17120e'),(.4,'373616'),(.63,'656121'),(.86,'b8aa44'),(1,'efe083')]))
    fill('ddc65b',(44,14),(48,7,50,12,54,8),(61,4,63,13,69,12),(65,23,50,23,44,14))
    oval(56.7,1.4,7.5,10.1,'201b0d')
    oval(56.9,1.8,5.9,8.3,grad(0,-4,0,11,[(0,'100f09'),(1,'50491c')]))
    oval(48,-6.5,3.35,3.8,'fffef0');oval(50,-11.8,1.1,1.1,'fff7cb')
    oval(68,8.5,1.65,1.65,'fff9d4');oval(64,14,1.2,.9,'fff8df')
    line('fcf19dbb',1,(48,16),(52,19,59,20,62,17))
    c.restore()
    fill('321b14',(25,1),(34,-25,66,-33,90,-15),(95,-11,100,-11,103,-11),(92,-6),(89,6,82,13,78,15),(87,-3,82,-9,72,-14),(54,-25,33,-13,25,1))
    fill('120d0a',(28,-4),(48,-34,80,-20,92,-12),(98,-10),(91,-7),(86,6,83,8,80,11),(87,-4,82,-10,72,-15),(51,-25,34,-11,28,-4))
    fill('2c1711',(78,-17),(86,-16,92,-21,94,-23),(92,-17,89,-14,84,-13))
    fill('2c1711',(70,-21),(76,-20,81,-26,81,-28),(81,-22,80,-21,77,-18))
    fill('582c1c',(50,21),(60,24,74,19,78,15),(69,24,58,23,50,21))
    line('693224',.82,(73,19),(75.5,21.3))
    oval(34,14,2,.83,'fffdf9')
    c.restore()
blush(-2,50,11,10,'f4986c35')
fill('ed9c79',(-6,48),(-2,37),(-1,58))
fill('9e5340',(-4,49),(-2,46),(-1.8,57),(-3,56))
fill('fff9f0',(-2,36),(2,48),(-2,45))
blush(0,96,17,8,'f2aa8455')
fill('e99774',(-8,99),(8,99),(4,104,-4,105,-8,99))
fill('fff1df',(-8,93),(0,91,8,92,10,93),(5,95,-4,95,-8,93))
for k in [-1,1]:
    c.save();c.scale(k,1)
    fill('57342a',(1,87),(16,87,23,84,27,82),(29,81,30,83,27,84),(18,88,8,87.6,1,87.5))
    c.restore()
c.restore()
# Repeating anisotropic lock panels, shadow at each parting.
for j in range(8):
    x0=1024+(j%4)*256;y0=j//4*1024
    c.save();c.translate(x0,y0);c.rectangle(0,0,256,1024);c.clip()
    rows = ['79352a','b24f37','d67453','c15d42','b1543b','8f3d30','c06244','dc8260']
    if j==3:rows=['6e2c21','90402e','a74834','a34730','773326','703027','ac4934','ac4b38']
    if j==6:rows=['57231c','773324','8d3d2b','843a29','743023','692b21','9b4231','a34733']
    if j==5:rows=['b55a41','d8734c','cb6242','ae5137','9b4431','873b2c','c26343','d77a55']
    if j==7:rows=['6f2f24','a24732','b4583c','c06442','ab4e36','903726','b25238','cd6947']
    rect(0,0,256,1024,grad(0,0,0,1024,list(zip([0,.14,.32,.47,.6,.72,.87,1],rows))))
    rect(0,0,256,1024,grad(0,0,256,0,[(0,'371611cd'),(.06,'4f2017c0'),(.107,'68322795'),(.112,'6f302559'),(.28,'a4493220'),(.45,'ed936622'),(.62,'fe956619'),(.8,'782a1e19'),(.84,'652b2288'),(.97,'541a12ab'),(1,'371611cd')]))
    for a in range(18):
        x=random.uniform(17,239);y=random.uniform(-200,820)
        ht=random.uniform(120,540)
        fill(random.choice(['ffb28025','ffb28014','5b221b22','74231818']),(x,y),(x+3,y+ht*.3,x+2,y+ht*.7,x-3,y+ht),(x+5,y+ht*.3))
    for a in [18,221]:
        fill('4118138c',(a,0),(a+7,260,a-6,820,a+6,1024),(a-7,720,a+4,180,a,0))
    if j not in [3,5,6,7]:
        y=[373,405,326,350,260][j]
        blush(121,y,110,88,'ffaf7766')
        for start in [58,84,161]:
            w=random.randint(12,42);yt=y+random.randint(-24,22)
            fill(random.choice(['ffbc87b8','ffaf79ea','ffa879bb']),(start,yt-36),(start+w*.54,yt-14),(start+w*.53,yt-36),(start+w,yt-29),(start+w+3,yt+21),(start+w*.6,yt+8),(start+w*.65,yt+41),(start+3,yt+27))
    c.restore()
# Small panels used for the lantern, cloth, straps
for j,co in enumerate([['9d4a16','ffc049','fff5a8','ffa634','a1541b'],['623415','b37329','fff0a3','df9638','714115'],['19192f','2b2c4d','393c5b','30334f','201f38'],['6c2b22','9d3e34','cb5c4f','b5463c','812e27'],['321c18','5c3429','845440','6d4134','391e16'],['2c262e','403944','554a53','413841','29252e'],['bc6756','eea680','ffd9b8','f3ac8b','cd7857']]):
    c.save();c.translate(0,1030+j*141)
    rect(0,0,1024,139,grad(0,0,0,139,list(zip([0,.15,.46,.82,1],co))))
    if j==0:
        for t in [128,384,640,896]:
            blush(t,65,98,65,'fffde9ff')
            oval(t-27,48,15,7,'fff9ca')
    c.restore()
exec(open('clothpaint.py').read())
s.write_to_png('checks/paint.png')
