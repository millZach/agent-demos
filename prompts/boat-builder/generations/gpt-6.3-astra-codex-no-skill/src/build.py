import os,sys,math,random,time,pickle
from math import sin,cos,tan,pi,sqrt,atan2,exp,radians
import numpy as np
from imops import cv2
from scipy.interpolate import CubicSpline, PchipInterpolator
from collections import Counter,defaultdict
cv2.setNumThreads(2)
np.random.seed(1052); random.seed(759)
rand=random.uniform
def a(*v):return np.array(v,float)
def vec(x):return np.asarray(x,float)
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),.0000001)
def cross(x,y):return np.cross(x,y)
def mix(x,y,k):return x*(1-k)+y*k
def sat(x):return np.clip(x,0,1)
def sm(x):
 t=sat(x);return t*t*(3-2*t)
def ss(lo,hi,x):return sm((x-lo)/(hi-lo))
def ga(x,c,s):return np.exp(-((x-c)/s)**2)
def ease(x,m,w):return ss(m-w,m+w,x)
def interp(x,pts):return np.interp(x,*zip(*pts))
def interp3(pts,n):return CubicSpline(np.arange(len(pts)),pts)(np.linspace(0,len(pts)-1,n))
def rot(x):return np.array([[cos(x),-sin(x)],[sin(x),cos(x)]])
def weights(*pairs):
 d=defaultdict(float)
 for w,k in pairs:
  if type(w)==str:w={w:1}
  for u,v in w.items():d[u]+=k*v
 return {u:v for u,v in d.items() if v>1e-6}
def bw(b1,b2,t):return weights((b1,1-t),(b2,t))
def chain(x,points):
 if x<=points[0][0]:return points[0][1]
 for (x1,b1),(x2,b2) in zip(points,points[1:]):
  if x<x2:return bw(b1,b2,(x-x1)/(x2-x1))
 return points[-1][1]
def side(s):return '.L' if s>0 else '.R'
groups=[];verts=[];faces=[];uvs=[];skin=[];bones={};pages={};names={}; mats=[];counts=Counter()
def bone(name,start,end,parent=None):
 assert name not in bones,name
 bones[name]=(list(start),list(end),parent);return name
def newv(p,w):
 if type(w)==str:w={w:1}
 if callable(w):w=w(*p)
 if type(w)==str:w={w:1}
 w=sorted(((n,v) for n,v in w.items() if v>0.00001),key=lambda p:-p[1])[:4]
 total=sum(v for n,v in w)
 assert total>0
 skin.append([(n,v/total) for n,v in w]);verts.append(list(p));return len(verts)-1
def face(inds,uv,tex,flip=False):
 inds=list(inds);uv=list(uv)
 for i in range(len(inds)-1,-1,-1):
  if inds[i]==inds[i-1]:inds.pop(i);uv.pop(i)
 if len(inds)<3:return
 if flip:inds.reverse();uv.reverse()
 groups.append(group);faces.append(inds);uvs.append((tex,uv));counts[group]+=len(inds)-2
ref=cv2.imread('reference.png')[:,:,::-1].copy()
def photo(x,d):
 x,d=np.broadcast_arrays(x,d);return cv2.remap(ref,x.astype(np.float32),d.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
def noise(u,scale=1):
 h,w=u.shape[:2];return cv2.resize(np.random.randn(max(2,round(h/scale)),max(2,round(w/scale))).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)
def lay(c,t,k):return mix(c,np.asarray(t),np.asarray(k)[...,None])
def tone(c,k):return c*np.asarray(k)[...,None]
def add(c,k):return c+np.asarray(k)[...,None]
def page(name,col,mat='canvas',detail=1):
 col=np.clip(col,1,255).astype(np.uint8)
 pages[name]=(col,mat,detail)
 return name
def coords(w,h):return np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h))
def grain(u):return noise(u,1)+noise(u,3)*.6+noise(u,9)*.45+noise(u,28)*.35
def swatch(name,rgb,mat='canvas',mode='',size=(32,60),detail=1):
 u,v=coords(*size);t=noise(u,1)*2+grain(u)*3
 if mode=='hair':
  phase=rand(0,pi*2)
  flow=u+.011*np.sin(13*v+phase+6*np.sin(2*pi*u))+.007*np.sin(24*v+phase+19*u)+.006*np.sin(8*v+33*u)
  dry=np.cos(50*flow+2*np.sin(32*flow))
  small=np.interp((flow%1)*202,np.arange(203),np.random.uniform(-14,13,203))
  t=t*.47+small+8*np.sin(114*flow)+6*np.cos(231*flow)+4.6*np.sin(399*flow)+11*dry+11*np.sin(29*flow+5*v)+8*np.sin(13*flow-11*v)
  t+=17*ss(.81,.94,np.sin(158*flow+5*np.sin(8*flow)))*(.5+.5*np.sin(v*33+u*9))-6
 if mode=='wood':t+=np.sin(u*83+noise(u,25)*3)*7+7*np.sin(u*46+v*5)+3*np.sin((u+v*.02)*165)
 if mode=='sew':
  q=np.minimum(u,1-u)
  t+=-22*ga(q,0,.045)+16*ga(q,.09,.034)+ga(q,.112,.011)*(42*ss(-.3,.1,np.cos(v*44*pi))-10)+8*noise(u,13)
 if mode=='skin':t=grain(u)*3-10*np.cos(2*pi*u)
 if mode=='crease':t=grain(u)*1.5+18*(np.sin(u*2*pi))
 if mode=='nail':t=grain(u)*1.3+10*np.sin(u*pi)+ss(.77,.93,v)*22+ga(v,.1,.13)*8-11*ga(v,0,.075)
 return page(name,add(vec(rgb)+np.zeros(u.shape+(3,)),t),mat,detail)
# General strip, square-patch and loft construction. X right, Y aft, D down.
def grid(g,b,tex=None,closed=True,cap=False,flip=False,uv=None,paint=None,size=None,mat='canvas',detail=1,ids=None):
 g=vec(g);h,w=g.shape[:2];n=w+int(closed)
 if ids is None:ids=np.full((h,w),-1)
 for j in range(h):
  for i in range(w):
   if ids[j,i]<0:ids[j,i]=newv(g[j,i],(b[j][i] if type(b[j])==list else b[j]) if type(b)==list else b)
 if uv is None:
  du=np.mean(np.linalg.norm(np.diff(np.concatenate([g,g[:,:1]],1) if closed else g,axis=1),axis=-1),axis=0)
  dv=np.mean(np.linalg.norm(np.diff(g,axis=0),axis=-1),axis=1)
  u=np.r_[0,np.cumsum(du+.0001)];v=np.r_[0,np.cumsum(dv+.0001)]
  uv=np.stack(np.meshgrid(u/u[-1],v/v[-1]),-1)
 if paint:
  tex=group+str(len(pages));U,V=coords(*size)
  I=np.interp(U[0],uv[0,:,0],np.arange(n));J=np.interp(V[:,0],uv[:,0,1],np.arange(h))
  ii,jj=np.meshgrid(I,J);i=np.minimum(n-2,ii.astype(int));j=np.minimum(h-2,jj.astype(int))
  def sample(q):
   a=(ii-i)[...,None];z=(jj-j)[...,None]
   return mix(mix(q[j,i%w],q[j,(i+1)%w],a),mix(q[j+1,i%w],q[j+1,(i+1)%w],a),z)
  x,y,d=sample(g).transpose(2,0,1)
  texture=paint(x,y,d,U,V,ii/(n-1),jj/(h-1))
  page(tex,texture,mat,detail)
 for j in range(h-1):
  for i in range(n-1):
   ij=[(j,i),(j+1,i),(j+1,i+1),(j,i+1)]
   face([ids[l,k%w] for l,k in ij],[uv[l,k] for l,k in ij],tex,flip)
 if cap:
  for k in [0,-1]:
   if cap=='top' and k==-1 or cap=='base' and k==0:continue
   face(ids[k],[(.5+.42*cos(i*2*pi/w),.5+.42*sin(i*2*pi/w)) for i in range(w)],tex,flip!=(k==-1))
 return ids
def sweep(points,r,b,tex,n=7,up=(1,0,0),cap=True,ratio=1,twist=0,distort=None,**kwargs):
 p=vec(points);m=len(p);r=np.broadcast_to(r,(m,));ratio=np.broadcast_to(ratio,(m,));twist=np.broadcast_to(twist,(m,))
 T=unit(np.gradient(p,axis=0));U=[];o=vec(up)
 for t in T:
  if abs(t@o)>.975:o=a(0,0,1) if abs(t[2])<.95 else a(0,1,0)
  o=unit(o-t*(t@o));U.append(o)
 U=vec(U);W=cross(T,U)
 th=np.arange(n)*2*pi/n-pi
 c,s=np.cos(th[None,:]+twist[:,None]),np.sin(th[None,:]+twist[:,None])
 if distort:c,s=distort(c,s,th)
 g=p[:,None,:]+r[:,None,None]*(s[...,None]*U[:,None,:]-c[...,None]*W[:,None,:]*ratio[:,None,None])
 grid(g,b,tex,cap=cap,**kwargs);return g
def line(points,r,b,tex,n=5,steps=None,**kwargs):
 p=points
 if steps:
  p=interp3(p,steps)
  if np.ndim(r):r=np.interp(np.linspace(0,1,steps),np.linspace(0,1,len(r)),r)
 return sweep(p,r,b,tex,n,**kwargs)
def ball(center,r,b,tex,n=10,m=6,R=None,**kwargs):
 t=np.linspace(-pi*.484,pi*.484,m+1)[:,None];u=np.arange(n)[None,:]*2*pi/n-pi
 g=np.stack(np.broadcast_arrays(np.sin(u)*np.cos(t),-np.cos(u)*np.cos(t),np.sin(t)),-1)*vec(r)
 if R is not None:g=g@vec(R).T
 g=g+center;grid(g,b,tex,cap=True,**kwargs);return g
def loft(rows,n,b,tex=None,fn=None,expo=1,cap=True,start=-pi,sweep=2*pi,closed=True,**kwargs):
 d,x,y,w,r=vec(rows).T[:,:,None]
 th=np.linspace(start,start+sweep,n,endpoint=not closed)[None,:]
 def power(s):return np.sign(s)*np.abs(s)**expo
 X=x+w*power(np.sin(th));Y=y-r*power(np.cos(th));D=d+X*0
 if fn:X,Y,D=fn(X,Y,D,th,d)
 G=np.stack([X,Y,D],-1)
 grid(G,b,tex,closed,cap=cap,**kwargs);return G
def axisrot(axis,ang):
 v=unit(vec(axis));x,y,z=v;return np.eye(3)*cos(ang)+np.outer(v,v)*(1-cos(ang))+np.array([[0,-z,y],[z,0,-x],[-y,x,0]])*sin(ang)
def box(c,r,b,tex,bev=.5,R=None,**kwargs):
 x,y,z=r;k=min(bev,min(r)*.85)
 g=[]
 for d,f in [(-z,k),(-z+k,0),(z-k,0),(z,k)]:
  X,Y=x-f,y-f;l=max(.05,k-f*.8)
  g.append([(-X+l,Y,d),(-X,Y-l,d),(-X,-Y+l,d),(-X+l,-Y,d),(X-l,-Y,d),(X,-Y+l,d),(X,Y-l,d),(X-l,Y,d)])
 G=vec(g)
 if R is not None:G=G@vec(R).T
 G+=c;grid(G,b,tex,cap=True,**kwargs);return G
def save():
 usedv=sorted({i for f in faces for i in f}); remap={i:j for j,i in enumerate(usedv)}
 verts[:]=[verts[i] for i in usedv];skin[:]=[skin[i] for i in usedv];faces[:]=[[remap[i] for i in f] for f in faces]
 for name,(p,e,parent) in bones.items():assert not parent or parent in bones,(name,parent)
 for s in skin:
  for name,w in s:assert name in bones,name
 print('Counts',dict(counts),'total',sum(counts.values()),len(verts),'v',len(bones),'bones')
 used=set(tex for tex,uv in uvs)
 rects=[(pages[t][0].shape[1],pages[t][0].shape[0],t) for t in used]
 print(len(used),'regions',sum(w*h for w,h,t in rects))
 def pack(f,width,pad=5):
  coords={};heights=np.zeros(width,dtype=int)
  for w,h,t in sorted(rects,key=lambda k:(-max(k[:2]),-min(k[:2]),k[2])):
   w,h=max(5,int(w*f)),max(5,int(h*f))
   # skyline
   A=cv2.dilate(heights[None,:].astype(np.float32),np.ones((1,w+pad*2),np.uint8),anchor=(0,0))[0,:width-w-pad*2+1]
   x=np.argmin(A);y=int(A[x])
   heights[x:x+w+pad*2]=y+h+2*pad;coords[t]=(x+pad,y+pad,w,h)
  return coords,max(heights)
 W=2048
 f=1
 while True:
  rec,H=pack(f,W)
  if H<=W:break
  f*=.97
 print('atlas density',round(f,3),H,flush=True)
 atlas=np.zeros((W,W,3),np.uint8);normal=atlas.copy();normal[:]=[128,128,255];pbr=atlas.copy()
 for t,(x,y,w,h) in rec.items():
  img,mat,det=pages[t];img=cv2.resize(img,(w,h),interpolation=cv2.INTER_AREA)
  shade=cv2.cvtColor(img,cv2.COLOR_RGB2GRAY).astype(np.float32)
  fine=shade-cv2.GaussianBlur(shade,(0,0),1.7)
  dx=cv2.Sobel(fine,-1,1,0)*(-.0038*det)
  dy=cv2.Sobel(fine,-1,0,1)*(.0038*det)
  N=unit(np.stack([dx,dy,np.ones_like(dx)],-1))
  rough,metal={'canvas':(193,0),'skin':(172,0),'hair':(179,0),'eye':(67,0),'lip':(122,0),'brass':(115,190),'iron':(117,210),'hide':(162,0),'sole':(205,0),'nail':(105,0),'wood':(154,0)}[mat]
  P=np.empty_like(img);P[:,:,0]=255;P[:,:,1]=np.clip(rough-.62*fine+noise(fine,4)*3,20,255);P[:,:,2]=metal
  for dest,col in [(atlas,img),(normal,np.uint8((N*.5+.5)*255+.5)),(pbr,P)]:
   dest[y-5:y+h+5,x-5:x+w+5]=np.pad(col,((5,5),(5,5),(0,0)),mode='edge')
 for k,img in [('Albedo',atlas),('Grain',normal),('Finish',pbr)]:
  cv2.imwrite('work/'+k+'.png',img[:,:,::-1])
 uv=[]
 for t,p in uvs:
  x,y,w,h=rec[t]
  uv.extend([((x+.5+i*(w-1))/W,1-(y+.5+j*(h-1))/W) for i,j in p])
 with open("work/unique.dat","wb") as f:pickle.dump([t[-1].isdigit() for t,p in uvs],f)
 with open("work/groups","wb") as f:pickle.dump(groups,f)
 with open('work/model.dat','wb') as f:pickle.dump((verts,faces,uv,skin,bones),f,protocol=5)
# structure
bone('Root',(0,0,784),(0,0,740))
bone('Pelvis',(0,2,360),(0,0,303),'Root')
bone('Spine',(0,0,303),(0,1,244),'Pelvis')
bone('Ribs',(0,1,244),(0,3,192),'Spine')
bone('Chest',(0,3,192),(0,0,137),'Ribs')
bone('Neck',(0,0,137),(0,-7,94),'Chest')
bone('Head',(0,-7,94),(0,-7,26),'Neck')
def trunk(x,y,d):return chain(d,[(91,'Head'),(107,'Neck'),(124,bw('Neck','Chest',.5)),(141,'Chest'),(198,'Chest'),(231,'Ribs'),(255,'Ribs'),(285,'Spine'),(301,'Pelvis')])
swatch('skin',[189,130,99],'skin','skin',detail=.32)
swatch('lip',[133,65,53],'lip',detail=.2)
swatch('tan',[175,111,80],'skin',detail=.35)
swatch('shadow',[96,49,31],'skin',detail=.2)
swatch('pore',[134,80,52],'skin',detail=.2)
swatch('nail',[187,122,105],'nail','nail',detail=.2)
swatch('rim',[213,165,134],'skin',detail=.12)
swatch('lash',[38,22,15],'hair',detail=.2)
swatch('hair',[42,29,21],'hair','hair',(176,340),1.27)
swatch('umber',[53,35,25],'hair','hair',(176,340),1.27)
swatch('bark',[35,21,16],'hair','hair',(176,340),1.27)
swatch('hairlight',[70,49,35],'hair','hair',(144,223),1.38)
swatch('strand',[57,41,33],'hair',detail=.3)
swatch('gold',[179,134,76],'brass',detail=.5)
swatch('glint',[232,191,129],'brass',detail=.5)
swatch('antique',[107,73,41],'brass',detail=.7)
swatch('steel',[100,97,90],'iron',detail=.6)
swatch('iron',[55,50,47],'iron',detail=.6)
swatch('strap',[97,66,50],'hide','sew',(56,152))
swatch('leather',[92,62,45],'hide')
swatch('welt',[110,79,54],'hide')
swatch('dark',[54,36,28],'hide')
swatch('canvas',[71,63,49])
swatch('edge',[96,82,62])
swatch('thread',[153,123,84])
swatch('red',[137,67,54])
swatch('redwelt',[167,87,70])
swatch('redshadow',[90,41,33])
swatch('trouser',[55,49,44])
swatch('sole',[42,32,24],'sole')
swatch('wood',[160,112,66],'wood','wood',(84,138))
swatch('ash',[183,138,89],'wood','wood',(84,138))
swatch('cord',[134,97,61],'hide')
swatch('boot',[88,63,45],'hide','sew',(60,120))
for script in ['head','clothes','arms','legs','kit']:
 np.random.seed(1281+sum(map(ord,script)))
 random.seed(655+sum(map(ord,script)))
 if os.path.isfile(script+'.py'):exec(compile(open(script+'.py').read(),script+'.py','exec'))
save()
