import os,sys,math,pickle,random,re
import numpy as np
import cairo
from scipy.interpolate import CubicSpline, PchipInterpolator
from math import pi,cos,sin,radians,sqrt,atan2,exp
from functools import lru_cache
random.seed(73)
A=np.array
def norm(a):
    l=np.linalg.norm(a)
    return a/max(l,1e-8)
def clamp(x,l=0,h=1):return max(l,min(h,x))
def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)
def rot(a):return A([[cos(a),-sin(a)],[sin(a),cos(a)]])
def sgn(x):return 1 if x>=0 else -1
def sp(x,k):return sgn(x)*abs(x)**k
def mix(a,b,f):return a*(1-f)+b*f
def bw(a,b,f):
    if f<=0:return {a:1.}
    if f>=1:return {b:1.}
    return {a:1-f,b:f}
def suffix(s):return '.L' if s>0 else '.R'
def weight(w,p):
    if callable(w):w=w(*p)
    if isinstance(w,str):return {w:1.}
    return w
def rgb(h):
    h=h.lstrip('#')
    return [int(h[i:i+2],16)/255 for i in range(0,len(h),2)]+([1.] if len(h)==6 else [])
def col(c,h):
    if isinstance(h,str):c.set_source_rgba(*rgb(h))
    else:c.set_source(h)
def grad(x,y,xx,yy,stops):
    a=cairo.LinearGradient(x,y,xx,yy)
    for i,h in stops:a.add_color_stop_rgba(i,*rgb(h))
    return a
def radial(x,y,r,stops):
    a=cairo.RadialGradient(x,y,0,x,y,r)
    for i,h in stops:a.add_color_stop_rgba(i,*rgb(h))
    return a
class Paint:
    def __init__(self,w,h,u,v,xx,yy,base):
        self.w=w;self.h=h;self.margin=7
        self.u=u;self.v=v;self.xx=xx;self.yy=yy
        self.s=cairo.ImageSurface(cairo.FORMAT_RGB24,w+14,h+14)
        self.c=cairo.Context(self.s);c=self.c
        c.translate(7,7)
        c.scale(w/(xx-u),h/(yy-v))
        c.translate(-u,-v)
        c.set_line_join(cairo.LINE_JOIN_ROUND);c.set_line_cap(cairo.LINE_CAP_ROUND)
        col(c,base);c.paint()
        charts.append(self)
    def __call__(self,x,y):
        return (charts.index(self),clamp((x-self.u)/(self.xx-self.u)),clamp((y-self.v)/(self.yy-self.v)))
    def finish(self,f,e=None,w=1):
        c=self.c
        if f:
            col(c,f)
            if e:c.fill_preserve()
            else:c.fill()
        if e:
            col(c,e);c.set_line_width(w);c.stroke()
    def ell(self,x,y,rx,ry,f,e=None,w=1,angle=0):
        c=self.c;c.save();c.translate(x,y);c.rotate(angle);c.scale(rx,ry);c.new_sub_path();c.arc(0,0,1,0,2*pi);c.close_path();c.restore();self.finish(f,e,w)
    def rect(self,x,y,dx,dy,f,e=None,w=1):
        self.c.rectangle(x,y,dx,dy);self.finish(f,e,w)
    def draw(self,path,f=None,e=None,w=1):
        c=self.c
        if isinstance(path,str):
            tokens=iter(re.findall('[A-Za-z]|-?\\d*\\.?\\d+',path))
            for a in tokens:
                def get(n):return [float(next(tokens)) for _ in range(n)]
                if a=='M':c.move_to(*get(2))
                elif a=='C':c.curve_to(*get(6))
                elif a=='Q':
                    x,y=c.get_current_point();u,v,s,t=get(4)
                    c.curve_to((x+2*u)/3,(y+2*v)/3,(s+2*u)/3,(t+2*v)/3,s,t)
                elif a=='Z':c.close_path()
                elif a=='L':c.line_to(*get(2))
                else:c.line_to(float(a),float(next(tokens)))
        else:
            c.move_to(*path[0])
            for a in path[1:]:c.line_to(*a)
        self.finish(f,e,w)
    def line(self,path,e,w=1):self.draw(path,None,e,w)
    def dot(self,x,y):return self(x,y)
charts=[]
@lru_cache(None)
def solid(c):
    p=Paint(8,8,0,0,1,1,c)
    return p(.5,.5)
def pack():
    # Bottom-left skyline packing. Extend the edges of every UV island past its boundary.
    from PIL import Image
    w=2048;levels=np.zeros(w,int)
    for p in sorted(charts,key=lambda p:-p.h):
        ww=p.w+14;hh=p.h+14
        arr=np.lib.stride_tricks.sliding_window_view(levels,ww).max(axis=1)
        p.x=int(arr.argmin());p.y=int(arr.min())
        levels[p.x:p.x+ww]=p.y+hh
    h=512
    while h<levels.max():h*=2
    print('Atlas',w,h,'used',levels.max(),len(charts))
    im=Image.new('RGB',(w,h),(39,35,42))
    for p in charts:
        p.s.flush();b=Image.frombuffer("RGB",(p.w+14,p.h+14),p.s.get_data(),'raw','BGRX',0,1)
        b=np.pad(np.asarray(b)[7:-7,7:-7],((7,7),(7,7),(0,0)),mode='edge')
        im.paste(Image.fromarray(b),(p.x,p.y))
    im.save('work/Almanac.png')
    return w,h
class Mesh:
    def __init__(self):
        self.p=[];self.f=[];self.uv=[];self.b=[];self.ink=[]
    def vert(self,p,w,ink=0):
        self.p.append(tuple(float(a) for a in p));self.b.append(weight(w,p));self.ink.append(ink)
        return len(self.p)-1
    def face(self,inds,uv):
        self.f.append(list(inds));self.uv.append(uv)
    def build(self,name):
        # reverse winding from sheet coordinate frame when necessary
        p=A(self.p)
        if len(self.f)==0:return
        i,j,k=A([f[:3] for f in self.f]).T
        n=np.cross(p[j]-p[i],p[k]-p[i])
        vol=np.sum(np.sum((p[i]-p.mean(0))*n,1)*A([len(f)-2 for f in self.f]))
        if vol>0:
            self.f=[f[::-1] for f in self.f]
            self.uv=[f[::-1] for f in self.uv]
        add(name,self.p,self.b,self.f,self.uv)
        if max(self.ink)>0:
            # Angle-weighted offset with front-face culling in exported geometry
            normal=np.zeros_like(p)
            for m in [3,4]:
                faces=A([f for f in self.f if len(f)==m])
                if len(faces)==0:continue
                a=p[faces];v1=np.roll(a,1,axis=1)-a;v2=np.roll(a,-1,axis=1)-a
                vec=np.cross(v1,v2)
                length=np.linalg.norm(vec,axis=2)
                ang=np.arctan2(length,(v1*v2).sum(axis=2))
                vec*= (ang/np.maximum(length,1e-8))[:,:,None]
                np.add.at(normal,faces,vec)
            normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-6)
            v=p+normal*A(self.ink)[:,None]
            add('Ink • '+name,v.tolist(),self.b,[f[::-1] for f in self.f],[[solid(inkcolor)]*len(f) for f in self.f])
inkcolor='140f1c'
objs={}
def add(name,v,b,f,uv):
    ov,ob,of,ou=objs.setdefault(name,([],[],[],[]))
    k=len(ov);ov.extend(v);ob.extend(b);of.extend([[i+k for i in face] for face in f]);ou.extend(uv)
def save():
    w,h=pack()
    def trans(uv):
        i,u,v=uv
        p=charts[i]
        return ((p.x+7+p.w*u)/w,1-(p.y+7+p.h*v)/h)
    out={};total=0
    for name,(v,b,f,u) in objs.items():
        uv=[trans(a) for row in u for a in row]
        out[name]=(v,b,f,uv)
        nt=sum(len(k)-2 for k in f);total+=nt
        print(name,nt)
    print(total,'tris')
    with open('work/mesh.dat','wb') as fil:pickle.dump(out,fil,protocol=4)
def grid(name,rows,w,uv,ink=0,cap=None,closed=True):
    m=Mesh()
    n=len(rows[0]);l=len(rows)
    for i,row in enumerate(rows):
        for j,p in enumerate(row):m.vert(p,w,ink(i,j,p) if callable(ink) else ink)
    def tex(i,j):
        if callable(uv):return uv(i,j,rows[i][j%n])
        if isinstance(uv,str):return solid(uv)
        return uv
    for i in range(l-1):
        for j in range(n if closed else n-1):
            corners=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            m.face([a*n+b%n for a,b in corners],[tex(a,b) for a,b in corners])
    if closed and cap!=False:
        for i in [0,l-1]:
            col=cap[i>0] if isinstance(cap,list) else cap
            if col is False:continue
            uv0=solid(col) if isinstance(col,str) else col
            for j in range(1,n-1):
                corners=[i*n,i*n+j,i*n+j+1]
                m.face(corners if i==0 else corners[::-1], [uv0 or tex(i,n//2)]*3)
    m.build(name)
def loft(name,profiles,n,w,uv,ink=0,cap=None,mod=None,bias=0):
    rows=[]
    for i,pr in enumerate(profiles):
        t,x,y,r,d,*opts=pr;k=opts[0] if opts else 1
        row=[]
        for j in range(n):
            a=j*2*pi/n+bias
            p=A([x+r*sp(sin(a),k), y-d*sp(cos(a),k),t])
            if mod is not None:p=mod(i,a,p)
            row.append(p)
        rows.append(row)
    grid(name,rows,w,uv,ink,cap)
    return rows
def path(name,points,w,uv,ink=0,n=8,axis=(1,0,0),cap=None,samples=None,twist=None):
    # Swept elliptical sections. First local axis follows width of lock.
    q=A(points,float)
    if samples:
        q=CubicSpline(np.linspace(0,1,len(q)),q,bc_type='natural')(np.linspace(0,1,samples))
    rows=[];prev=None
    for i,r in enumerate(q):
        p=r[:3];e=norm(q[min(i+1,len(q)-1),:3]-q[max(0,i-1),:3])
        hint=axis(i,p,e) if callable(axis) else A(axis)
        if np.linalg.norm(np.cross(e,hint))<.09:
            hint=prev if prev is not None else A([0,1,0])
        u=norm(hint-e*hint.dot(e))
        if prev is not None and u.dot(prev)<0:u=-u
        v=np.cross(e,u)
        prev=u
        if twist:
            a=twist(i,p);u,v=u*cos(a)+v*sin(a),v*cos(a)-u*sin(a)
        rx=max(.02,r[3]);ry=max(.02,r[4]) if len(r)>4 else rx
        rows.append([p+u*rx*sin(j*2*pi/n)-v*ry*cos(j*2*pi/n) for j in range(n)])
    grid(name,rows,w,uv,ink,cap)
def ball(name,p,r,w,uv,ink=0,n=10,l=6,mat=None):
    rows=[];r=A(r);p=A(p)
    for lat in np.linspace(-1.49,1.49,l):
        row=[]
        for a in np.arange(n)*2*pi/n:
            offset=A([sin(a)*cos(lat),-cos(a)*cos(lat),sin(lat)])*r
            row.append(p+(offset if mat is None else mat@offset))
        rows.append(row)
    grid(name,rows,w,uv,ink,cap=False)
def wrap(p,n,l,offset=0):
    return lambda i,j,v:p((j/n+offset)*100,i/(l-1)*100)
