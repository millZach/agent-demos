from kit import *
from lower import sides,sand,fold,edge,lite
def bag(m,o,ang,w,h,d,lean,s=1,small=False):
 # constructed gusset, flap, piping and press-stud
 X=A(cos(ang)*s,sin(ang),0);N=A(s*sin(ang),-cos(ang),0);Z=A(lean*s,-.045,1);O=A(*o)
 def p(x,z,y):
  bend=(.004 if small else .0094)*x*x
  return O+x*X+z*Z+(y-bend)*N
 base,shadow,spec,rim,trim=('ac8d5d','725734','d9b779','4f3824','997747') if small else (sand,fold,'fff4d9','7a614c','d3bda0')
 # rounded bottom and rolled sides
 q=[(-.82,1),(-.44,1),(0,1),(.44,1),(.82,1),(.95,.87),(1,.48),(1,-.58),(.90,-.95),(-.90,-.95),(-1,-.55),(-1,.52),(-.95,.87)]
 G=[]
 for z,wd,dp in [(0,.92,.74),(3,1,.96),(h*.41,1,1),(h-8,1,1),(h-3,.97,.9),(h,.84,.64)]:
  G.append([m.v(p(x*w*wd*.5,z,y*dp*d*.5)) for x,y in q])
 m.grid(G,lambda i,j:shadow if j==4 or i in (7,8,9) or j==1 else spec if i==12 else trim if i in (5,6,10,11) else base,.6,True,flip=s<0,cap=(shadow,shadow))
 # piping folded over both sides
 for sign in (-1,1):
  r=[p(sign*w*.433,z,y*d*.5) for z,y in [(4,.93),(h*.4,.955),(h-8,.95),(h-3,.88),(h-.8,.70)]]
  tube(m,r,.34,'705334' if small else 'ac9072',4,ref=X)
 # raised top flap
 G=[]
 for j,(z,dp,shrink) in enumerate([(1,-.73,.91),(-1.2,-.13,.97),(.7,.94,1),(4,1.2,1),(21,1.34,1),(24,1.35,.93),(24.8,1.14,.91)]):
  r=[]
  for x in [-1,-.86,-.44,0,.44,.86,1]:
   ht=z+(4.7*(1-abs(x)) if j>=4 else 0)
   r.append(m.v(p(x*w*shrink*.506,ht,(dp-.08*abs(x)**3)*d/2)))
  G.append(r)
 m.grid(G,lambda i,j:[base,spec,base,base,trim,rim][j],.68,flip=s<0)
 for i in [0,6]:m.f([r[i] for r in G],trim,ink=.3,flip=(i!=0)^(s<0))
 # seam, hardware
 pts=[p(x*w*.454,z,dep*d/2) for x,z,dep in [(-.98,4,1.17),(-.98,20,1.32),(-.84,22,1.35),(0,26.3,1.38),(.84,22,1.35),(.98,20,1.32),(.98,4,1.17)]]
 tube(m,pts,.47,spec,4,ref=N)
 for sg in (-1,1):
  arc=[p(sg*w*.50,zz,dy*d/2) for zz,dy in [(0,.49),(3,.73),(21,.73),(h-8,.71),(h-3,.53)]]
  tube(m,arc,.52,rim,4,ref=N)
  arc=[p(sg*w*.495,zz,dy*d/2) for zz,dy in [(-.5,.4),(2,1.1),(20,1.28),(23,1.28)]]
  tube(m,arc,.58,rim,4,ref=N)
 for z0,v in [(24.2,1.375),(h-3,.96)]:
  tube(m,[p(x*w*.49,z0+(4.7*(1-abs(x)) if z0<30 else 1-abs(x)),d*.5*(v-.09*abs(x)**3)) for x in [-.98,-.86,-.44,0,.44,.86,.98]],.5,rim,4,ref=N)
 stud=p(0,21.7,d*.676)
 tube(m,[stud-.8*N,stud+.6*N,stud+1.35*N],[3.5,3.55,2.45],rim,9,ref=Z,cap=(rim,'403631' if small else '9a815a'))
 tube(m,[stud+1.3*N,stud+1.48*N],[1.78,1.5],'96714d' if small else 'c9ae81',8,ref=Z)
 tube(m,[stud+1.45*N-X*.7-Z*.9,stud+1.58*N-X*.7-Z*.9],.7,'ffdf98',6,ref=Z)
 # returns around the rear edge of a single bag
 a1=w*.5
 G=[]
 for j,(z,off0) in enumerate([(.3,.992),(2,1.047),(18,1.06),(21,1.047),(21.4,.997)]):
  row=[]
  for u in [-.87,-.67,-.14,.56,.82]:
   zz=z+(3.2*(1-abs(u)) if j>1 else 0)
   row.append(m.v(p(a1*off0,zz,d*.51*u)))
  G.append(row)
 m.grid(G,lambda i,j:[spec,base,trim,rim][j],.42,flip=s>0)
 for i in (0,-1):m.f([r[i] for r in G],trim,flip=(i==0)^(s>0))
 tube(m,[p(a1*1.059,19.2+3*(1-abs(u)),d*.51*u) for u in [-.84,-.67,-.14,.56,.81]],.42,spec,4,ref=X)
 star=p(a1*1.056,18.4,-d*.08)
 tube(m,[star-X*.32,star+X*.8],[2.7,2.46],rim,8,ref=Z,cap=(None,'5c462c' if small else '836742'))
 tube(m,[star+X*.79,star+X*.96],1.47,'97794b' if small else 'c1ac82',7,ref=Z)
def pockets():
 for s,side in sides:
  m=Mesh('09  •  Cargo '+side,'Thigh.'+side)
  bag(m,(74.5*s,-10.5,393),radians(67),54,83,21.3,.2,s)
def belt():
 m=Mesh('10  •  Harness','Hips')
 rows=[(284,0,-4,51,43),(286,0,-4,54,44.6),(288,0,-4,54.6,45.2),(302,0,-4,56,46.3),(304,0,-4,56,46.5),(305,0,-4,55,45)]
 t=Tile('Bridle leather',476,48,'5c3729')
 t.grad([(0,'341a16'),(.08,'ad8363'),(.165,'6b4330'),(.25,'5c3729'),(.83,'633b2b'),(.92,'46251d'),(1,'2b1917')])
 for i in range(5):
  for x in (i*24.6+6.9,466-i*24.6):
   t.dot('381f17',x,25,2.05,2.65);t.dot('a06e4f',x-1.3,22,.9,1)
 t.line('321c17',1.7,'0 37 476 37')
 t.line('43241a',1,'0 13 476 13');t.line('7d5039',1,'0 14 476 14')
 loft(m,rows,t,.72,32,pow=.9,cap=(None,None),uv=lambda i,j:(i/32,[0,.08,.2,.85,.96,1][j]))
 for s in (1,-1):
  for k,angle in enumerate([33,63,145,112]):
   mid=radians(angle)
   g=[]
   for j,(z,r) in enumerate([(283,.967),(285,1.032),(290,1.061),(302,1.067),(307,1.037),(308,.98)]):
    row=[]
    for u in [-1,-.65,.74,1]:
     a=mid+u*(.06 if k%2==0 else .094)
     row.append(m.v((s*(54+.09*(z-285))*r*signpow(sin(a),.9),-4-(44+.09*(z-285))*r*signpow(cos(a),.9),z)))
    g.append(row)
   m.grid(g,lambda i,j:('e4cfb0' if k%2==0 else '9b724f') if i==1 else '674731',.57,flip=s<0)
   for i in (0,3):m.f([r[i] for r in g],'56341f',flip=(i!=0)^(s<0))
 # squared buckle
 p=[(-12,-52,295),(-12,-52,286),(-11,-52,285),(11,-52,285),(12,-52,286),(12,-52,303),(11,-52,304),(-11,-52,304),(-12,-52,303),(-12,-52,295)]
 tube(m,p,1.84,'ada6a2',6,.67,cap=False)
 tube(m,[(-13,-53.6,295),(-10,-54,295),(-3,-53.8,295),(-2,-53.4,295)],[1.4,1.76,1.42,.51],'b0aaa7',6,.5)
 tube(m,[(-10,-53.7,285),(10,-53.7,285)],.52,'f8e7d6',4)
 for s,side in sides:
  if s==1:
   g=Mesh('11  •  Belt pouch','Pouch')
   for a in [51,76]:
    a=radians(a)
    tube(g,[(54*sin(a),-4-45*cos(a),288),(58*sin(a),-4-49*cos(a),291),(61*sin(a),-4-50*cos(a),306),(61*sin(a),-4-50*cos(a),320)],[(4,1.1),(4.6,1.75),(4,1.8),(4,1.6)],'88613e',6,.55,ref=(sin(a),-cos(a),0))
   bag(g,(58,-27,301),radians(55),44,59,24.2,.18,s,True)
def reel():
 m=Mesh('12  •  Flying line','Reel')
 # elliptical wound string, wooden cheeks and small handle
 pos=A(-75,-38,330);U=unit(A(.931,.34,.152));X=unit(np.cross(U,[0,0,1]));Y=np.cross(U,X)
 def P(x,r,a):
  return pos+x*U+r*(X*cos(a)+Y*sin(a))
 t=Tile('Skein',240,384,'f1e2ce')
 t.grad([(0,'cfbda3'),(.19,'f1e4cd'),(.45,'f3e8d7'),(.79,'f5e8d5'),(.83,'d1bfa7'),(1,'ceba9e')])
 rng=np.random.default_rng(18)
 for k in range(45):
  x=k*5.6;off=rng.uniform(-13,14)
  p=[(x+off*sin(j*.59),j*38.4) for j in range(11)]
  t.line('cfbaa2' if k%3 else 'cdb797',rng.uniform(.8,2.4),p,True)
  t.line('fff3db' if k%4 else 'e4ceae',rng.uniform(.8,2.4),np.array(p)+[1.9,0],True)
 n=20
 ids=[[m.v(P(x,r,i*tau/n)) for i in range(n)] for x,r in [(-18,26.5),(-15,27.4),(0,27.1),(15,27.5),(18,26.7)]]
 m.grid(ids,t,.52,True,uv=lambda i,j:([0,.08,.5,.92,1][j],i/n))
 for s in [-1,1]:
  W=[(16,26),(16,32),(17,34),(20.8,34.5),(22,33),(22.4,30),(22.4,6),(23,4.4)]
  G=[[m.v(P(x*s,r,i*tau/n)) for i in range(n)] for x,r in W]
  def wood(i,j):
   return ['61321d','995a37','a16542' if 2<i<18 else '73432a','66331f','935a38','79462d','4a2519'][j]
  m.grid(G,wood,lambda i,j:.58 if j in (1,2,3,4) else 0,True,flip=s<0,cap=(None,'9d633f'),capink=0)
  for a in (.67,2.56,4.2):
   stroke=[P(22.55*s,27,a+j*.045) for j in range(5)]
   tube(m,stroke,[.05,.5,.58,.4,.08],'5c2e1b',4,ref=U)
 h=pos-23.7*U+X*6.8
 tube(m,[h+.9*U,h-2*U,h-10*U,h-14*U],[3,3.4,3.1,2.4],'62331e',8,.53,ref=Y)
 tube(m,[h-5*U,h-7*U,h-14.4*U,h-17.0*U],[4,5.5,5.3,3.75],'985f3f',9,.64,ref=Y,cap=('6a4028','6e412b'))
# leather sling
 for x in [-10,10]:
  tube(m,[(-45+x*.5,-29-x*.6,290),(-50+x*.65,-33-x*.57,287),(-61+x*.53,-34-x*.72,292),(-69+x*.46,-36-x*.76,307)],[(4,1.6),(4,2),(4,1.9),(4,1.7)],'825536',6,.58,ref=(-.6,-.7,0))
def build():pockets();belt();reel()
