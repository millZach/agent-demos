import numpy as np,math,sys,os,time,pickle,random
from math import sin,cos,pi,atan2,sqrt,radians
from collections import defaultdict,Counter
A=np.asarray
tau=2*pi
def unit(v):
    return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))
def sat(t): return np.clip(t,0,1)
def smooth(t):
    x=sat(t);return x*x*(3-2*x)
def mix(x,y,t): return x+(y-x)*t
def gauss(x): return np.exp(-np.square(x))
def g(x,c,r): return math.exp(-((x-c)/r)**2)
def seq(n): return np.linspace(0,1,n+1)
def path(pts,n):
    from scipy.interpolate import CubicSpline
    p=A(pts);a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:3],axis=0),axis=1))]
    return CubicSpline(a,p,bc_type='natural')(a[-1]*seq(n))
def oval(n):
    return np.stack([np.sin(tau*seq(n)),-np.cos(tau*seq(n))],axis=1)
def loop(p): return np.concatenate([p,p[:1]])
def rev(p):return p[::-1]
def roll(p,o): return loop(np.roll(p[:-1],-o,axis=0))
def hole(P,r1,r2,c1,c2):
    n=P.shape[1]-1
    zz=lambda r,c:P[r,c%n]
    return A([zz(r1,j) for j in range(c1,c2)]+[zz(i,c2) for i in range(r1,r2)]+[zz(r2,j) for j in range(c2,c1,-1)]+[zz(i,c1) for i in range(r2,r1,-1)]+[zz(r1,c1)])
def ringmid(r):return np.mean(r[:-1],axis=0)
def circle(center,rx,ry,n):
    return A(center)+oval(n)[:,0,None]*A(rx)+oval(n)[:,1,None]*A(ry)
def orient(normal):
    w=unit(A(normal));t=unit(np.cross(w,[0,0,1] if abs(w[2])<.95 else [0,1,0]))
    return t,np.cross(w,t),w
def gridrange(n,m):return np.meshgrid(seq(m),seq(n))
class Sculpt:
    def __init__(self):
        self.groups=[];self.verts=[];self.match={};self.bones=[];self.tags=[];self.relax=[];self.cat='base';self.joints={}
    def bone(self,name,head,tail,parent=None):
        self.bones.append((name,A(head),A(tail),parent));self.joints[name]=A(head)
    def idx(self,p,tag,group):
        k=tuple(np.rint(p*10000).astype(int))+(group,)
        if k not in self.match:
            self.match[k]=len(self.verts);self.verts.append(p);self.tags.append(tag)
        return self.match[k]
    def add(self,P,mat,tag,cap=False,cut=[],size=None,d=1,group=None,**meta):
        P=A(P,dtype=float)
        if group==None:group=(len(self.groups) if not mat in ['skin','face'] else 'body')
        if cap:
            if cap==True or cap==1:P=np.concatenate([np.tile(ringmid(P[0]),(1,len(P[0]),1)),P])
            if cap==True or cap==2:P=np.concatenate([P,np.tile(ringmid(P[-1]),(1,len(P[0]),1))])
        ii=np.array([[self.idx(p,tag,group) for p in row] for row in P])
        R,C=np.array(ii.shape)-1
        mask=np.ones((R,C),bool)
        for a,b,c,e in cut:mask[a:b,np.arange(c,e)%C]=False
        if size==None:
            w=np.linalg.norm(np.diff(P,axis=1),axis=2).sum(axis=1)
            h=np.linalg.norm(np.diff(P,axis=0),axis=2).sum(axis=0)
            size=(np.percentile(w,76),np.percentile(h,76))
        self.groups.append(dict(idx=ii,mat=mat,meta=meta,mask=mask,size=np.maximum(A(size)*d,4),cat=self.cat))
        return ii
    def relaxat(self,points,strength=.5,it=2):
        self.relax.append(([self.match[tuple(np.rint(p*10000).astype(int))+('body',)] for p in A(points).reshape(-1,3)],strength,it))
    def finish(self):
        vs=A(self.verts); faces=[]; nbr=defaultdict(set); links=defaultdict(list); amounts=Counter()
        for k,G in enumerate(self.groups):
            i=G['idx'];ff=[]
            for r,c in zip(*np.where(G['mask'])):
                f=[(r,c),(r,c+1),(r+1,c+1),(r+1,c)]
                sel=[];v=[]
                for rc in f:
                    if i[rc] not in v:sel.append(rc);v.append(i[rc])
                if len(v)<3:continue
                for a,b in zip(v,v[1:]+v[:1]):
                    nbr[a].add(b);nbr[b].add(a)
                    links[min(a,b),max(a,b)].append((len(faces),a<b))
                amounts[G['cat']]+=len(v)-2
                ff.append(len(faces));faces.append([v,sel,k])
            G['faces']=ff
        for ids,strength,times in self.relax:
            ids=list(set(ids))
            for _ in range(times):
                forid=[np.mean(vs[list(nbr[i])],axis=0) if nbr[i] else vs[i] for i in ids]
                vs[ids]=mix(vs[ids],np.array(forid),strength)
        graph=defaultdict(list)
        for key,links0 in links.items():
            if len(links0)==2:
                (a,x),(b,y)=links0;graph[a].append((b,x==y));graph[b].append((a,x==y))
        print('topology',Counter(map(len,links.values())))
        seen={}; comps=[]
        for k in range(len(faces)):
            if k in seen:continue
            seen[k]=False;Q=[k]
            for i in Q:
                for j,flip in graph[i]:
                    if j not in seen:seen[j]=flip^seen[i];Q.append(j)
            comps.append(Q)
        def reverse(i):
            faces[i][0].reverse();faces[i][1].reverse()
        for i in seen:
            if seen[i]:reverse(i)
        for Q in comps:
            tris=np.array([(f[0],f[j],f[j+1]) for i in Q for f in [faces[i][0]] for j in range(1,len(f)-1)])
            a,b,c=vs[tris].transpose(1,0,2);vol=np.sum(np.cross(a,b)*c)
            if vol<0:
                for i in Q:reverse(i)
        print('parts',len(comps),'patches',len(self.groups),'tris',sum(amounts.values()),amounts,'vertices',len(vs))
        return dict(V=vs,F=faces,groups=self.groups,bones=self.bones,tags=self.tags)
M=Sculpt()
add=M.add
bone=M.bone
def tube(P,r,mat,tag,n=8,d=.85,ref=None,closed=False,**kw):
    P=A(P);rr=A(r)
    if closed: P=loop(P)
    T=unit(np.gradient(P,axis=0))
    if closed:T[0]=T[-1]=unit(P[1]-P[-2])
    x=orient(T[0])[0] if ref is None else A(ref)
    out=[]
    for i,(pt,t) in enumerate(zip(P,T)):
        y=unit(np.cross(t,x));x=unit(np.cross(y,t))
        rad=rr if rr.ndim==0 else rr[i%len(rr)]
        out.append(circle(pt,x*rad,y*rad,n))
    if closed:out[-1]=out[0]
    return add(out,mat,tag,cap=not closed,d=d,**kw)
def egg(center,radii,mat,tag,n=10,m=6,d=.9,axes=None,**kw):
    x,y,z=np.diag(radii) if axes is None else np.array(radii)[:,None]*A(axes)
    a=(seq(m)-.5)*pi;R=circle([0,0,0],x,y,n)
    return add(A(center)+np.cos(a)[:,None,None]*R+np.sin(a)[:,None,None]*z,mat,tag,d=d,**kw)
def disc(center,normal,rs,mat,tag,n=12,d=.85,aspect=1,**kw):
    x,y,z=orient(normal)
    return add([circle(center+z*h,r*x,r*aspect*y,n) for h,r in rs],mat,tag,d=d,**kw)
def tack(p,N,r,tag,mat='brass',**kw):
    disc(p,N,[(-.32*r,0),(-.32*r,r),(.35*r,r),(.77*r,r*.71),(.91*r,0)],mat,tag,7,d=1,**kw)
def chain(p,N,r,th,tag,mat='oldiron',n=18,m=6,aspect=1):
    x,y,z=orient(N)
    tube(circle(p,x*r,y*r*aspect,n)[:-1],th,mat,tag,m,ref=N,closed=True)
def loadmod(name):
    exec(compile(open(name+'.py').read(),name+'.py','exec'),globals())
for mod in ['body','face','wear','metal','rig']:
    if os.path.exists(mod+'.py'):loadmod(mod)
model=M.finish()
if os.path.exists('fit.py'):loadmod('fit')
if 'weights' in globals():model['weights']=weights(model)
pickle.dump(model,open('art/model.bin','wb'),protocol=4)

