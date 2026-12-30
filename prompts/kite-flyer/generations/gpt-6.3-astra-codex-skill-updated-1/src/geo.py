import math, numpy as np, pickle, os, ctypes
from math import sin,cos,pi,sqrt,radians,atan2
from PIL import Image
import cairo
from scipy.interpolate import CubicSpline,PchipInterpolator
A=lambda x: np.asarray(x,dtype=float)
norm=lambda x: np.linalg.norm(x,axis=-1)
unit=lambda x:A(x)/np.maximum(np.expand_dims(norm(x),axis=-1),1e-9)
cross=np.cross
X,Y,Z=np.eye(3)
def sat(x):return min(1,max(0,x))
def mix(a,b,f):return (1-f)*A(a)+f*A(b)
def tint(a,b,f):return ''.join('%02x'%v for v in np.rint(mix(rgb(a),rgb(b),f)).astype(int))
def rgb(c):return tuple(bytes.fromhex(c))
def weight(a,b,t):
 t=sat(t)
 if t<.001:return a
 if t>.999:return b
 return {a:1-t,b:t}
ink='21151a'; deep='140f19'; skin='ffc399'; sk2='c47a59'; sk3='8e4c39'; sk4='743c2a'
W=2048
atlas=cairo.ImageSurface(cairo.FORMAT_RGB24,W,W)
ct=cairo.Context(atlas);ct.set_source_rgb(.19,.13,.16);ct.paint()
def color(c):
 if type(c)==str: ct.set_source_rgb(*[v/255 for v in rgb(c)])
 else:ct.set_source(c)
class Tile:
 def __init__(self,x,y,w,h,base,sx=1,sy=1):
  self.rect=(x,y,w,h);self.sx=sx;self.sy=sy
  ct.identity_matrix();ct.reset_clip();ct.rectangle(x-5,y-5,w+10,h+10);ct.clip()
  ct.translate(x,y);ct.scale(w/sx,h/sy);color(base);ct.paint();ct.set_line_join(cairo.LINE_JOIN_ROUND);ct.set_line_cap(cairo.LINE_CAP_ROUND)
 def __call__(self,u,v):
  x,y,w,h=self.rect
  return (x+u*w/self.sx,y+v*h/self.sy)
 def poly(self,c,*points,lw=0):
  ct.new_path()
  for p in points:
   if len(p)==6:ct.curve_to(*p)
   else:ct.line_to(*p)
  color(c)
  if lw:ct.set_line_width(lw);ct.stroke()
  else:ct.close_path();ct.fill()
 def dot(self,c,x,y,rx,ry=None):
  ct.save();ct.translate(x,y);ct.scale(rx,ry or rx);ct.arc(0,0,1,0,pi*2);color(c);ct.fill();ct.restore()
 def line(self,c,w,*points):self.poly(c,*points,lw=w)
 def grad(self,stops,start=(0,0),end=(0,1)):
  g=cairo.LinearGradient(*start,*end)
  for t,c in stops:g.add_color_stop_rgb(t,*[v/255 for v in rgb(c)])
  return g
 def fill(self,c):color(c);ct.paint()
palette={}
def chip(c):
 if type(c)!=str:return c
 if c not in palette:
  i=len(palette);assert i<256
  x=16+32*(i%16);y=16+32*(i//16)
  ct.save();ct.reset_clip();ct.identity_matrix();ct.rectangle(x-16,y-16,32,32);color(c);ct.fill();ct.restore();palette[c]=(x,y)
 return palette[c]
parts={}
group='Head'
def use(name):
 global group
 group=name
def geo(pts,faces,uv,bone,outline=0,flip=False,ic=ink,mask=None):
 p=A(pts).reshape(-1,3)
 f=[list(q) for q in faces]
 w=[bone]*len(p) if isinstance(bone,(str,dict)) else [bone(*q) for q in p] if callable(bone) else list(bone)
 assert len(w)==len(p)
 if type(uv)==str:uv=[uv]*len(f)
 if isinstance(uv,np.ndarray):uv=[uv[q] for q in f]
 if flip:f=[q[::-1] for q in f];uv=[u[::-1] if not isinstance(u,str) else u for u in uv]
 uv=[([chip(u)]*len(q) if type(u)==str else list(u)) for q,u in zip(f,uv)]
 assert len(uv)==len(f)
 def add(g,p,f,uv):
  d=parts.setdefault(g,[[],[],[],[]]);i=len(d[0])
  d[0].extend(p.tolist());d[1].extend([[i+int(a) for a in q] for q in f]);d[2].extend(uv);d[3].extend(w)
 add(group,p,f,uv)
 if np.max(outline)>0:
  n=np.zeros_like(p)
  for k in [3,4,5,6,8,10,12,14,16,18,20,24,28,32,36,40,48,64]:
   m=np.array([q for q in f if len(q)==k])
   if len(m)==0:continue
   v=p[m];fn=unit(np.sum(cross(v,np.roll(v,-1,axis=1)),1))
   np.add.at(n,m,fn[:,None,:])
  out=p+unit(n)*A(outline).reshape(-1,1)
  edges=[q[::-1] for j,q in enumerate(f) if mask is None or mask(j)]
  add('Ink',out,edges,[[chip(ic)]*len(q) for q in edges])
def grid(p,bone,c,ol=0,loop=True,cap=False,flip=False,ic=ink,uv=None,**kw):
 p=A(p);m,n,_=p.shape
 f=[];colors=[]
 for j in range(m-1):
  for i in range(n-int(not loop)):
   k=(i+1)%n
   f.append([j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i])
   if uv is not None:colors.append([uv[j][i],uv[j][i+1],uv[j+1][i+1],uv[j+1][i]])
   else:colors.append(c(i,j) if callable(c) else c)
 if cap:
  a,b=(cap if isinstance(cap,tuple) else (cap,cap))
  for k,q in [(a,list(range(n))[::-1]),(b,list(range((m-1)*n,m*n)))]:
   if k:f.append(q);colors.append(k if type(k)==str else c(0,0) if callable(c) else c)
 geo(p,f,colors,bone,ol,flip,ic,**kw)
def sp(x,p):return math.copysign(abs(x)**p,x)
def oval(rows,bone,c,ol=0,n=16,power=1,flip=False,cap=True,start=0,uv=None,**kw):
 P=[]
 for x,y,v,a,b,*pr in rows:
  P.append([(x+a*sp(sin(t),pr[0] if pr else power),y-b*sp(cos(t),pr[0] if pr else power),v) for t in (start+np.arange(n)*2*pi/n)])
 grid(P,bone,c,ol,True,cap,flip,uv=uv,**kw)
def sweep(path,rad,bone,c,ol=0,n=7,up=None,cap=True,uv=None,**kw):
 P=A(path);T=unit(np.gradient(P,axis=0))
 U=A(up) if up is not None else np.eye(3)[np.argmin(abs(T[0]))]
 if U.ndim==1:
  dirs=[]
  for t in T:
   U=unit(U-t*(U@t));dirs.append(U)
  U=A(dirs)
 else:U=unit(U-T*(U*T).sum(1)[:,None])
 V=cross(T,U);a=np.arange(n)*2*pi/n
 R=np.asarray(rad)
 if R.ndim==0:R=np.full(len(path),R)
 if R.ndim==1:R=np.stack([R,R],1)
 pts=P[:,None,:]+U[:,None,:]*(R[:,0,None]*np.cos(a))[:,:,None]+V[:,None,:]*(R[:,1,None]*np.sin(a))[:,:,None]
 grid(pts,bone,c,ol,True,cap,uv=uv,**kw)
def tube(p,r,b,c,ol=0,n=6,**kw):sweep(p,r,b,c,ol,n,**kw)
def spline(P,n):
 t=np.r_[0,norm(np.diff(P,axis=0)).cumsum()]
 return CubicSpline(t,P,bc_type='natural')(np.linspace(0,t[-1],n))
def save():
 ct.reset_clip();ct.identity_matrix();ct.set_source_surface(cairo.ImageSurface.create_from_png('work/Arm.png'),1526,1526);ct.paint()
 ct.identity_matrix();ct.reset_clip();ct.translate(1526,1526);ct.scale(512,512)
 ct.move_to(.12,.16);ct.curve_to(.14,.46,.105,.54,.106,.73);ct.line_to(.075,.56);ct.line_to(.04,.21);ct.line_to(.033,.18);ct.close_path()
 color('db8e6b');ct.fill()
 ct.move_to(.083,.18);ct.curve_to(.106,.46,.104,.54,.088,.70);ct.line_to(.043,.56);ct.line_to(.048,.24);ct.close_path()
 color('c77a57');ct.fill()
 atlas.write_to_png('work/Pigment.png')
 print('chips',len(palette),'tris',[(g,sum(len(q)-2 for q in f)) for g,(_,f,_,_) in parts.items()])
 with open('work/geo.bin','wb') as file:pickle.dump(parts,file,protocol=5)
def flatten(data):
 xyz=[];faces=[];uv=[];flags=[]
 for g,(p,f,t,w) in data.items():
  base=len(xyz);xyz.extend(p)
  for q,r in zip(f,t):
   for i in range(1,len(q)-1):
    faces.append([base+q[k] for k in (0,i,i+1)]);uv.append([r[0],r[i],r[i+1]]);flags.append(1)
 return A(xyz),np.array(faces,'i'),np.array(uv,'f'),np.array(flags,'uint8')
def screen(name,data,center,width,h,w,yaw=0,el=0,ss=2,tex=None,bg=(221,219,218)):
 yaw,el=map(radians,[yaw,el]);x=A([cos(yaw),sin(yaw),0]);d=A([-sin(yaw),cos(yaw),0]);v=cos(el)*Z+sin(el)*d;d=cos(el)*d-sin(el)*Z
 p,f,t,flag=data
 # elevation above horizontal
 v=cos(el)*Z-sin(el)*A([-sin(yaw),cos(yaw),0]);d=cos(el)*A([-sin(yaw),cos(yaw),0])+sin(el)*Z
 M=A([x,v,d]);pos=np.ascontiguousarray((p-center)@M.T*(w*ss/width)+A([w*ss/2,h*ss/2,0]),'f')
 if tex is None:
  tex=np.zeros((3072,2048,3),'uint8')
  tex[:2048]=np.array(Image.open('work/Pigment.png').convert('RGB'))
  tex[2048:,:1024]=np.array(Image.open('work/Hands.png').convert('RGB'))
 buf=np.empty((h*ss,w*ss,3),'uint8');buf[:]=bg
 depth=np.full(buf.shape[:2],1e6,'f');r=ctypes.CDLL('./work/raster.so').paint;ptr=lambda a:ctypes.c_void_p(a.ctypes.data)
 r(w*ss,h*ss,ptr(pos),len(f),ptr(f),ptr(t),ptr(flag),tex.shape[1],tex.shape[0],ptr(tex),ptr(buf),ptr(depth))
 im=Image.fromarray(buf).resize((w,h),Image.Resampling.LANCZOS)
 if name:im.save('checks/'+name+'.png')
 return im
def sheet(name,ims,cols):
 w,h=ims[0].size;out=Image.new('RGB',(cols*w,h*((len(ims)+cols-1)//cols)))
 for i,img in enumerate(ims):out.paste(img,((i%cols)*w,(i//cols)*h))
 out.save('checks/'+name+'.png');return out
