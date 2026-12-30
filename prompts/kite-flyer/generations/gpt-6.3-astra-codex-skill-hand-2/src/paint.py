from PIL import Image,ImageDraw,ImageColor,ImageFilter
from math import *
import numpy as np
import os, json
os.chdir('/path/to/kite')
patches={}
def rgb(c):
 if isinstance(c,str): return ImageColor.getrgb('#'+c.lstrip('#'))
 return tuple(int(v) for v in c)
class Tile:
 def __init__(self,key,w,h,c,box=None,f=2):
  self.w=w;self.h=h;self.f=f
  self.im=Image.new('RGB',(w*f,h*f),rgb(c));self.d=ImageDraw.Draw(self.im);patches[key]=self
  self.box=box or (0,0,w,h)
 def pt(self,p):
  a,b,c,d=self.box
  return ((p[0]-a)/(c-a)*self.im.width,(p[1]-b)/(d-b)*self.im.height)
 def poly(self,c,*p):
  self.d.polygon([self.pt(q) for q in p],fill=rgb(c))
 def line(self,c,w,*p):
  self.d.line([self.pt(q) for q in p],fill=rgb(c),width=max(1,round(w*self.f)),joint='curve')
 def oval(self,c,x,y,rx,ry):
  self.d.ellipse([self.pt((x-rx,y-ry)),self.pt((x+rx,y+ry))],fill=rgb(c))
 def stroke(self,c,w,*p):
  pts=curve(p); self.line(c,w,*pts)
 def blade(self,c,*pts):
  a=np.array(pts); cen=curve(a);dirs=np.gradient(cen[:,:2],axis=0); norm=dirs[:,::-1]*[1,-1]/np.maximum(np.linalg.norm(dirs,axis=1)[:,None],1e-6)
  side=norm*cen[:,2:]*.5
  self.poly(c,*list(cen[:,:2]+side),*list((cen[:,:2]-side)[::-1]))
 def grad(self,axis,*stops):
  positions=[q[0] for q in stops];cs=np.array([rgb(q[1]) for q in stops])
  vals=np.stack([np.interp(np.linspace(0,1,self.im.size[axis]),positions,a) for a in cs.T],-1)
  for i,col in enumerate(vals):
   self.d.line(((i,0),(i,self.im.height)) if axis==0 else ((0,i),(self.im.width,i)),fill=rgb(col))
 def save(self):return self.im.resize((self.w,self.h),Image.Resampling.LANCZOS)
def curve(p,n=9):
 p=np.array([p[0]]+list(p)+[p[-1]],float); a,b,c,d=[p[i:i+len(p)-3,None,:] for i in range(4)]
 t=np.arange(n)[None,:,None]/n
 pts=(b+.5*t*((c-a)+t*(2*a-5*b+4*c-d+t*(3*b-a-3*c+d))))
 return np.vstack([pts.reshape(-1,b.shape[-1]),p[-1]])
ink='1b1218';skin='fec59e'
t=Tile('face',864,528,skin,(-194,65,194,410))
t.grad(1,(0,'ce775a'),(.25,'e89471'),(.32,'f9bb91'),(.48,skin),(.57,'ffcba1'),(.71,'ffc29d'),(.84,'fec69e'),(.98,'ffc9a5'))
for s in [-1,1]:
 def pts(*p):return [(x*s,y,*r) for x,y,*r in p]
 t.poly('d88964',*pts((0,131),(91,124),(130,171),(119,294),(100,302),(92,282),(89,232),(67,203),(51,183),(9,164),(0,181)))
 t.poly('e39b75',*pts((10,235),(56,215),(90,227),(84,253),(72,241),(49,236),(19,247),(6,253)))
 t.blade('b87559',*pts((12,245,.2),(24,227,2),(61,223,1),(83,237,.1)))
 t.blade('df926b',*pts((24,255,0),(33,257,1.4),(50,257,.2)))
 t.blade('e4a37b',*pts((29,257,0),(36,260,.9),(45,260,.1)))
 t.blade('ffcfa6',*pts((18,268,0),(48,267,4),(65,266,0)))
 t.blade('a45a44',*pts((0,305,0),(s*1,308,4),(9,305,1),(12,300,0)))
t.poly('b76a53',(-13,306),(-9,302),(-2,303),(4,299),(10,300),(13,304),(0,318))
t.poly('da8967',(-12,306),(0,308),(0,318))
t.blade('4e261f',(-12,307,0),(-9,305.9,2.4),(-6,307,.4))
t.blade('4e261f',(5,307,.2),(7,305.7,2.4),(10,306,0))
t.blade('b77154',(0,260,.3),(1.1,280,1.4),(1.2,303,1),(0,315,.25))
t.blade('fff2ce',(-3,284,.1),(-3.5,294,2.3),(-2.7,298,.1))
t.blade('bc785c',(-15,351,0),(0,354,6),(15,351,0))
t.blade('fff1c3',(-11,350,0),(0,349.8,1.5),(11,350,0))
# Ear shell
t=Tile('ear',126,220,skin,(0,0,1,1))
t.grad(0,(0,'ce7658'),(.35,'eea679'),(.92,'ffca9c'))
t.blade('713a31',(.09,.83,.0),(.37,.33,.25),(.68,.17,.15),(.84,.48,0))
t.blade('c27f59',(.09,.76,.0),(.45,.34,.3),(.68,.22,.11),(.81,.4,0))
t.blade('ffcb9a',(.27,.68,.0),(.57,.34,.12),(.78,.48,.05))
t.blade('8d4939',(.11,.79,.0),(.51,.64,.28),(.43,.49,.17),(.56,.42,.0))
t.blade('eb9e76',(.15,.81,.0),(.48,.66,.22),(.37,.47,.10))
t.blade('603027',(.15,.82,.01),(.45,.63,.033),(.34,.46,.015))
t.blade('ffdaae',(.46,.76,.0),(.65,.63,.052),(.69,.52,.01))
# sclera and iris painted in undeformed lid coordinates
t=Tile('eyes',320,112,'fff6dd',(0,0,1,1),4)
t.grad(1,(0,'8c685a'),(.44,'d6beb0'),(.46,'faf2dd'),(.94,'fff7e9'))
x=.485
for c,r in [('20161a',.19),('4a2014',.161),('bc571a',.139),('ed8c22',.112)]:
 t.oval(c,x,.342,r,r*3.78)
t.poly('461909',(.32,.35),(.36,.035),(.52,-.1),(.637,.06),(.652,.33),(.60,.5),(.39,.5))
t.oval('150e11',x,.35,.078,.33)
t.blade('ffb83f',(.4,.68,0),(.48,.746,.068),(.579,.676,.0))
t.oval('fff3bc',.576,.414,.031,.112);t.oval('ffffff',.583,.39,.020,.073);t.oval('ffc04c',.39,.635,.017,.054)
# clumps from crown to tips
for j,stops in enumerate([['20151f','301a27','5a3442','6b4153','643b4d','311c2a'],['21141f','301b2a','492b3a','5a3346','543043','2d1724'],['180e1a','24131e','331b2b','402433','382031','20111c'],['291520','39202d','64384c','78465d','623748','351b2b']]):
 t=Tile('lock'+str(j),240,360,stops[0],(-1,0,1,1))
 a,b,c,d,e,f=stops
 t.grad(0,(0,a),(.16,b),(.21,b),(.23,c),(.30,d),(.535,e),(.62,c),(.7,c),(.71,f),(.87,b),(1,a))
 t.poly(b,(-1,0),(-.37,0),(-.44,.18),(-.32,.40),(-.15,.58),(-.34,.46),(-.24,.71),(-.01,1),(-1,1))
 t.blade('20131e',(-.46,.05,.0),(-.46,.33,.044),(-.23,.64,.025),(.02,.86,.00))
 t.poly(f,(.18,0),(.72,0),(.62,.98),(.24,1),(.37,.65),(.21,.69),(.35,.56),(.36,.25))
 t.blade(a,(.20,.025,.0),(.421,.293,.046),(.388,.535,.025),(.13,.93,0))
 t.blade(a,(-.4,.02,0),(-.16,.04,.28),(.23,.174,0))
 if j!=2:
  h=['895168','734256','','965870'][j]
  t.poly(h,(-.39,.24),(-.18,.35),(-.26,.28),(.10,.38),(-.05,.30),(.21,.408),(.24,.50),(.1,.436),(.12,.48),(-.05,.424),(.028,.552),(-.215,.436))
  t.blade(h,(-.27,.19,0),(-.195,.24,.047),(.008,.307,0))
  t.blade(h,(.15,.49,0),(.215,.55,.042),(.24,.59,0))
 t.blade(a,(.026,.65,0),(.17,.799,.019),(.07,.97,0))
t=Tile('neck',460,176,skin,(-180,0,180,1))
t.grad(1,(0,'7c402e'),(.21,'bf7557'),(.36,'f8b991'),(.55,skin),(.95,'ffd1a9'))
t.poly('bd7456',(-72,0),(72,0),(42,.35),(7,.62),(0,.64),(-7,.62),(-42,.35))
t.poly('683723',(-57,.02),(57,.02),(13,.435),(0,.45),(-13,.435))
for s in [-1,1]:
 t.poly('c47a5b',(54*s,.18),(11*s,.98),(6*s,.98),(21*s,.82))
 t.poly('b36b53',(38*s,.67),(33*s,.85),(62*s,.83),(40*s,.88))
 t.blade('824936',(71*s,.83,0),(31*s,.872,.015),(11*s,.94,0))
 t.blade('ffedbe',(71*s,.845,0),(32*s,.895,.02),(11*s,.955,0))
# BODYPAINT
def pack():
 size=2048;texture=Image.new('RGB',(size,size),(48,26,35));layout={}
 order=sorted(patches.items(),key=lambda x:-x[1].h)
 pad=8;sky=np.zeros(size,int)
 for key,t in order:
  w,h=t.w+pad*2,t.h+pad*2
  hs=np.lib.stride_tricks.sliding_window_view(sky,w).max(1)
  i=int(hs.argmin());j=int(hs[i]);sky[i:i+w]=j+h
  if j+h>size:raise ValueError((key,j+h))
  layout[key]=[i+pad,j+pad,t.w,t.h]
  a=np.pad(np.asarray(t.save()),[(pad,pad),(pad,pad),(0,0)],mode='edge')
  texture.paste(Image.fromarray(a),(i,j))
 print('cover',sky.max(),sky.mean()/size)
 json.dump(layout,open('src/slots.json','w'))
 texture.save('src/Sundown.png')
if __name__=='__main__':pack()
