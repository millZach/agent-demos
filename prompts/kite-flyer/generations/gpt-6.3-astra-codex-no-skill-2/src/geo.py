from math import *
import os,sys,pickle
import numpy as np
from numpy import array as V
import paint
from paint import flat
D={}
group='Face'
bone='Head'
side=1
def norm(a):return a/max(np.linalg.norm(a),1e-8)
def mix(a,b,t):return a*(1-t)+b*t
def sat(t):return min(1,max(0,t))
def smooth(t):
 a=sat(t);return a*a*(3-2*a)
def step(x,a,b):return smooth((x-a)/(b-a))
def weights(a,b,t):
 t=sat(t)
 if t<.0001:return {a:1}
 if t>.9999:return {b:1}
 return {a:1-t,b:t}
def W(w,p):
 w=w if w is not None else bone
 if callable(w):w=w(*p)
 if type(w)==str:w={w:1}
 return {(k.replace('#','L' if side==1 else 'R')):float(v) for k,v in w.items() if v>1e-5}
def data():return D.setdefault(group,([],[],[],[],[]))
def vertex(p,w=None):
 a,b,*_=data();a.append((p[0]*side,p[1],p[2]));b.append(W(w,p));return len(a)-1
def pos(i):
 x,y,z=data()[0][i];return V([x*side,y,z])
def face(ids,c,s=True,rev=False):
 if type(c)==str:c=[flat(c)]*len(ids)
 if (side==-1)^rev:ids,c=ids[::-1],c[::-1]
 a,b,f,uv,m=data()
 f.append(tuple(ids));uv.append(tuple(c));m.append(s)
def grid(rows,c,loop=True,cap=False,s=True,rev=False):
 n=len(rows[0]);k=len(rows)
 for j in range(k-1):
  for i in range(n if loop else n-1):
   l=(i+1)%n
   ids=[rows[j][i],rows[j][l],rows[j+1][l],rows[j+1][i]]
   if callable(c):col=c(i,j)
   elif type(c)==list:col=c[j]
   else:col=c
   face(ids,col,s,rev)
 if cap:
  for j,h in [(0,True),(-1,False)]:
   color=cap if type(cap)==str else (c[0 if h else -1] if type(c)==list else c)
   if type(cap)==tuple:color=cap[0 if h else 1]
   if color is not None:face(rows[j],color,False,h^rev)
 return rows
def quad(func):
 return lambda i,j:[func(a,b) for a,b in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]]
def sp(x,k):return copysign(abs(x)**k,x)
def ring(o,r,N=16,frame=None,k=1,t0=0,func=None):
 a,b=frame if frame is not None else (V([0,-1,0]),V([1,0,0]))
 out=[]
 for i in range(N):
  t=2*pi*i/N+t0
  q=V(o)+a*r[1]*sp(cos(t),k)+b*r[0]*sp(sin(t),k)
  if func is not None:q=func(q,t)
  out.append(q)
 return out
def loft(prof,c,N=16,w=None,k=1,cap=True,s=True,t0=0,mod=None,reverse=False):
 rows=[]
 for j,p in enumerate(prof):
  x,y,z,rx,ry=p[:5]
  if len(p)>5:frame=p[5]
  else:frame=None
  pp=ring([x,y,z],(rx,ry),N,frame,k,t0)
  rows.append([vertex(pt if not mod else mod(pt,j,i),w) for i,pt in enumerate(pp)])
 return grid(rows,c,True,cap,s,reverse)
def sample(pts,num):
 p=V(pts,float)
 if num is None:return p
 t=np.linspace(0,len(p)-1,num)[:,None];j=np.minimum(t.astype(int),len(p)-2);u=t-j
 a,b,c,d=[p[i.clip(0,len(p)-1).ravel()] for i in [j-1,j,j+1,j+2]]
 return .5*(2*b+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u*u*u)
def sweep(points,c,r=1,N=8,num=None,w=None,up=(0,-1,0),k=1,cap=True,s=True,t0=0):
 pp=sample(points,num)
 rows=[]
 a=V(up)
 for j,p in enumerate(pp):
  t=norm(pp[min(j+1,len(pp)-1),:3]-pp[max(0,j-1),:3])
  if abs(a@t)>.995:a=np.eye(3)[np.argmin(abs(t))]
  b=norm(np.cross(t,a));a=norm(np.cross(b,t))
  d,e=(p[3] if len(p)>3 else r, p[4] if len(p)>4 else (p[3] if len(p)>3 else r))
  rows.append([vertex(q,w) for q in ring(p[:3],(d,e),N,(a,b),k,t0)])
 return grid(rows,c,True,cap,s)
def oval(o,r,c,N=12,M=8,w=None,frame=np.eye(3),k=1):
 a,b,h=[V(v) for v in frame];rows=[]
 for i in range(1,M):
  t=pi*i/M
  pp=ring(o-h*r[2]*sp(cos(t),k),(r[0]*sin(t)**k,r[1]*sin(t)**k),N,(-b,a),k)
  rows.append([vertex(q,w) for q in pp])
 grid(rows,c)
 for i,sign in enumerate([-1,1]):
  p=vertex(o+sign*h*r[2],w);row=rows[-i]
  for j in range(N):face([row[j],row[(j+1)%N],p],c,True,i==0)
def save():
 paint.surface.write_to_png('atlas.png')
 for name,(v,w,f,uv,m) in D.items():print(name,len(v),sum(len(p)-2 for p in f))
 print('Triangles',sum(sum(len(p)-2 for p in d[2]) for d in D.values()),'Swatches',len(paint.swatches))
 with open('mesh.dat','wb') as out:pickle.dump(D,out,protocol=4)
# panel in a plane defined by two local axes U / H, with front normal U cross H
def panel(center,u,h,outline,sections,cols,w=None,cap=True):
 u=V(u);h=V(h);n=norm(np.cross(u,h))
 rows=[]
 for d,ratio in sections:
  rows.append([vertex(center+n*d+(u*x+h*y)*ratio,w) for x,y in outline])
 grid(rows,cols,cap=cap,s=False)
 return rows
def roundrect(rx,rz,r=2):
 r=min(r,rx*.98,rz*.98)
 return [(x*rx+a*r,y*rz+b*r) for x,y,a,b in [(-1,-1,0,1),(-1,-1,.3,.3),(-1,-1,1,0),(1,-1,-1,0),(1,-1,-.3,.3),(1,-1,0,1),(1,1,0,-1),(1,1,-.3,-.3),(1,1,-1,0),(-1,1,1,0),(-1,1,.3,-.3),(-1,1,0,-1)]]
