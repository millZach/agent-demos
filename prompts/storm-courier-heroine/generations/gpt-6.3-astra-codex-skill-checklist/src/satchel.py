from studio import *
from clothes import spine
M='Satchel';leather='7a4e38';choco='261a19'
def bagpt(x,y,z):
 # x follows the broad axis, y outward, z down
 return A([-82,-8,399])+A([.33,-.94,.045])*x+A([-.94,-.33,-.135])*y+A([-.184,-.106,.98])*z
@lru_cache(None)
def ferrule():
 g=Paint(52,52,'ba8038')
 g.gradient([(0,'3a261b'),(.2,'6b411e'),(.41,'c8934c'),(.5,'f5c571'),(.72,'8b5a2a'),(1,'674020')],0)
 return g
def buckle(p,U,V,n,rx,ry,w):
 path=[(-rx,-ry+2),(-rx+2,-ry),(rx-2,-ry),(rx,-ry+2),(rx,ry-2),(rx-2,ry),(-rx+2,ry),(-rx,ry-2),(-rx,-ry+2),(-rx+2,-ry)]
 line([p+x*U+y*V for x,y in path],1.15,ferrule(),w,n=5,edge=.34,edgecolor=choco,side=n,caps=False)
def strap():
 setgroup('15   Crossbody  /  harness')
 t=Paint(130,689,'845740')
 t.gradient([(0,'2e1f1c'),(.20,'563421'),(.275,'895c42'),(.38,'885c47'),(.56,'825741'),(.72,'774633'),(.78,'4d2c1e'),(1,'37211e')],0)
 for u in [.31,.693]:
  for i in range(80):
   t.line('583423',1.4,(u,i/80),(u,i/80+.006))
   t.line('af7e5c',1,(u+.009,i/80),(u+.009,i/80+.006))
 path=A([(-65,-41,373),(-59,-40,355),(-49,-36,329),(-37,-40.5,303),(-28,-45.8,286),(-18,-53.2,266),(-8,-58.8,249),(3,-56.4,231),(14,-45.2,214),(25,-35.3,198),(34,-27,189),(39,-21,187),(41,-12,185),(42,0,184),(42,15,184),(40,24,186),(38,31,188),(37,34,191),(29,37,196),(21,41,207),(8,44.8,228),(-4,47,248),(-18,43.2,271),(-31,38.6,293),(-40,34.5,309),(-48,32,327),(-64,30,351),(-89,25,372)])
 def sw(p,i):return wm(spine(p,i),M,ramp(322,372,p[2]))
 rows=[];uv=[]
 def frame(j):
  p=path[j];d=norm(path[min(len(path)-1,j+1)]-path[max(j-1,0)])
  r=norm(X-d*d[0])
  if j in range(5) or j>21:
   B=norm(A([-ramp(295,360,p[2])*.83, -1 if j<10 else 1,0]))
   r=norm(np.cross(B,d))
  return p,r,d,norm(np.cross(d,r))
 for j,v in enumerate(path):
  p,R,D,N=frame(j)
  row=[]
  for x,y in [(-6,-1.6),(-6.5,.9),(-6,1.55),(6,1.55),(6.5,.9),(6,-1.6)]:
   row.append(p+x*R+y*N)
  rows.append(row)
  uv.append([[u,j/(len(path)-1)]for u in [.0,.22,.267,.73,.788,.88,1.]])
 grid(rows,t,sw,uv,flip=True,edge=.95,edgecolor=choco,capcolor='523223')
 for j in [1,4,23,26]:
  p,R,D,N=frame(j)
  buckle(p+1.94*N,R,D,N,8,4.7,sw)
  if j in [1,26]:continue
  line([p+N*3-R*6,p+N*3+R*6],2.23,'8f6042',sw,n=6,edge=.5,edgecolor='472815')
def satchel():
 strap()
 setgroup('16   Post bag')
 t=Paint(358,267,'714730')
 t.gradient([(0,'4b2b20'),(.23,'714a33'),(.345,'845740'),(.51,'78503c'),(.7,'76503c'),(.82,'633e2d'),(1,'4e2e24')],0)
 t.poly('542f24',(.25,.3),(.69,.29),(.68,.53),(.59,.56),(.42,.58),(.27,.49))
 t.poly('472b21',(0,.81),(.25,.86),(.52,.91),(.75,.88),(1,.81),(1,1),(0,1))
 for u in [.23,.77]:
  t.line('482b20',2.8,(u,.03),(u,.8),(u,.91))
  t.line('ae7a52',1,(u-.008,.03),(u-.008,.8),(u-.008,.9))
 flap=Paint(275,145,'78513c')
 flap.gradient([(0,'875c42'),(.27,'81563d'),(.58,'7c5039'),(.94,'85563c'),(1,'4d3025')])
 flap.line('583326',2,(.295,.03),(.29,.78),(.34,.91),(.5,.94),(.65,.9),(.706,.76),(.704,.08))
 for j in range(23):
  flap.line('a2795a',1,(.325+j*.015,.895),(.332+j*.015,.895))
 def body(pp,t,edge=1.17):
  rows=[];uv=[]
  for z,rx,ry,y in pp:
   row=[];us=[]
   for i in range(17):
    a=(i/16-.5)*2*pi;x=sp(sin(a),.51)*rx;d=sp(cos(a),.42)*ry
    v=z-(abs(x/rx)**2)*max(0,4*ramp(-18,4,z))
    if i<16:row.append(bagpt(x,d+y,v))
    us.append([i/16,(z-pp[0][0])/(pp[-1][0]-pp[0][0])])
   rows.append(row);uv.append(us)
  grid(rows,t,M,uv,edge=edge,edgecolor=choco,capcolor='593223')
 body([(-41,27,12,-1),(-39,33,15,-1),(-28,35,17,-1),(-2,36,18.8,-1),(31,37,18.7,-1),(39,35.5,17,-1),(43,32.4,15,-1),(45,27,11,-1)],t)
 body([(-42,28,6,1),(-40,32,12,4),(-34,34,10,10),(-20,35,4,17),(-2,34.4,2.7,19),(4,31,2.1,19),(7,23,1.5,19)],flap)
 # side straps and studs
 for s in [1,-1]:
  tube([(*bagpt(s*x,y,z),r,2.6)for x,y,z,r in [(31,0,-43,5.2),(36,1,-33,7.6),(37,1,-19,7.8),(36.2,1,-15,5.3)]],'85553a',M,n=6,edge=.6,edgecolor=choco,axis=A([-.94,-.33,0]),power=.64)
  line([bagpt(36*s,-6,-22),bagpt(36*s,7,-22)],.72,'46271b',M)
  ball(bagpt(s*39,1,-27),1.88,'c89656',M,n=7,k=3,edge=.45)
 # centre fastener
 tube([(*bagpt(0,y,z),r,2.3)for y,z,r in [(21,-10,3),(21,-8,5.2),(21,10,5.3),(20,21,4.9),(19,23,3)]],'60341f',M,n=8,axis=A([.33,-.94,0]),power=.71,edge=.64,edgecolor=choco)
 n=norm(A([-.94,-.33,-.135]));u=A([.33,-.94,.045]);v=norm(np.cross(n,u))
 buckle(bagpt(0,25,6),u,v,n,6.3,8,M)
 line([bagpt(0,26,-6),bagpt(0,26,7)],1.35,'d29d4a',M,n=6,edge=.4,edgecolor=choco)
 ball(bagpt(0,26,-5),2.6,'d39949',M,n=7,k=4,edge=.51)
