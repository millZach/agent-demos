import math, numpy as np, cairo, re, random, pickle
from math import sin,cos,radians as rad,pi,atan2,sqrt,exp
from numpy import array as A
random.seed(23)
def unit(a):
    a=A(a,float); return a/max(np.linalg.norm(a),1e-8)
def cross(a,b):return np.cross(a,b)
def lerp(a,b,t):return A(a)*(1-t)+A(b)*t
def mix(a,b,t):return {a:1-t,b:t} if a!=b else {a:1}
def weights(w):
    if type(w)==str:return {w:1.}
    s=sum(max(0,v) for v in w.values())
    return {k:float(v/s) for k,v in w.items() if v>1e-5}
def curve(points,n=3):
    p=A(points,float);r=[]
    for i in range(len(p)-1):
        a,b,c,d=p[max(i-1,0)],p[i],p[i+1],p[min(i+2,len(p)-1)]
        for t in np.arange(n)/n:
            r.append(b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(-a+3*b-3*c+d))))
    return A(r+[p[-1]])
def rgb(s):
    if isinstance(s,str):return tuple(int(s.lstrip('#')[i:i+2],16)/255 for i in [0,2,4])
    return s
def tint(s,b):return tuple(min(1,x*b) for x in rgb(s))
tiles={}
class Tile:
    def __init__(self,name,w,h,bg,scale=1):
        self.name=name;tiles[name]=self;self.w=w;self.h=h
        self.W=math.ceil(w*scale);self.H=math.ceil(h*scale)
        self.image=cairo.ImageSurface(cairo.FORMAT_RGB24,self.W,self.H)
        self.ctx=c=cairo.Context(self.image)
        c.scale(self.W/w,self.H/h)
        c.set_line_join(cairo.LINE_JOIN_ROUND);c.set_line_cap(cairo.LINE_CAP_ROUND)
        self.box(0,0,w,h,bg)
    def color(self,s):
        if isinstance(s,cairo.Pattern):self.ctx.set_source(s)
        else:self.ctx.set_source_rgba(*rgb(s))
    def grad(self,colors,a=None,b=None):
        g=cairo.LinearGradient(*(a or (0,0)),*(b or (0,self.h)))
        for i,v in enumerate(colors):
            if isinstance(v,tuple) and len(v)==2:k,v=v
            else:k=i/(len(colors)-1)
            g.add_color_stop_rgb(k,*rgb(v)[:3])
        return g
    def fill(self,col,stroke,width):
        c=self.ctx
        if col:
            self.color(col);c.fill_preserve()
        if stroke:
            self.color(stroke);c.set_line_width(width);c.stroke()
        c.new_path()
    def box(self,x,y,w,h,col,stroke=None,width=1):
        self.ctx.rectangle(x,y,w,h);self.fill(col,stroke,width)
    def oval(self,x,y,rx,ry,col,stroke=None,width=1):
        c=self.ctx;c.save();c.translate(x,y);c.scale(rx,ry);c.arc(0,0,1,0,2*pi);c.restore();self.fill(col,stroke,width)
    def path(self,p,col=None,stroke=None,width=1):
        c=self.ctx
        if type(p)==str:
            t=iter(re.findall(r'[MLQCZ]|-?(?:\d*\.?\d+)',p))
            def v():return float(next(t))
            for k in t:
                if k=='M':c.move_to(v(),v())
                elif k=='L':c.line_to(v(),v())
                elif k=='C':c.curve_to(v(),v(),v(),v(),v(),v())
                elif k=='Q':
                    a=A(c.get_current_point());b=A([v(),v()]);d=A([v(),v()]);c.curve_to(*lerp(a,b,2/3),*lerp(d,b,2/3),*d)
                elif k=='Z':c.close_path()
                else:c.line_to(float(k),v())
        else:
            c.move_to(*p[0])
            for xy in p[1:]:c.line_to(*xy)
        self.fill(col,stroke,width)
    def line(self,p,col,width=1):self.path(p,None,col,width)
    def both(self,f):
        f()
        self.ctx.save();self.ctx.translate(self.w,0);self.ctx.scale(-1,1);f();self.ctx.restore()
def atlas(side=2048):
    # Pack rectangular islands at fixed texel densities, dilate edge colours into gutters.
    global uvcoords
    surface=cairo.ImageSurface(cairo.FORMAT_RGB24,side,side);c=cairo.Context(surface)
    c.set_source_rgb(.17,.095,.12);c.paint();uvcoords={}
    skyline=np.zeros(side,dtype=int);padding=5
    for name,t in sorted(tiles.items(),key=lambda x:-max(x[1].W,x[1].H)):
        w,h=t.W,t.H;wp,hp=w+padding*2,h+padding*2
        floors=np.lib.stride_tricks.sliding_window_view(skyline,wp).max(axis=1)
        x=int(np.argmin(floors));y=int(floors[x]);skyline[x:x+wp]=y+hp
        if y+hp>side:raise Exception(('atlas full',name,sum((k.W+padding*2)*(k.H+padding*2) for k in tiles.values())/side**2))
        x+=padding;y+=padding
        c.set_source_surface(t.image,x,y);c.get_source().set_extend(cairo.EXTEND_PAD)
        c.rectangle(x-padding,y-padding,wp,hp);c.fill()
        uvcoords[name]=(x,y,w/t.w,h/t.h)
    surface.write_to_png('work/kite.png')
    print('Paint',len(tiles),'tiles',skyline.max(),'of',side)
def uv(n,u,v):return (n,u,v)
def flatten(p):
    n,u,v=p;x,y,s,t=uvcoords[n]
    return ((x+s*u)/2048,1-(y+t*v)/2048)
swatches={}
def solid(c):
    if type(c)==tuple and len(c)==3 and type(c[0])==str:return c
    if c not in swatches:
        i=len(swatches);name='color'+str(i)
        Tile(name,16,16,c)
        swatches[c]=uv(name,8,8)
    return swatches[c]
meshes={};bones={}
def bone(n,a,b,parent=None,roll=None):
    bones[n]=(list(a),list(b),parent,None if roll is None else list(roll));return n
class Chunk:
    def __init__(self,name):
        self.name=name;self.v=[];self.w=[];self.f=[];self.uv=[]
        meshes[name]=self
    def vert(self,v,w):
        self.v.append(A(v,float));self.w.append(weights(w));return len(self.v)-1
    def face(self,ids,col,reverse=False):
        ids=list(ids);tex=col if type(col)==list else [solid(col)]*len(ids)
        if reverse:ids=ids[::-1];tex=tex[::-1]
        assert len(ids)==len(tex)
        self.f.append(ids);self.uv.append(tex)
    def start(self):return len(self.v),len(self.f)
    def ink(self,start,d=.52,col='281823',caps=True,skip=None):
        # a backface silhouette biased along adjacent face normals
        iv,fi=start;pts=A(self.v[iv:])
        normals=np.zeros_like(pts)
        ff=self.f[fi:]
        for f in ff:
            if min(f)<iv:continue
            a=pts[A(f)-iv];n=unit(np.cross(a[1]-a[0],a[-1]-a[0]))
            for i in f:normals[i-iv]+=n
        offset=len(self.v)-iv
        for j,(p,n) in enumerate(zip(pts,normals)):
            self.vert(p+unit(n)*(d if np.isscalar(d) else d(j,p)),self.w[j+iv])
        for i,f in enumerate(ff):
            if min(f)<iv or (not caps and len(f)>4) or (skip and skip(i,f)):continue
            self.face([j+offset for j in f],col,True)
    def strip(self,rows,ws,col,cap=True,closed=True,reverse=None,ink=0,inkcol='251722',capcol=None):
        start=self.start()
        rr=A(rows);N,m=rr.shape[:2];ii=[]
        if reverse is None:
            center=rr.mean(axis=1);a=rr-center[:,None,:]
            reverse=np.sum(np.cross(a,np.roll(a,-1,axis=1))*(np.gradient(center,axis=0))[:,None,:])<0
        for i,row in enumerate(rows):
            w=ws[i] if isinstance(ws,list) else ws
            ii.append([self.vert(p,w[j] if isinstance(w,list) else w) for j,p in enumerate(row)])
        def tex(i,j,k,l):
            if callable(col):return col(i,j,k,l)
            if isinstance(col,list):return col[i]
            return col
        for i in range(N-1):
            for j in range(m if closed else m-1):
                k=(j+1)%m
                self.face([ii[i][j],ii[i][k],ii[i+1][k],ii[i+1][j]],[solid(tex(i,j,l,r)) for l,r in [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]],reverse)
        if cap:
            for l in [0,1]:
                if isinstance(cap,tuple) and not cap[l]:continue
                i=(N-1)*l
                c=capcol[l] if type(capcol)==list else capcol
                self.face(ii[i],c or tex(max(0,i-1),0,i,0),bool(reverse)^(not l))
        if ink:self.ink(start,ink,inkcol)
        return ii
    def loft(self,rr,ws,col,n=16,ex=1,fn=None,ang=-pi,**kwargs):
        rows=[]
        for i,(x,y,h,rx,ry,*extra) in enumerate(rr):
            r=[]
            for j in range(n):
                t=ang+2*pi*j/n;vx=sp(sin(t),ex);vy=-sp(cos(t),ex)
                p=A([x+rx*vx,y+ry*vy,h])
                r.append(fn(i,j,p,t,vx,vy) if fn else p)
            rows.append(r)
        return self.strip(rows,ws,col,**kwargs)
    def tube(self,path,r,ws,col,n=8,axis=None,fn=None,ex=1,**kwargs):
        rr=A(path,float);rows=[];ax=axis
        for i,p in enumerate(rr):
            z=unit(rr[min(len(rr)-1,i+1)]-rr[max(0,i-1)])
            if ax is None:ax=[1,0,0] if abs(z[0])<.9 else [0,1,0]
            b=unit(cross(z,ax));a=unit(cross(b,z));ax=a
            radii=r[i] if isinstance(r,list) else r
            ra,rb=(radii,radii) if np.isscalar(radii) else radii
            row=[]
            for j in range(n):
                t=2*pi*j/n
                q=p+a*ra*sp(cos(t),ex)+b*rb*sp(sin(t),ex)
                if fn:q=fn(i,j,q,t,a,b)
                row.append(q)
            rows.append(row)
        return self.strip(rows,ws,col,**kwargs)
    def ball(self,c,r,w,col,n=10,k=6,axis=None,**kw):
        if np.isscalar(r):r=(r,)*3
        rr=[]
        for t in np.linspace(-1.45,1.45,k+1):
            rr.append([A(c)+ (A([sin(a)*cos(t),-cos(a)*cos(t),sin(t)])*r)@(np.eye(3) if axis is None else A(axis)) for a in np.arange(n)*(2*pi/n)])
        return self.strip(rr,w,col,**kw)
def sp(x,pow):return np.sign(x)*abs(x)**pow
def wrap(name,n,vs,width=None):
    return lambda i,j,k,l:uv(name,l/n*(width or tiles[name].w),vs[k])
def side(s):return '.L' if s>0 else '.R'
def save():
    atlas()
    obj=[]
    for name,m in meshes.items():
        vs=A(m.v)
        assert np.isfinite(vs).all()
        assert all(set(w)<=set(bones) and len(w)<=4 for w in m.w), (name,{k for w in m.w for k in w if k not in bones})
        tri=sum(len(f)-2 for f in m.f)
        print(name,len(m.v),tri)
        obj.append((name,vs,m.f,[[flatten(p) for p in r] for r in m.uv],m.w))
    print('Triangles',sum(len(f)-2 for m in meshes.values() for f in m.f))
    pickle.dump((bones,obj),open('work/geo.dat','wb'),protocol=4)

