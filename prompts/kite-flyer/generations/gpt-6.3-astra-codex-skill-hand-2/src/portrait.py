from core import *
def T(y):return 104+(y-404)*.218
def D(z):return 404+(z-104)/.218
# Vertical sections around cheek, muzzle and underside of the jaw
profiles=[
 # height, width, front, mid, back, nose relief
 (28,7,-8,1,12,0),(31,16,-18,1,23,0),(41,22,-26,0,29,0),(52,22.9,-30.9,-.7,29,0),
 (60.6,22.4,-32,-1,28.9,0),(64.7,22,-31.9,-1.4,28,0),
 (67.8,21.7,-30.5,-1.8,27.5,.9),(70.3,21.5,-30.5,-2,26.8,1.8),
 (74,21.25,-31.15,-2.6,25,2.9),(79.2,20.2,-30.3,-3.9,22.7,6.5),(81.4,19.7,-30,-4.6,21,3.3),
 (83.6,19,-30.4,-5.2,19,1.05),(86.3,18.3,-30.4,-6.8,17,.5),(89.6,17.2,-30.6,-7.6,16,.15),
 (92.6,15.6,-28.5,-9.5,13.6,0),(96,12.7,-28.8,-12,11,0),(100,8.3,-28.5,-15,5,0),
 (103,4.8,-28.05,-18,-3,0),(104,3.12,-26.1,-21,-10,0)]
def prof(z):
 a=A(profiles);return [np.interp(z,a[:,0],c) for c in a.T[1:]]
def depth(x,z):
 r,y,mid,b,d=prof(z);q=min(1,abs(x)/r)
 return y+(mid-y)*(1-max(0,1-q**2.26)**.5)-d*math.exp(-(x/(1.5 if z>76 else 2.3))**2)
def skull():
 # cut away posterior jaw rings where they would meet the neck
 m=head;mark=m.mark();rows=[];vs=[]
 xs=[0,.049,.097,.17,.25,.34,.44,.54,.64,.73,.82,.89,.944,.986,1]
 th=[math.asin(q) for q in xs]+list(np.arange(1,9)*pi/16+pi/2)
 angles=np.r_[-A(th)[:0:-1],th[:-1]]
 us=[]
 for a in list(angles)+[pi]:
  x=np.interp(abs(a),[0,pi/2,pi],[0,107,194]) if abs(a)>pi/2 else 107*sin(abs(a))
  us.append(.5+math.copysign(x/388,a))
 for j,(z,r,y,mid,b,d) in enumerate(profiles[:14]):
  ids=[]
  for a in angles:
   q=sin(a);x=r*q
   yy=depth(x,z) if cos(a)>0 else mid-(b-mid)*cos(a)
   zz=z-1.7*ease((z-75)/13)*(1-cos(a))
   hide=ease((50-z)/16)*(1-ease((-yy-12)/16))
   zz+=8.5*hide;yy*=1-.31*hide;x*=1-.21*hide
   ids.append(m.v([x,yy,zz],'Head'))
  rows.append(ids);vs.append((D(z)-65)/345)
 joins(m,rows,'face',vs,us,caps=['4f3041',None])
 # edge from chin to ears, back flows into neck
 last=rows[-1];prev=last;uvs=vs[-1]
 for j,(z,r,y,mid,b,d) in enumerate(profiles[14:]):
  ids=[]
  for i,a in enumerate(angles):
   q=sin(a);x=r*q
   # lower face wraps on to the jawline
   k=(j+1)/5
   yy=depth(x,z) if cos(a)>0 else mid-(b-mid)*cos(a)
   front=A([x,yy,z])
   match=A([16.9*sin(a),.2-17.5*cos(a),89.5-3*(1-cos(a))])
   fac=ease((abs(a)-.78)/1.25)
   if cos(a)>=0:
    front[1]=y+(mid-y)*(1-max(0,1-abs(q)**2.4)**.51)
    front[0]+=k*2.1*abs(q)*q
   pp=mix(front,match,fac)
   if fac==1:pp[2]+=(k-.5)*3
   ids.append(m.v(pp,'Head'))
  vt=(D(z)-65)/345
  m.bridge(prev,ids,'face',uvs,vt,us=us);prev=ids;uvs=vt
 # throat
 nr=[prev];nw=[0]
 for z,r,y,ry,k in [(95,16.65,1.2,18,.05),(103,16.7,1.9,18.2,.41),(111,17.2,2.6,18.9,.65),(117,18.2,2.8,20,.8),(124.4,23,2,22.3,.94),(130,26.5,1,24.6,1)]:
  row=[]
  for a in angles:
   p=A([r*sin(a),y-ry*cos(a),z])
   if z<110:p[2]+=max(0,cos(a))**3*(11.3 if z<100 else 5)
   if z<120:p[1]-=1.6*max(0,-cos(a))
   if z>115:p[2]+=max(0,cos(a))**3*(z-115)*.29
   row.append(m.v(p,wby(p[2],(94,'Head'),(107,'Neck'),(114,'Neck'),(124,'Chest'))))
  nr.append(row);nw.append(k)
 joins(m,nr,'neck',nw,list(angles/2/pi+.5)+[1],caps=[None,'ab5d45'])
 m.hull(mark,lambda p:.367 if p[2]<106 else .49,'30191b')
 # ears facing forward and out
 e=m.mark();o=out.mark()
 forw=unit([.68,-.735,0]);lat=unit([.735,.68,0]);origin=A([23.35,-3.9,77.5])
 r0=[]
 for rad0,dep in [(1,-3),(.99,.35),(.82,1.43),(.56,.83),(.23,.69)]:
  l=[]
  for a in np.arange(14)*2*pi/14:
   x=sin(a)*rad0;t=-cos(a)*rad0
   p=origin+lat*(x*5.55*(1-.16*t)-t*1.4)+Z*(t*8.75)+forw*dep
   l.append(m.v(p,'Head'))
  r0.append(l)
 def ec(i):
  p=m.p[i]-origin;return np.clip([.5+(p@lat)/11.5,.5+p[2]/17.5],0,1)
 # ring travels screen clockwise, so outer-to-inner on front facing camera
 for a,b in zip(r0,r0[1:]):
  for i in range(len(a)):
   ids=[a[i-1],a[i],b[i],b[i-1]];m.face(ids,'ear',[ec(q) for q in ids])
 m.cap(r0[0],'bd7055',True);m.face(r0[-1],'ear',[ec(q) for q in r0[-1]])
 m.hull(e,.295);m.mirror(e);out.mirror(o)
def expressions():
 m=face;start=m.mark()
 # brows and lash line
 def path(c,pts,off,div=2):
  pp=[(x*.218,depth(x*.218,T(y)),T(y),w*.218) for x,y,w in pts]
  m.stroke(pp,'Head',c,div=div,bias=off)
 path('552c26',[(12,244,.4),(19,237,10),(41,232,10.4),(64,226,8),(80,232,.5)],.45)
 path('170f18',[(11,245,.4),(17,237,10.5),(34,233,11),(62,224,9),(78,231,.25)],.76)
 path('32232c',[(14,241,.05),(21,236,5.5),(34,233,7.5),(62,225,6),(76,230,.04)],.86)
 path('783f32',[(24,246,.1),(35,241,1.25),(58,239,1),(74,243,.05)],.79)
 path('e3a17c',[(21,256,.06),(32,259,.88),(48,259,.01)],.5)
 path('a76b53',[(27,256,.1),(51,255.9,1.4),(64,254,1),(73,247,.2)],.77)
 # Lid bed on the cheek tangent. Each eye can shut, or glance left/right independently.
 l=[];us=[0,.08,.2,.29,.38,.5,.62,.71,.81,.92,1];vs=[0,.45,1]
 def eye(u,v):
  x=(21+53*u)*.218;top=247-4.1*sin(pi*u)**.86 if 0<=u<=1 else 246
  bottom=247+8.4*sin(pi*u)**.43 if 0<=u<=1 else 246
  z=T(top+(bottom-top)*v)
  return A([x,depth(x,z)-.37-.29*sin(pi*u)*sin(pi*v),z])
 def key(p,u,v):
  cl=eye(u,1);cl[2]-=(1-v)*.018
  return {'Blink.L':cl,'Look out.L':eye(u+.13*sin(pi*u),v),'Look in.L':eye(u-.11*sin(pi*u),v)}
 for v in vs:
  row=[]
  for u in us:
   p=eye(u,v)
   if u==0 or u==1:p[2]+=v*.032
   row.append(m.v(p,'Head',key(p,u,v)))
  l.append(row)
 joins(m,l,'eyes',vs,us,False)
 pth=[]
 for u in [-.09]+us+[1.09]:
  p=eye(u,0);b=eye(u,1);s=sin(pi*np.clip((u+.09)/1.18,0,1))
  w=.038+1.02*s**.48
  p[1]-=.21;p[2]-=w*.21;b[1]-=.22
  if u<0:p[2]+=.83;b[2]+=.2
  if u>1:p[2]-=.56;b[2]-=.53
  pth.append([m.v(p+Z*w*d,'Head',{'Blink.L':b+Z*w*d*.63}) for d in [.5,-.5]])
 joins(m,pth,'180e10',close=False)
 path('492324',[(14,252,.1),(22,246,1.1),(36,243,.05)],1.1)
 m.mirror(start)
 # slight hooked smile with interior when opened
 us=np.linspace(-1,1,19);rows=[]
 for v in [0,.15,.65,.85,1]:
  row=[]
  for u in us:
   x=u*8.92;q=abs(u);h=.456+.238*ease((q-.78)/.15)+.09*q
   z=T(337.9+.36*cos(3*pi*q)-2.49*q**10)+(v-.5)*h
   opened=z+(-.32+v)*4.6*sqrt(1-q**2)
   p=A([x,depth(x,z)-.25,z])
   row.append(m.v(p,'Head',{'Mouth open':A([x,depth(x,opened)-.4,opened])}))
  rows.append(row)
 joins(m,rows,['431e1c','34161a','763234','471e1b'],close=False)
 # deeper nasion in profile, with the portrait unchanged in front
 for obj in (head,face,out):
  for p in list(obj.p)+[p for key in obj.keys.values() for p in key.values()]:
   p[1]-=3.3*ease(-p[1]/26)*ease((p[2]-35)/29)*ease((113-p[2])/10)
def mane():
 m=hair;h='Head'
 mk=m.mark()
 rings(m,[(0,3,31,7,11),(0,1,33,17,23),(0,0,40,24,30),(0,.1,50,27.4,32),(0,0,58,27.1,31),(0,1,70,24.8,29),(0,3,80,21,25),(0,4,91,16,16)],h,['39202d','492b3c','4b2939','3c2130','2a1824','261523','251320'],n=22,func=lambda p,a,j:p+Z*(-max(0,cos(a))**1.7*[0,0,0,2,10,22,30,37][j]),caps=['381e2a','291520'])
 m.hull(mk,.28)
 bone('Fringe',(-9,-29,42),(1,-33,73),'Head');bone('Crown',(-10,-21,35),(-4,-8,18),'Head')
 bone('Sail',(12,6,39),(39,8,58),'Head');bone('Nape',(0,19,57),(0,18,101),'Head')
 pair('Temple.L',(20,-18,48),(23,-13,76),'Head')
 def lock(path,normal=(0,-1,0),j=0,full=.48,motion=None,amount=.7,n=9,steps=2,ol=.32):
  # Swept, asymmetrically shaded blades. Normals face away from the skull.
  n=min(n,7 if j!=2 else 6)
  if path[0][2]>=55 or (normal[1]==1 if type(normal[1])!=tuple else False): steps=1
  if motion in ("Crown","Fringe"):n=9
  a=samples(path,steps);prev=None;rows=[];start=m.mark()
  for i,(*p,w) in enumerate(a):
   t=i/(len(a)-1);tangent=unit(a[min(i+1,len(a)-1),:3]-a[max(0,i-1),:3])
   nf=unit(normal if np.ndim(normal)==1 else mix(normal[0],normal[1],t))
   across=unit(np.cross(tangent,nf))
   if prev is not None:
    axis=unit(prev-tangent*(tangent@prev))
    if axis@across<0:across*=-1
    across=unit(mix(across,axis,.44))
   prev=across;outv=np.cross(across,tangent)
   w=max(.082,w);wt0='Head' if not motion else ('Head',motion,ease((t-.17)/.76)*amount)
   row=[]
   for g in range(n):
    phi=pi*2*(g/n-.5)
    x=sin(phi);d=cos(phi);dep=d*w*full
    row.append(m.v(A(p)+across*x*w+outv*dep,wt0))
   rows.append(row)
  joins(m,rows,'lock'+str(j),caps=['27121f','1b111b'])
  def mod(i,p,d):
   return d*min(1,((len(rows)*n-1-i+start[0])//n+.07)*.78)
  m.hull(start,ol,'1c101b',override=mod)
 # fill the skull under the bangs and soften the crown
 rings(m,[(0,-12,32,9,10),(0,-10,39,17,18),(0,-8,46,21,23.3),(0,-7,50.5,22,25.7),(0,-6,54.1,22,25.5)],h,['421f30','281420','23101d','301824'],n=20,func=lambda p,a,j:p+Z*(abs(sin(a))*j*2),caps=['381e2a','291520'])
 def fore(points,**kw):
  lock([((x-1590)*.218,y,T(z),r*.218) for x,z,y,r in points],**kw)
 # narrow nape tips
 for sign in [-1,1]:
  for k in range(4):
   x=sign*(4.2+k*4.15);yt=26-k*3.4
   lock([(x*.7,yt-2,69,5),(x,yt,83,6),(x*.93,yt-4,93-k*.65,3.5),(x*1.07,yt-8,99.6-k*1.63,.07)],(sign*.3,1,.24),2,.66,'Nape',.57,7,2,.22)
  # pieces behind ear, side burns
  for a in [
   [(22,6,56,6.4),(24.5,13,69,7),(25.8,15,79,3),(24.5,14,85,.09)],
   [(19,7,63,6),(21,9,77,5),(19.7,10,88,2.6),(22,12,93,.1)],
   [(19,-8,52,4),(23,-11,59,4.5),(22.8,-12.5,67,2.8),(21,-14,75,.1)],
   [(23,2,52,7),(27,5,61,6),(31,10,66,3.5),(32,13,70,.09)],
   [(15,13,62,7),(21,18,69,7),(24,24,76,4.2),(23.5,28,81,.09)]]:
   lock([(sign*x,y,z,w) for x,y,z,w in a],(sign*.68,-.66,0),2,.63,'Temple.L' if sign>0 else 'Temple.R',.64,8,2,.26)
 # back feather groups
 def back(p,j=1,nf=(0,1,0),**kw):lock(p,nf,j,**kw)
 back([(-6,-1,29,6),(-2,20,37,12),(3,31,56,13),(1,32,70,12),(0,26,88,4),(-1,19,99,.04)],2,full=.67,motion='Nape')
 for sign in [-1,1]:
  back([(sign*6,11,36,6),(sign*18,21,53,10),(sign*17,29,66,9),(sign*12,27,79,5),(sign*15,21,91,.1)],2,(sign*.48,1,0),full=.74,motion='Nape')
  back([(sign*6,10,36,7),(sign*18,25,46,10),(sign*23,27,60,10),(sign*26,27,67,6),(sign*31,29,74,.1)],1,(sign*.48,1,0),full=.77,motion='Nape')
  back([(-7,0,32,3),(sign*12,9,32,7),(sign*22,18,43,9),(sign*24,21,57,7),(sign*25,19,68,.08)],1,(sign*.7,1,-.4),full=.81)
 back([(-9,3,30,4),(-13,16,37,8),(-14,28,53,10),(-10,34,64,7),(-9,34,75,.06)],1,(-.32,1,-.1),full=.65)
 back([(-8,6,31,4),(-1,19,35,9),(7,30,49,10.5),(9,37,59,9),(4,38,71,4.5),(6,32,79,.05)],0,(0,1,-.14),full=.73)
 back([(-8,6,30,3),(-4,23,35,9),(-4,34,48,9),(-5,38,60,6),(0,38,69,.07)],1,(-.18,1,0),full=.57)
 back([(-9,1,31,5),(-17,16,35,7),(-20,23,45,6),(-21,28,54,4),(-20,27,63,.03)],0,(-.4,1,-.5),full=.52)
 back([(-7,4,30,2),(8,14,32,8),(20,21,43,10),(29,26,45,6),(35,29,42,2.5),(38,30,37,.06)],1,(.43,1,-.56),motion='Sail',full=.65)
 # extra sweep to join the flow over the crown into the back locks
 back([(-10,-13,34,2),(-8,-4,30,7),(-4,11,29.1,10),(-2,21,36,9),(1,28,46,4),(0,32,55,.06)],0,(-.34,.49,-.83),full=.6)
 back([(-8,-11,32,1),(-13,3,31,6),(-17,17,35,7),(-18,23,42,4),(-19,29,51,.01)],1,(-.54,.49,-.83),full=.58)
 # side fans
 lock([(-9,-17,35,4),(-17,-10,38,8),(-23,3,40,8),(-27,16,45,7),(-30.5,22,54,5),(-30,25,62,.1)],(-1,-.25,-.4),1,.65,'Temple.R')
 lock([(-11,-16,35,3),(-21,-8,41,8),(-25,5,53,8),(-30,16,61,5.6),(-34,23,60,2.7),(-36.5,26,56,.08)],(-1,-.14,-.25),1,.64,'Temple.R')
 lock([(-7,-13,33,4),(8,-10,33,7),(22,1,39,9),(26,14,50,11),(30,29,55,9),(33,40,55,5),(32,47,50,.08)],(1,.1,-.3),1,.75,'Sail')
 lock([(6,-11,34,5),(20,0,39,10),(25,15,46,9),(29,31,47,6),(31,42,43,4),(30,44,36,.07)],(1,.34,-.3),0,.62,'Sail')
 lock([(9,-13,39,4),(21,-6,45,9),(28,8,53,10),(27,22,64,8),(27,31,68,5),(28,39,67,2),(28,43,63,.01)],(1,.34,-.25),1,.81,'Sail')
 # silhouette of the portrait, from under-layers towards the viewer
 fore([(1560,114,-14,12),(1630,90,-11,46),(1709,130,-4,39),(1758,161,4,24),(1792,150,10,11),(1799,116,13,.2)],normal=(.29,-1,-.17),j=1,full=.8,motion='Sail')
 fore([(1640,116,-16,28),(1693,166,-10,39),(1753,188,0,29),(1793,200,7,13),(1810,229,12,.25)],j=2,full=.84,motion='Sail')
 fore([(1658,149,-16,21),(1705,200,-11,42),(1746,233,-6,30),(1774,250,-3,16),(1794,253,0,7),(1809,242,4,.22)],j=2,full=.79,motion='Sail')
 fore([(1674,166,-19,21),(1712,211,-14,36),(1741,253,-8,24),(1750,287,-2,10),(1745,310,3,.03)],j=2,full=.8,motion='Sail')
 fore([(1525,132,-19,20),(1481,149,-16,32),(1456,201,-10,34),(1444,242,-7,20),(1434,258,-5,.14)],j=1,full=.86,motion='Temple.R')
 fore([(1493,181,-13,18),(1468,223,-10,29),(1457,262,-5,19),(1433,280,0,8),(1415,279,3,.1)],j=2,full=.72,motion='Temple.R')
 fore([(1531,123,-24,10),(1490,120,-18,29),(1443,127,-9,16),(1424,117,-6,10),(1423,101,0,4.8),(1430,88,4,.1)],j=1,full=.64,motion='Temple.R')
 fore([(1533,129,-24,5),(1491,125,-19,19),(1446,135,-14,16),(1419,150,-10,9),(1405,171,-7,4),(1409,181,-5,.1)],j=0,full=.71,motion='Temple.R',steps=3)
 fore([(1530,135,-23,6),(1479,148,-24,25),(1446,174,-21,23),(1414,194,-15,14),(1392,192,-12,6),(1381,182,-10,.1)],j=1,full=.78,motion='Temple.R',steps=3)
 fore([(1530,132,-25,9),(1494,150,-25,23),(1468,186,-22,23),(1427,209,-17,16),(1407,228,-11,10),(1403,248,-6,4),(1410,257,-4,.1)],j=0,full=.65,motion='Temple.R')
 fore([(1525,138,-27,13),(1490,166,-28,22),(1464,204,-25,21),(1459,236,-21,12),(1443,254,-17,.1)],j=1,full=.87,motion='Temple.R')
 # locks cupping temples
 fore([(1524,137,-30,8),(1502,172,-31,17),(1490,212,-29,15),(1492,252,-26,11),(1500,274,-25,6),(1515,291,-24,.1)],j=1,full=.8,motion='Temple.R')
 fore([(1618,139,-26,11),(1659,175,-27,24),(1681,217,-21,19),(1677,261,-20,10),(1669,279,-21,5),(1655,291,-23,.1)],j=1,full=.7,motion='Temple.L')
 # crown waves
 fore([(1530,118,-16,13),(1553,77,-10,23),(1590,55,-8,15),(1654,65,-1,14),(1690,67,13,10),(1710,51,17,5),(1715,38,20,.1)],normal=(.18,-1,-.32),j=0,full=1.46,motion='Crown',steps=3)
 fore([(1524,121,-22,7),(1570,92,-18,23),(1623,86,-12,23),(1678,96,-5,22),(1723,107,4,10),(1746,128,11,.12)],normal=(0,-1,-.38),j=0,full=1.18,motion='Sail')
 fore([(1533,110,-24,8),(1572,90,-23,19),(1634,106,-20,28),(1695,135,-12,24),(1732,135,-5,15),(1758,119,0,7),(1765,94,5,.12)],j=1,full=.92,motion='Sail')
 fore([(1534,115,-22,9),(1570,104,-27,21),(1620,120,-27,25),(1660,149,-20,22),(1705,163,-15,10),(1749,154,-11,.1)],j=0,full=.86,motion='Sail')
 # split tips escaping the fuller clumps
 fore([(1675,172,-17,10),(1731,187,-11,12.8),(1776,205,-4,9),(1799,225,2,3.4),(1802,242,5,.01)],j=1,full=.91,motion='Sail',n=6,steps=3)
 fore([(1486,172,-15,8),(1443,218,-12,12),(1427,246,-8,5.4),(1436,266,-3,.02)],j=1,full=1,motion='Temple.R',n=6,steps=3)
 fore([(1684,204,-12,9),(1721,236,-8,20),(1748,269,-2,10),(1750,293,2,5),(1741,311,5,.1)],j=2,full=.92,motion='Sail',n=6,steps=3)
 # summer tufts at the part
 fore([(1535,139,-27,7),(1521,109,-20,15),(1485,87,-15,14),(1475,67,-10,10),(1485,53,-4,5),(1505,47,1,.08)],j=0,full=1.23,motion='Crown',steps=3)
 fore([(1532,124,-26,7),(1517,89,-23,14),(1518,56,-17,13),(1536,32,-11,8.5),(1557,22,-7,4.6),(1575,24,-4,.1)],normal=(-.05,-1,-.2),j=3,full=1.25,motion='Crown',steps=3)
 # Roots and fringe
 fore([(1539,163,-25,32),(1542,138,-29,35),(1577,136,-28,24),(1610,160,-27,17),(1617,194,-25,.1)],j=2,full=.58)
 fore([(1535,157,-33,.15),(1521,137,-34,11),(1516,157,-35,15),(1514,189,-35,12),(1519,213,-37,6),(1530,235,-36,.05)],j=0,full=.67,motion='Fringe',amount=.35,steps=3)
 fore([(1530,121,-30,6),(1555,112,-34,14),(1592,132,-32,23),(1650,155,-30,24),(1687,160,-25,21),(1715,148,-22,11),(1735,119,-17,.1)],j=0,full=.82,motion='Sail')
 fore([(1546,109,-30,9),(1589,136,-35,19),(1644,173,-31,20),(1701,190,-24,17),(1744,207,-18,11),(1769,237,-15,.06)],j=1,full=.81,motion='Sail')
 fore([(1547,117,-29,9),(1591,145,-35,16),(1635,187,-32,19),(1691,215,-25,16),(1720,248,-20,.1)],j=1,full=.66,motion='Temple.L')
 fore([(1533,132,-34,5),(1548,108,-36,13),(1580,145,-38,20),(1624,194,-35,18),(1673,236,-28,.05)],j=3,full=.72,motion='Fringe',amount=.36,steps=3)
 fore([(1534,126,-36,3),(1545,109,-37,10),(1576,158,-38,15),(1594,221,-36,14),(1597,255,-34,7),(1611,277,-31,.05)],j=1,full=.61,motion='Fringe')
 fore([(1534,131,-38,.03),(1548,108,-39,9),(1580,161,-40,12),(1594,213,-40,13),(1593,251,-38,8),(1574,276,-35,.06)],j=0,full=.67,motion='Fringe',steps=3)
 fore([(1534,134,-37,1),(1547,106,-39,8),(1562,148,-41,10),(1568,197,-39,6.5),(1566,219,-38,3.4),(1559,243,-36,.1)],j=0,full=.53,motion='Fringe',steps=3)
 # Reprofile the locks that cross the ears and direct the crown up and back.
 for obj in (hair,out):
  for k,(p,ww) in enumerate(zip(obj.p,obj.w)):
   if obj is out and k<sum(1 for _ in head.p):continue
   x,y,z=p
   if abs(x)>20 and -20<y<17 and 58<z<93:
    fac=ease((abs(x)-20)/4)*ease((z-58)/16)*ease((93-z)/8)
    p[1]+=9.2*fac*ease((y+17)/6)*ease((17-y)/9)
    if y<-12:p[1]-=1.4*fac
   if z<47:
    p[2]+=.6*ease((21-abs(x))/12)*ease((y+9)/20)*ease((47-z)/14)
 for obj in (head,hair,out):
  for p,w in zip(obj.p,obj.w):
   if obj==out and ('Neck' in w or 'Chest' in w): continue
   if p[1]>0 and p[2]<89:p[1]-=5*ease((p[1]-12)/28)
   
