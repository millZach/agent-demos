# Kite | custom topology in sheet space. X character left, Y back, H down.
import numpy as np, cairo, pickle, math, os, sys
from math import sin,cos,tan,pi,sqrt,atan2,exp,radians as rad
from collections import defaultdict,Counter
from PIL import Image
os.chdir(os.path.dirname(os.path.abspath(__file__)))
V=lambda *args: np.array(args,dtype=float)
A=np.asarray
def unit(d): return d/max(np.linalg.norm(d),1e-9)
def sat(v): return min(1,max(0,v))
def mix(a,b,t):return a*(1-t)+b*t
def smooth(t):return sat(t)**2*(3-2*sat(t))
def ss(a,b,t):return smooth((t-a)/(b-a))
def blend(a,b,t):
 w=defaultdict(float)
 for src,f in [(a,1-t),(b,t)]:
  if isinstance(src,str):w[src]+=f
  else:
   for k,v in src.items():w[k]+=v*f
 return {k:v for k,v in w.items() if v>1e-5}
def sequence(t,*args):
 a,b=args[0]
 for c,d in args[1:]:
  if t<=c:return blend(a and b or b,d,ss(a,c,t))
  a,b=c,d
 return b
def bez(ps,t):
 p=A(ps)
 while len(p)>1:p=p[:-1]*(1-t)+p[1:]*t
 return p[0]
def arc(ps,n):return [bez(ps,t) for t in np.linspace(0,1,n)]
def signpow(x,p):return math.copysign(abs(x)**p,x)
def rgb(c): return tuple(bytes.fromhex(c)[i]/255 for i in range(3))
W=2048
surf=cairo.ImageSurface(cairo.FORMAT_RGB24,W,W)
ctx=cairo.Context(surf)
ctx.set_source_rgb(.15,.09,.12);ctx.paint()
pal={}
def swatch(c):
 if c not in pal:
  i=len(pal)
  x,y=i%128*16,i//128*16+1984
  assert y<2048
  ctx.save();ctx.identity_matrix();ctx.reset_clip()
  ctx.set_source_rgb(*rgb(c));ctx.rectangle(x,y,16,16);ctx.fill();ctx.restore()
  pal[c]=(x+8,y+8)
 return pal[c]
class Chart:
 def __init__(self,box,domain,color,pad=6):
  x,y,w,h=box; u,v,a,b=domain
  self.x=x; self.y=y;self.u=u;self.v=v;self.w=w;self.h=h
  self.s=w/(a-u);self.t=h/(b-v); self.pad=pad
  self.paint()
  self.color(color);ctx.paint()
 def __call__(self,u,v):return (self.x+(u-self.u)*self.s,self.y+(v-self.v)*self.t)
 def paint(self):
  ctx.identity_matrix();ctx.reset_clip()
  p=self.pad;ctx.rectangle(self.x-p,self.y-p,self.w+p*2,self.h+p*2);ctx.clip()
  ctx.translate(self.x,self.y);ctx.scale(self.s,self.t);ctx.translate(-self.u,-self.v)
  ctx.set_line_cap(cairo.LINE_CAP_ROUND);ctx.set_line_join(cairo.LINE_JOIN_ROUND)
 def color(self,c):
  if isinstance(c,str):ctx.set_source_rgb(*rgb(c))
  else:ctx.set_source(c)
 def gradient(self,xy,*colors):
  g=cairo.LinearGradient(*xy)
  for t,c in enumerate(colors):
   if isinstance(c,str):g.add_color_stop_rgb(t/(len(colors)-1),*rgb(c))
   else:g.add_color_stop_rgb(c[0],*rgb(c[1]))
  self.color(g);ctx.paint()
 def shape(self,c,*pts,lw=0):
  self.color(c);ctx.new_path()
  for i,p in enumerate(pts):
   if i==0:ctx.move_to(*p)
   elif len(p)==2:ctx.line_to(*p)
   elif len(p)==4:
    x,y=ctx.get_current_point();a,b,u,v=p;ctx.curve_to((x+2*a)/3,(y+2*b)/3,(u+2*a)/3,(v+2*b)/3,u,v)
   else:ctx.curve_to(*p)
  if lw:ctx.set_line_width(lw);ctx.stroke()
  else:ctx.close_path();ctx.fill()
 def line(self,c,w,*pts):self.shape(c,*pts,lw=w)
 def oval(self,c,x,y,w,h):
  ctx.save();ctx.translate(x,y);ctx.scale(w,h);ctx.arc(0,0,1,0,2*pi);self.color(c);ctx.fill();ctx.restore()
 def rect(self,c,x,y,w,h):self.color(c);ctx.rectangle(x,y,w,h);ctx.fill()
 def sym(self,fn,center=0):
  for s in [1,-1]:
   ctx.save();ctx.translate(center,0);ctx.scale(s,1);fn();ctx.restore()
INK='20141c';SKIN='fec49b';SK2='f9bc96';SK3='d18a68';SK4='a75b44';SUL='783f31'
OR='da6b33';OR2='f6914b';OR3='a33e17';OR4='7b3219';SEAM='652015'
TR='eddbc4';TR2='dfcbb3';TR3='ab937c';TR4='806953';TR5='584537'
HA='5c3847';HA2='482b3b';HA3='2c1926';HA4='764552';HA5='926071'
vertices=[]; faces=[]; weights=[]; widths=[]; uvs=[]; parts=[];bones={}
side=1
def bone(name,a,b,par=None):
 assert name not in bones,name
 bones[name]=(A(a),A(b),par);return name
def start(name,s=1):
 global part,side
 part=name;side=s
def vert(p,w,ink=0):
 q=V(*p);q[0]*=side;ink*={'Portrait':1.44,'Windblown hair':1.28,'Laces':1.37,'Hands and forearms':1.78,'Harness':1.93,'Cargo trousers':2.01,'Bellows pockets':1.92}.get(part,1.83)
 vertices.append(q);weights.append({w:1.} if isinstance(w,str) else w);widths.append(ink)
 return len(vertices)-1
def face(ids,tex,flip=False):
 if isinstance(tex,str):tex=[swatch(tex)]*len(ids)
 assert len(ids)==len(tex)
 if flip!=(side<0):
  # Align the triangulation across both finger webs, preserving the first corner.
  if part=='Hands and forearms' and len(ids)==4:
   ids=ids[:1]+ids[:0:-1];tex=tex[:1]+tex[:0:-1]
  else:ids=ids[::-1];tex=tex[::-1]
 if len(set(ids))!=len(ids):
  ii=[i for i in range(len(ids)) if ids[i-1]!=ids[i]];ids=[ids[i] for i in ii];tex=[tex[i] for i in ii]
 if len(ids)<3:return
 faces.append(ids);uvs.append(tex);parts.append(part)
def cap(r,col,bot=False,flip=False):face(list(r),col,bot!=flip)
def join(r,b,tex,wrap=True,flip=False):
 n=len(r)
 for j in range(n if wrap else n-1):
  k=(j+1)%n
  c=tex(j) if callable(tex) else tex
  face([r[j],b[j],b[k],r[k]],c,flip)
def grid(P,w,tex,ink=0,wrap=True,flip=False,caps=None,pointtip=False):
 rs=[]
 for i,row in enumerate(P):
  if pointtip and i==len(P)-1:
   rs.append([vert(np.mean(row,axis=0),w(i,0),.037)]*len(row))
  else:rs.append([vert(p,w(i,j) if callable(w) else w,ink(i,j) if callable(ink) else ink) for j,p in enumerate(row)])
  if i:
   def t(j):return tex(i-1,j)
   join(rs[i-1],rs[i],t if callable(tex) else tex,wrap,flip)
 if caps:
  cap(rs[0],caps[0],False,flip);cap(rs[-1],caps[-1],True,flip)
 return rs
def mapped(fn):
 return lambda i,j:[fn(i,j),fn(i+1,j),fn(i+1,j+1),fn(i,j+1)]
def ang(n):return np.arange(n)*2*pi/n-pi
def ring(c,rx,ry,n=16,ex=1,U=V(1,0,0),D=V(0,1,0)):
 return [A(c)+U*(rx*signpow(sin(a),ex))-D*(ry*signpow(cos(a),ex)) for a in (ang(n) if isinstance(n,int) else n)]
def ifcol(c,i,j):return c(i,j) if callable(c) else c
def loft(rows,n,w,col,ink=.65,capcols=None,ex=1,U=V(1,0,0),D=V(0,1,0),flip=False):
 P=[ring(row[:3],row[3],row[4],n,ex,U,D) for row in rows]
 return grid(P,w,col,ink,True,flip,capcols)
def ell(c,r,w,col,ink=0,n=10,m=6,U=V(1,0,0),D=V(0,1,0),H=V(0,0,1)):
 rows=[]
 for a in np.linspace(-pi/2+.2,pi/2-.2,m):
  rows.append(ring(c+H*r[2]*sin(a),r[0]*cos(a),r[1]*cos(a),n,1,U,D))
 return grid(rows,w,col,ink,True,False,(ifcol(col,0,0),ifcol(col,m-2,0)))
def tube(path,r,w,col,ink=0,n=6,guide=V(0,-1,0),caps=True):
 P=[]
 for i,p in enumerate(path):
  t=unit(A(path[min(i+1,len(path)-1)])-A(path[max(i-1,0)]))
  u=unit(np.cross(guide,t));d=np.cross(t,u)
  a=r if isinstance(r,(float,int)) else r[i]
  P.append(ring(A(p),a,a,n,1,u,d))
 return grid(P,w,col,ink,True,False,(ifcol(col,0,0),ifcol(col,len(P)-2,0)) if caps else None)
def sidebone(name,a,b,par):
 return bone(name+suf,A(a)*V(side,1,1),A(b)*V(side,1,1),par)
def sv(i):return vertices[i]*V(side,1,1)
def save():
 vv=A(vertices); normal=np.zeros(vv.shape)
 # Exterior polygons are clockwise in the right/down coordinate system.
 for f in faces:
  v=vv[f]
  norm=unit(np.cross(v[2]-v[0],v[1]-v[-1]))
  normal[f]+=norm
 norm=np.linalg.norm(normal,axis=1)
 out=vv+normal*(A(widths)/np.maximum(norm,.0001))[:,None]
 scene=defaultdict(lambda:[[],[],[],[],{}])
 cnt=Counter()
 for p,f,t in zip(parts,faces,uvs):
  for label,verts,ids,tex in [(p,vv,f,t),('Ink • Silhouette',out,f[::-1],None)]:
   if tex is None:
    if not any(widths[i]>0 for i in f):continue
    if p=='Jersey' and max(vv[f,2])<258 and min(vv[f,2])>140:continue
    if p=='Portrait' and (max(vv[f,2])<54 or (min(vv[f,1])>6 and max(vv[f,2])<82)):continue
    if p=='Windblown hair' and len(f)>4:continue
    if p=='Harness' and len(f)>4:continue
    if p in ('Rolled sleeves','Trail boots') and len(f)>4:continue
    if p=='Cargo trousers' and max(vv[f,2])<310:continue
   vs,fs,ts,ws,lut=scene[label];ns=[]
   for i in ids:
    if i not in lut:
     lut[i]=len(vs);vs.append(tuple(map(float,verts[i])));ws.append({k:float(v) for k,v in weights[i].items() if v>1e-6})
    ns.append(lut[i])
   fs.append(ns)
   if tex is not None:ts.extend((float(u/W),float(1-v/W)) for u,v in tex)
   cnt[label]+=len(f)-2
 print('Tris:',sum(cnt.values()),cnt,'verts',len(vv),'bones',len(bones),'swatches',len(pal))
 surf.write_to_png("kite.png")
 Image.open('kite.png').convert('RGB').save('kite.png')
 with open("kite.pkl","wb") as f:pickle.dump(({key:tuple(it[:4]) for key,it in scene.items()},{k:(list(map(float,a)),list(map(float,b)),p) for k,(a,b,p) in bones.items()}),f)
root=bone('Root',(0,0,752),(0,0,700))
hip=bone('Hips',(0,0,332),(0,0,285),root)
spine=bone('Spine',(0,0,285),(0,0,218),hip)
chest=bone('Chest',(0,0,218),(0,0,134),spine)
neck=bone('Neck',(0,0,134),(0,4,89),chest)
head=bone('Head',(0,4,89),(0,0,36),neck)
def torso_w(h):
 return sequence(h,(180,chest),(245,spine),(303,hip))

for file in ['portrait','hair','jacket','arms','trousers','boots','kit']:
 if os.path.exists(file+'.py'):exec(compile(open(file+'.py').read(),file+'.py','exec'))
save()
