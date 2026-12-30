import cairo, math, numpy as np
from PIL import Image,ImageDraw
from swatch import *
from math import *
A=Image.new('RGB',(2048,2048),'#a67040')
def rgb(c):
 if type(c)!=str:return c
 return tuple(v/255 for v in bytes.fromhex(colors.get(c,c)))
def put(c):
 if type(c) is cairo.LinearGradient or type(c) is cairo.RadialGradient:g.set_source(c)
 else:g.set_source_rgb(*rgb(c))
def grad(x,y,xx,yy,*stops):
 G=cairo.LinearGradient(x,y,xx,yy)
 for t,c in stops:G.add_color_stop_rgb(t,*rgb(c))
 return G
def tile(k,c,w=100,h=100,x0=0,y0=0):
 global g,buf,name
 name=k
 x,y,W,H=tiles[k]
 buf=cairo.ImageSurface(cairo.FORMAT_RGB24,W*2,H*2)
 g=cairo.Context(buf)
 g.translate(8,8);g.scale((W-8)*2/w,(H-8)*2/h);g.translate(-x0,-y0);g.set_line_join(1);g.set_line_cap(1)
 if c:put(c);g.paint()
def end():
 buf.flush();x,y,w,h=tiles[name]
 im=Image.frombytes("RGB",(w*2,h*2),buf.get_data(),"raw","BGRX").resize((w,h),Image.Resampling.LANCZOS)
 A.paste(im,(x,y))
def rect(c,x,y,w,h):
 put(c);g.rectangle(x,y,w,h);g.fill()
def line(c,r,*P):
 g.new_path();g.move_to(*P[0])
 for p in P[1:]:
  if len(p)==2:g.line_to(*p)
  else:g.curve_to(*p)
 put(c)
 if r:g.set_line_width(r);g.stroke()
 else:g.close_path();g.fill()
def p(c,*P):line(c,0,*P)
def dot(c,x,y,r,ry=None,a=0):
 g.save();g.translate(x,y);g.rotate(a);g.scale(r,ry or r);g.arc(0,0,1,0,2*pi);put(c);g.fill();g.restore()
def mirrors():
 for s in [1,-1]:
  g.save();g.scale(s,1);yield s;g.restore()
# Cheeks / eyebrow sockets / nose and the hollow under the lower lip
tile("face","skin",76*3.82,76*3.82,1722-38*3.82,248-31*3.82)
rect(grad(0,146,0,405,(0,'f3c09c'),(.34,'f6c7a2'),(.75,'f8c9a5'),(1,'skin')),1560,109,330,310)
for s in (1,-1):
 g.save();g.translate(1722,0);g.scale(s,1)
 p('d69972',(11,243),(18,235),(72,225),(84,232),(72,246),(30,256),(43,269),(17,262,12,253,19,248))
 p('a76f4c',(16,244),(21,238),(79,231),(65,240),(31,250),(22,257))
 p('be815c',(28,249),(17,256),(26,264),(38,267),(28,261,18,257,28,249))
 p('784c37',(16,254),(24,246,26,244,43,239),(30,241,20,246,16,254))
 p('b37755',(52,261),(72,259),(77,255),(72,260))
 p('c48d6b',(12,247),(9,241),(15,231),(13,240))
 p('d99872',(94,185),(106,180),(105,211),(101,239),(99,210))
 g.restore()
p('d59871',(1716,259),(1714,279,1707,303,1707,312),(1711,318),(1721,326),(1717,313))
p('aa714f',(1708,313),(1717,309),(1721,326))
p('633724',(1717,258),(1718,255,1718,266,1718,278),(1717.7,308),(1721,319),(1720,325),(1719,320),(1716,310))
p('ffe3bb',(1720,270),(1721,307),(1719,310))
p('442419',(1709,315),(1713,315,1717,318,1717,321))
p('58331e',(1729,320),(1731,316,1735,315,1737,318),(1734,316,1732,319,1729,320))
p('b37b59',(1710,363),(1736,363),(1732,369,1717,371,1710,363))
p('89513b',(1710,363),(1735,363),(1715,365))
end()
# eyes
tile('iris','32282a')
dot('1e2224',50,50,50);dot(grad(0,-1,0,1,(0,'182027'),(.46,'3f5465'),(.47,'829db4'),(1,'b3c4d0')),50,50,44)
dot('21252c',50,42,23,28);dot('4e606e',50,66,12,6)
dot('cbd6da',73,44,7);dot('fbfcf4',76,41,4);dot('e9edee',24,70,3)
p('ccd5d9',(24,78),(47,92),(67,82),(51,87));end()
tile('ear','skin')
p('ebaf89',(0,52),(15,6,59,-15,83,18),(90,39,86,60,54,72),(28,88),(6,94))
p('7a4933',(6,51),(14,14,41,0,61,10),(78,15,86,32,76,49),(71,21,47,13,25,31))
p('c98c64',(10,49),(22,19,41,11,56,14),(65,23),(48,20),(52,29),(31,25))
p('80503a',(3,68),(19,63,16,43,8,39),(28,30,42,28,52,36),(67,54,52,64,26,73),(14,76),(0,84))
p('bb805f',(4,66),(29,61,17,44,15,39),(34,30,43,32,49,39),(56,50,49,63,28,71),(14,73),(3,80))
p('f6c7a2',(16,39),(36,29,53,38,55,50),(50,39,37,38,34,48),(28,56,37,62,41,63),(5,77),(6,65),(18,63,22,46,16,39))
p('73442d',(2,79),(14,70),(32,69),(57,59),(44,67),(21,71))
end()
tile('lens','glass')
rect(grad(10,10,70,100,(0,'2c2a2b'),(.42,'39383a'),(1,'48474c')),-10,-10,120,120)
dot('757577',33,19,18,11,-.2)
dot('646464',73,84,9,1.2,-.45)
end()
# Hair lock strip. ink along the swept edge, a hard shadow and tapered brushwork.
tile('hair','hair',100,200)
rect(grad(0,0,0,200,(0,'b9a184'),(.25,'e3cbae'),(.6,'e5ccad'),(1,'d8bc9f')),-5,-8,110,218)
p('hmid',(-12,-10),(49,-8),(20,36,15,99,23,126),(32,160,33,181,65,208),(-10,210))
p('root',(-6,2),(27,-6),(7,36,9,74,9,96),(12,140,16,170,37,210),(-7,203))
p('root2',(7,-7),(1,109),(5,169),(-3,207),(-7,-7))
p('e9d1b0',(38,25),(47,8),(66,18,73,62,73,111),(67,93),(74,158),(60,119,52,69,54,43),(49,70))
p('f3debe',(34,28),(49,6),(43,36),(40,52))
p('b49a7f',(84,62),(104,116),(103,207),(81,206),(102,173,95,129,84,62))
p('96795f',(18,90),(26,150,48,155,55,193),(41,160,19,135,18,90))
end()
tile('under','root',360,100)
rect(grad(0,20,0,95,(0,'6e5d4b'),(.54,'958169'),(1,'b2997e')),-5,-5,375,120)
for i in range(0,365,7):
 o=1 if i<180 else -1
 y=55+7*sin(i*5)
 p('796553',(i-7*o,y-11),(i+o*4,y+6),(i+o*2,y))
 p('a28e74',(i-5*o,y+12),(i+o*2,y+25),(i+o*1,y+19))
end()
tile('neck','skin',100,75,-50,101)
p('b4805e',(-31,85),(31,85),(19,106),(5,126),(3,127,0,128,-4,127),(-19,106))

for s in mirrors():
 p('c28b66',(16,118),(7,147),(11,149),(3,151))
 p('b07a58',(14,125),(8,144),(9,147),(33,144),(32,148),(9,148),(3,151))
 p('77452f',(4,151),(8,147),(24,145),(9,148))
 p('b68060',(0,157),(3,171),(0,173))
p('a86f52',(-4,126),(0,132),(2,131),(.4,134),(-1,133))
end()
tile('stud','metal')
dot('78502c',50,50,49)
dot(grad(0,-.83,.35,1,(0,'fff1a6'),(.32,'e5b563'),(.85,'b6863f'),(1,'966635')),50,47,46)
dot('fbe4a7',40,28,20,14,-.6);dot('fff5cd',36,26,8,6)
p('ffdb82',(53,90),(80,81),(94,52),(90,76));end()
exec(open('cloth.py').read())
# The glass stipple, flat skin and cloth share a single sRGB sheet.
for k,f in [('hand','hand.png'),('arm','fore.png')]:
 x,y,w,h=tiles[k];A.paste(Image.open(f).convert('RGB').resize((w-8,h-8),Image.Resampling.LANCZOS),(x+4,y+4))
 for i in range(4):
  for x0,y0,x1,y1,a,b in [(x+4,y+4,x+w-4,y+5,0,-1-i),(x+4,y+h-5,x+w-4,y+h-4,0,1+i),(x+4,y,x+5,y+h,-1-i,0),(x+w-5,y,x+w-4,y+h,1+i,0)]:
   A.paste(A.crop((x0,y0,x1,y1)),(x0+a,y0+b))
# Softly taper the flexor-side shadow down both forearms to the wrist.
patch=A.crop((516,4,764,252))
tile("arm","skin",100,100)
base=np.zeros((496,496,4),dtype='u1')
base[:,:,0:3]=np.array(patch.resize((496,496)))[:,:,::-1]
img=cairo.ImageSurface.create_for_data(base,cairo.FORMAT_RGB24,496,496)
g.save();g.identity_matrix();g.set_source_surface(img,8,8);g.paint();g.restore()
p("d1936a",(-4,37),(13,37),(19,48,13,56,13.5,64),(14,69,9,82,6,86),(7,82),(1,89),(-5,91))
p("c58b66",(-4,31),(18,32),(18,36,15,42,12,49),(14,43),(8,55,14,61,6,70),(5,74),(3,79),(-5,90))
p("c58b66",(104,31),(88,34),(89,40,93,48,91,57),(91,65,96,74,96,79),(96,74),(100,89),(104,88))
p("dc9d73",(93,43),(89,60),(88,52))
p("df9e76",(20,34),(22,38),(18,42),(20,39))
end()
# shadows of the thumb and hypothenar pad, wrist tendons and articulation marks
handlayer=A.crop((4,4,508,508))
# Shade the thumb pad to the value sampled from the sheet while keeping the nail and wrist colour.
C=np.array(handlayer).astype('f')
q=C[:,:,0]
C-=np.clip(np.minimum((q-180)/24,(245-q)/33),0,1)[:,:,None]*np.array([13,12,11])
handlayer=Image.fromarray(C.astype('uint8'))
tile("hand","skin",1024,1024)
base=np.zeros((1008,1008,4),dtype='u1')
base[:,:,0:3]=np.array(handlayer.resize((1008,1008)))[:,:,::-1]
img=cairo.ImageSurface.create_for_data(base,cairo.FORMAT_RGB24,1008,1008)
g.save();g.identity_matrix();g.set_source_surface(img,8,8);g.paint();g.restore()
p("d69670",(810,760),(773,778,725,811,712,862),(712,816),(681,786),(730,807),(749,782))
p("b67d5a",(809,765),(780,782,731,810,717,853),(722,799,774,775,809,765))
p("d69977",(824,740),(759,750,675,761,654,792),(720,786),(702,778),(766,759),(802,758))
p("bd8364",(750,786),(717,825,711,872,728,914),(709,884,704,836,750,786))

p("d79671",(816,713),(843,701,847,683,847,656),(860,684),(838,700))
p("d99a76",(751,901),(782,943),(776,940))

for x,y in [(325,304),(401,317),(260,303),(174,324)]:
 p('df9e77',(x-8,y+8),(x-4,y-3),(x+8,y-5),(x+2,y+2),(x+1,y+8))
end()
d=ImageDraw.Draw(A)
for i,(k,c) in enumerate(colors.items()):
 x=512+(i%15)*32;y=1794+(i//15)*32
 d.rectangle((x,y,x+31,y+31),'#'+c)
A.save('pigments.png',compress_level=3)
