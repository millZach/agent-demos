Part('11   Lace-up boots',41)
def path(points,r,k,w,ink=0,steps=1,n=5,normal=None):
 return cord([(p.x,p.y,-p.z) for p in points],r,k,w,ink,n,steps,normal)
def sp(x,n):
 return math.copysign(abs(x)**n,x)
for l,(s,a,b,c,d) in legdata.items():
 shin,foot,toe=[k+'.'+l for k in ('Shin','Foot','Toe')]
 def bootw(u,t,p):
  if -p.z<750:return wm(-p.z,(715,shin),(750,foot))
  return mix(foot,toe,sm(-31,-55,p.y))
 # toe spring, welt and projecting sole
 shoeprof=[(656,72,6,21.5,23.9),(659,72.4,6,23.7,26.4),(665,73.5,5.66,23.15,26.1),(683,74.5,5.95,20.74,24.65),(704,76,6,17.91,22.4),(720,77.4,6,16.25,21.4),(727,77.6,5,16.59,22.3),(731,78,4,17.77,23.2),(735,78,4,16.81,21.31),(741,78,3,17.72,23.16),(748,78.2,1,18.3,26.4),(754,78.4,-2.6,19,31.44),(760,78.8,-8.7,20.6,38.56),(764,79,-13.5,21.5,44.4),(767,79,-17.4,22.26,49.3),(771,79,-20.25,23.18,51.73),(774,79,-21,23.68,52.61),(777,79,-21.3,24,53.68),(782,79,-21.3,24.2,53.7),(785,79,-21.3,23.97,53.8)]
 def boot(u,h):
  tx,cy,r,ry=sample(shoeprof,h);al=tau*(u-.5);k=sm(750,778,h)
  y=cy-ry*sp(cos(al),1-.108*k);dr=.989+k*.148*sm(-15,-45,y)-.032*sm(-57,-73,y)-k*.21*sm(-25,19,y)
  x=tx*s+r*sp(sin(al),1-.047*k)*dr*(1-.112*math.exp(-((h-760.5)/9.2)**2)*sm(-17,-44,y))-s*.135*k*y
  return V(x,y,h-k*sm(778,785,h)*6*sm(-40,14,y))
 def shoeuv(u,h,p):return (u,(h-656)/106) if h<754 else (u,(h-754)/39)
 grid([q[0] for q in shoeprof],20,boot,lambda u,j:'leather' if j<11 else 'vamp',bootw,.66,uv=lambda u,h,p:(u,(h-656)/104),caps=[0],capkey=19) if False else None
 grid([q[0] for q in shoeprof[:12]],16,boot,'leather',bootw,.64,uv=lambda u,h,p:(u,(h-656)/104),caps=[0],capkey=19)
 grid([q[0] for q in shoeprof[11:]],16,boot,'vamp',bootw,.68,uv=lambda u,h,p:(u,(h-754)/38))
 def sole(u,t):
  q=boot(u,785);ax=s*79-s*.135*q.y;sc=1.045 if t in (.15,.86) else 1.02
  q.x=ax+sc*(q.x-ax);q.y=-21.3+(q.y+21.3)*(1+(sc-1)*.53)
  q.z-=8.3*t-.55
  q.z+=max(0,sm(-54,-80,q.y)*2.5)+sm(-43,1,q.y)*2-.51*t
  return q
 grid([0,.15,.86,1],16,sole,lambda u,j:18 if j==0 else 20 if j==1 else 21,bootw,.79,caps=True,capkey=21)
 def heel(u,t):
  a=(u-.5)*tau;return V(s*76.8+18.46*sp(sin(a),.7),13.49-17.71*sp(cos(a),.53),783.55+9.52*t)
 grid([0,1],14,heel,18,foot,.73,caps=True,capkey=21)
 # piping, vamp and shaft seam
 path([boot(u/16,659)+U*1.5 for u in range(17)],.83,42,shin,0,n=4)
 for sign in (1,-1):
  Q=[boot(.5+sign*(.095-.03*sm(662,688,h)),h)+F*.42 for h in [660,668,684,700,716,728,737,745,753]]
  path(Q,.63,42,bootw,n=4)
  path([Q[-1],boot(.5+sign*.13,758)+F*.43,boot(.5+sign*.152,766)+sign*X*.55,boot(.5+sign*.178,776)+sign*X*.56,boot(.5+sign*.2,783)+sign*X*.48],.64,42,bootw,n=4)
 def loop(k,h):
  o=boot(.5+k*(.063+.017*sm(722,747,h)),h)+F*1
  return o
 holes=[666,679,692,705,718,730,740,749]
 for j,h in enumerate(holes):
  for k in (1,-1):
   a=loop(k,h)
   # eyelet rims and bronze dot
   orb(a,(1.62,.81,1.49),57,bootw,0,4,3)
   if j==len(holes)-1:continue
   b=loop(-k,holes[j+1]);m=boot(.5,(h+holes[j+1])/2)+F*(1.55+.53*k)
   path([a,m,b],.603,23,bootw,.519,n=4)
 path([loop(-1,749),boot(.5,748)+2*F,loop(1,749)],.91,23,foot,.44,n=5)
 knot=boot(.5,670)+3.4*F
 orb(knot,(3.13,2.42,3.18),22,shin,.51,6,4)
 for k in [-1,1]:
  path([knot+V(k*x,y,h) for x,y,h in [(1,0,0),(9,.2,.7),(16,1.2,6.2),(16.5,1.8,13.3),(12,1.1,15.15),(7,0,11.95),(2.6,-.2,4),(1,0,0)]],.96,23,shin,.57,2,4)
  path([knot+V(k*x,y,h) for x,y,h in [(1,.6,.4),(4,1,8),(6,1,18),(9,.5,26+k*2.5)]],.935,23,shin,.54,2,4)
Part('12   Sash • double knot',41)
bandprof=[(0,47,48,41),(.08,49,51,43),(.37,52,52,46),(.45,51.45,51,45.4),(.61,55,54,47),(.92,58.5,56.3,51),(1,58,55.8,50.5)]
def band(u,t):
 a=tau*(u-.5);r,fr,bk=sample(bandprof,t);z=288+28*t+(sin(a)*cos(a)*8+2*cos(a))*(1-t)
 return V(r*sin(a),.5*(bk-fr)-.5*(fr+bk)*cos(a),z)
grid([q[0] for q in bandprof],32,band,'sash',HIP,.8,caps=True,capkey=28)
bone('Sash.A',V(38,-42,309),V(35,-60,370),HIP);bone('Sash.B',V(38,-42,309),V(54,-56,382),HIP)
def silk(C,w=HIP,N=F,steps=2,n=8):return tube(C,'silk',w,.75,n,steps,N)
silk([(37,-46,303,6,5),(38,-50,325,7,4),(32,-59,354,9.6,3.2),(31,-66,384,12.4,2.7),(32,-68,402,13.3,2.45)],lambda u,t,p:mix(HIP,'Sash.A',sm(0,.32,t)),Vec((-.18,-1,0)))
silk([(39,-43,305,5,4),(43,-45,328,6.8,3.8),(51,-50,358,9.5,3.6),(58,-52,382,12.2,3.2),(60,-55,392,13,3.4)],lambda u,t,p:mix(HIP,'Sash.B',sm(0,.35,t)),Vec((.48,-1,.06)))
silk([(35,-45,326,5,3),(41,-53,352,6.7,2.7),(47,-59,383,9.4,3.2),(54,-61,406,10.2,2.4),(54,-63,428,.35,.45)],lambda u,t,p:mix(HIP,'Sash.B',sm(0,.32,t)),Vec((.41,-1,0)))
silk([(35,-46,304,5.4,4),(29,-55,313,9.4,6.5),(21,-60,327,11.1,6.6),(21,-60,332,9,5.4)],HIP)
silk([(43,-39,302,5.2,4.3),(50,-37,310,8,6),(56,-33,320,8.6,6),(55,-32,326,6.4,4.7)],HIP,Vec((.6,-1,0)))
silk([(34,-42,298,5,6),(38,-48,301,8.54,8),(40,-50,310,9.2,7.81),(38,-48,317,6.85,6.59),(37,-44,320,4.4,4)],HIP,Vec((.34,-1,0)),n=10)
Part('13   Chart case',41)
C=V(29,57,326);A=Vec((.901,-.434,0)).normalized();B=Vec((-A.y,A.x,0));Z=-U
bone('Case',C-A*40,C+A*40,HIP)
def case(t,r=18,a=0):return C+t*A+(B*cos(a)+Z*sin(a))*r
def casegrid(prof,key,ink=.7):
 def fn(u,i):return case(prof[i][0],prof[i][1],(u-.5)*tau)
 return grid(range(len(prof)),14,fn,key,'Case',ink,uv=lambda u,i,p:(u,(i/(len(prof)-1))),caps=True,capkey=20,flip=False)
casegrid([(-45,15.3),(-43,18),(40,18.4),(44,18),(46,15.3)],'case')
for s in [-1,1]:
 casegrid([(s*46-.65,14.7),(s*46+.65,14.7)],18,.78)
 casegrid([(s*46-1.1,12.84),(s*46+1.1,12.84)],20,.46)
 t=18*s
 casegrid([(t-4,18.4),(t-3.2,19.8),(t+3.2,19.8),(t+4,18.4)],19)
 # buckle
 path([case(t+x,20.78)+U*y for x,y in [(-5,0),(-4.1,3.9),(0,4.45),(4,4),(5,0),(4,-4),(0,-4.4),(-4,-4),(-5,0)]],1.19,33,'Case',.54,n=6)
 path([case(t-3,20.46),case(t+4,20.46)],.69,30,'Case',n=4)
 # hanging straps
 path([case(t,17.7,-.55),case(t,16,-1.52),case(t,14,-2.22),case(t,27,-2.52)],3.86,20,HIP,.66,n=6)
Part('14   Lamplight',41)
# dark leather tab through the belt, ring and swivel
bone('Ring',V(-52,-24,312),V(-64,-45,347),HIP)
bone('Lantern',V(-64,-45,347),V(-73,-66,403),'Ring')
tube([(-50,-19,298,6,4),(-54,-26,311,7,4),(-56,-29,320,6.1,4.5),(-55,-25,324,5,3.5)],'case',HIP,.78,8,2,Vec((-.65,-1,0)))
orb(V(-55,-30,311),(2.58,2.25,2.5),'brass',HIP,.49,8,4)
def ring(C,A,B,r,bone):
 path([C+A*cos(a*tau/14)+B*sin(a*tau/14) for a in range(15)],r,'brass',bone,.67,n=6,normal=F)
ring(V(-59,-35,331),Vec((10,3,0)),Vec((3,10,13.8)),2.42,'Ring')
ring(V(-63,-48,348),Vec((3,-3,0)),Vec((1,4,4.35)),1.93,'Lantern')
def lamp(u,h,r):
 a=(u-.5)*tau;return V(-64-.174*(h-352)+r*sin(a),-55-.23*(h-352)-r*cos(a),h)
def cap(prof,k,ink=.7,n=14):
 grid([p[0] for p in prof],n,lambda u,h:lamp(u,h,sample(prof,h)[0]),k,'Lantern',ink,uv=lambda u,h,p:(u,(h-prof[0][0])/(prof[-1][0]-prof[0][0])),caps=True,capkey=32)
cap([(350,2),(352,6.1),(356,10),(358,10.8),(359,9)],'brass',.81,10)
cap([(358,8),(360,13.7),(364,18.9),(366,19.3),(367,16.5)],'brass')
gl=[(366,16.64),(370,20.33),(376,22.03),(382,22.3),(388,20.13),(393,16.4),(396,12)]
cap(gl,'honey',.81,16)
for j in range(6):
 u=(j+.5)/6
 path([lamp(u,h,r+.32) for h,r in gl],1.38,32,'Lantern',.43,n=5)
cap([(392,15.3),(393,18.6),(396,18.3),(398,15.8),(399,11.4)],'brass')
cap([(398,10.2),(401,10.05),(404,7.7),(405,4)],'brass',.81,10)

