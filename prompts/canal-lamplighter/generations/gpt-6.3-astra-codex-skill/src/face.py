# Cross-sections drawn from the profile, measured in sheet units.
Part("01   Porcelain",1)
faceprof=[(37,5,-16,-6,3),(41,17,-24,-5,16),(48,26,-31,-4,23),(58,31.3,-36,-4,27),(69,33.1,-39,-4,30),(78,33.7,-39.65,-4,30),(85,33.8,-39.4,-4,29),(90,33.7,-38.4,-4,28),(95,33.15,-36.7,-4,26),(100,32.6,-36.0,-4,24),(104,32,-37.1,-4,22),(108,31.3,-39.2,-5,20),(109.5,31,-39.1,-5.74,19.35),(110.6,30.78,-38.94,-6.3,18.41),(112,30.5,-38.9,-7,17),(115,29.8,-38.5,-8,14),(118,28.85,-38.05,-9,11),(121,27.5,-38.53,-10,7),(123,26.5,-38.1,-11,4),(125,24.9,-36.85,-12,1),(128,21.65,-35.66,-14,-4),(131,17.5,-35.05,-17,-8),(134,13.3,-34.9,-21,-13),(137,7.35,-34.67,-25,-19),(139.3,3.1,-33.37,-28,-24),(140.1,1.4,-31.52,-30,-28)]
def headpt(a,h):
 r,fr,cy,bk=sample(faceprof,h)
 x=r*sin(a);co=cos(a)
 d=cy+(fr-cy)*co**.76 if co>0 else cy+(cy-bk)*co
 if co>0:
  nose=sample([(95,0),(100,.2),(104,3.0),(108,6.51),(109.5,7.06),(110.6,6.82),(112,5.05),(115,2.27),(118,1.64),(121,1.9),(123,.8),(125,.98),(128,.4),(131,0)],h)[0]
  d-=nose*mexp(-(x/4.1)**2)
  d+=.8*mexp(-((h-98)/7)**2-((abs(x)-16)/9)**2)
 return V(x,d,h)
mexp=math.exp
def depth(x,h):
 r=sample(faceprof,h)[0];a=asin(clamp(x/r,-1,1));da=tau/48
 lo=math.floor(a/da)*da;p=headpt(lo,h);q=headpt(lo+da,h)
 return lerp(p.y,q.y,clamp((x-p.x)/max(.0001,q.x-p.x)))
def surface(x,h,off=0):return V(x,depth(x,h)-off,h)
def facew(u,h,p):return HEAD
def headangle(u):
 a=(u-.5)*32;return math.copysign((min(abs(a),12)+4*max(0,abs(a)-12))*tau/48 if abs(a)<=12 else pi/2+pi/2*(abs(a)-12)/4,a)
grid([q[0] for q in faceprof if q[0] not in (41,58,78)],32,lambda u,h:headpt(headangle(u),h),'complexion',facew,.54,lambda u,h,p:(.5+headangle(u)/tau,(h-40)/102),caps=True,capkey=36)
neck=[(103,12,15,0),(117,15.4,16,0),(125,15.6,16,0),(131,15.2,15.85,0),(138,14.6,15.75,.75),(143,14.4,16,1),(151,14.45,16.7,1.75),(159,16,17,2),(168,22,21,3),(177,25,23,4)]
def neckp(u,h):
 r,d,y=sample(neck,h);a=(u-.5)*tau;return V(r*sin(a),y-d*cos(a),h)
grid([q[0] for q in neck],18,neckp,'neck',lambda u,h,p:wm(h,(112,HEAD),(132,'Neck'),(149,'Neck'),(163,CHEST)),.49,lambda u,h,p:(u,(h-114)/41),caps=[-1])
for s in [-1,1]:
 a=s*rad(53);r=Mat.Rotation(a,3,'Z')
 center=V(33*s,2.52,102.45)
 orb(center,(7.74,4.51,10.92),36,HEAD,.47,12,7,r)
 def ear(u,v):
  b=u*tau;dx=(.02+v)*6.58*cos(b);dh=(.02+v)*9.54*sin(b)
  return center+r@V(dx+.8*s*-dh/5,-5.08*sqrt(max(.01,1-(.89*v)**2)),dh)
 grid([.02,.55,.93],12,ear,'ear',HEAD,0,uv=lambda u,v,p:(.5+.48*s*v*cos(tau*u),.5+.49*v*sin(tau*u)),flip=True,caps=[0])
Part('02   Expression',1)
# Drawing on the curved eye plane
eyeprof=[(7.5,100.3,100.5),(8.45,98.55,102.6),(9.65,96.76,104.06),(11.25,95.65,105.0),(13,94.82,105.45),(15,94.3,105.7),(17,94.19,105.68),(19,94.38,105.45),(21,94.85,104.85),(23,95.65,103.83),(24.7,96.72,102.37),(26.32,98,100.35),(27.1,98.4,98.55)]
def eyeD(x,h):return .58+.55*max(0,1-((x-17)/10)**2-((h-100)/6.5)**2)
def eyelid(x):return 103-.021*(x-17)**2
def blink(id0,s,k=1,isline=False,off=1):
 for i in range(id0,len(pt.v)):
  p=pt.v[i];x=p.x*s;h=-p.z
  if isline:h=eyelid(x)+.48*(h-sample(eyeprof,x)[0])
  else:h=lerp(h,eyelid(x),k)
  pt.shape.setdefault('Blink.'+('L' if s==1 else 'R'),{})[i]=surface(s*x,h,off)
def mark(C,key,s=1,w=HEAD,off=1,step=2):
 # independent tapered brush stroke, x, y and screen thickness
 a=cat(C,step);rows=[]
 for i,(x,h,r) in enumerate(a):
  v=a[min(len(a)-1,i+1)]-a[max(0,i-1)]
  d=sqrt(v[0]*v[0]+v[1]*v[1]);dx=-v[1]/d*max(.009,r)/2;dh=v[0]/d*max(.009,r)/2
  rows.append([pt.vert(surface(s*(x+sign*dx),h+sign*dh,off),w) for sign in [-1,1]])
 for (a,b),(c,d) in zip(rows,rows[1:]):
  pt.face([a,b,d,c],key,flip=s<0)
 return rows
for s,lr in [(1,'L'),(-1,'R')]:
 name='Eye.'+lr;bone(name,V(s*16.25,-24,100),V(s*16.25,-35,100),HEAD,U)
 start=len(pt.v)
 def white(u,t):
  x=7.5+19.6*u;top,bot=sample(eyeprof,x);h=lerp(top,bot,t)
  return surface(s*x,h,eyeD(x,h))
 grid([0,.25,.53,.78,1],18,white,'white',HEAD,wrap=False,flip=s<0)
 blink(start,s,off=.48)
 start=len(pt.v)
 def iris(u,t):
  x=16.2+4.88*sin((u-.5)*pi*.984)
  ry=6.14*sqrt(max(.001,1-((x-16.2)/4.88)**2))
  top,bot=sample(eyeprof,x);h=lerp(max(99.85-ry,top-.1),min(99.85+ry,bot+.07),t)
  return surface(s*x,h,eyeD(x,h)+.57)
 grid([0,.10,.28,.46,.64,.82,.94,1],16,iris,'iris',name,uv=lambda u,t,p:(.5+s*(p.x*s-16.2)/9.76,.5+(-p.z-99.85)/12.28),wrap=False,flip=s<0)
 blink(start,s,off=.96)
 # outer line, upper wing, and isolated lashes
 start=len(pt.v)
 mark([(6.9,100,.035),(9.85,96.26,1.02),(12.9,94.51,1.64),(16.9,93.86,2.04),(21,94.35,2.51),(25,95.61,3.2),(27.1,96.52,2.24),(29.45,96.2,.01)],47,s,off=2.35)
 mark([(23,95,1.08),(26.5,96.84,3.3),(26.25,98.6,2.4),(24.95,100.55,1.1),(23.74,102.36,.06)],47,s,off=2.25)
 mark([(8.55,98,.01),(11.38,95.0,.62),(15.28,92.67,.52),(19.8,92.19,.03)],40,s,off=2.56)
 mark([(19.65,94.35,1.22),(22.15,93.37,.91),(23.76,91.18,.05)],47,s,off=2.6)
 mark([(22.7,95.27,1.47),(24.9,94.33,.98),(26.6,92.98,.028)],47,s,off=2.59)
 mark([(26.55,96.67,1.39),(28.69,96.41,.63),(29.65,95.45,.03)],47,s,off=2.63)
 blink(start,s,isline=True,off=1.6)
 mark([(7.19,95.5,.01),(8.93,93.19,.71),(12.5,91.78,.53),(17.1,91.92,.03)],38,s,off=.79)
 mark([(12.5,105.35,.01),(16.9,105.72,.23),(20.96,105.02,.33),(22.3,104.42,.05)],2,s,off=1.52)
 mark([(20.86,105,.45),(21.35,105.67,.05)],2,s,off=1.45)
 mark([(19.74,105.32,.27),(19.99,105.9,.01)],3,s,off=1.45)
 mark([(6.55,88.45,.04),(9.6,86.24,1.57),(15.1,85.23,1.9),(21.2,85.2,1.32),(25.9,86.16,.58),(28.78,88.03,.02)],2,s,off=.85,step=3)
 mark([(7.56,87.77,.03),(10.58,85.95,1.03),(15.1,85.26,1.19),(21.2,85.22,.68),(26.77,86.65,.03)],5,s,off=1.05,step=3)
# tiny two-stroke smile
def liph(x):return 124.18-1.33*(x/8)**2
def lip(u,t):
 x=(u-.5)*15.94;return surface(x,liph(x)+.06*t,.15)
liprows=grid([0,.28,.7,1],18,lip,'lips',HEAD,wrap=False)
for k,R in enumerate(liprows):
 for i,j in enumerate(R):
  x=pt.v[j].x;v=(1-(x/8)**2);pt.shape.setdefault('Talk',{})[j]=surface(x,liph(x)+v*(-2.03+6.4*[0,.28,.7,1][k]),.86)
for sign in [-1,1]:
 rows=mark([(.51,124.21,.02),(3.41,123.93,.28),(5.81,123.59,.43),(7.51,123.02,.62),(8.04,122.52,.19)],40,sign,HEAD,off=.62,step=3)
 for row in rows:
  for i in row:
   p=pt.v[i];pt.shape['Talk'][i]=surface(p.x,-p.z-2.1*(1-(p.x/8)**2),1)

