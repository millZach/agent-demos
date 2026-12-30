from core import *
fac=4.25
def ht(y):return 68.8+(y-248)/fac
def pt(z):return (z-68.8)*fac+248
# height, half width, front, temple, back, frontal roundness, nose depth
profile=[
 (31,12,-17,0,15,.44,0),(40,22,-26,0,23,.55,0),(50,24,-31.6,-1,25,.64,0),
 (57,24.2,-32.3,-2,26,.62,0),(63,23.9,-32.35,-2,26,.6,0),(66,23.6,-31.5,-2,25.7,.58,.6),
 (68.8,23.4,-30.7,-2,25.3,.57,1.6),(71.6,23.1,-31.25,-2,25,.56,2.5),(75.5,22.4,-32.1,-2,24.5,.6,3.1),
 (80.35,21.35,-32.1,-2,23.6,.67,5.45),(82.65,20.85,-32.55,-2,23.1,.69,6.1),(84.2,20.3,-32,-2,22.5,.68,3.55),
 (85.8,19.9,-32.2,-2,21.9,.67,.8),(89.65,18.6,-32.4,-3,20,.68,0),(91.1,17.9,-32.1,-3,19,.67,0),
 (94,15.5,-30.6,-4,18,.64,0),(98.5,10.8,-30.2,-6,16,.58,0),(103.8,5.4,-29.75,-10,15,.51,0),(105.15,3.6,-27.55,-10,14,.5,0)]
xs=[0,.115,.235,.425,.61,.755,.86,.948,1]
def front(x,row):
 z,r,f,y,b,curve,n=row
 return f+(y-f)*(1-(max(0,1-(x/r)**2))**curve)-n*(1-sm(abs(x),.22,4.4))
def surface(x,z):
 row=next((i for i,r in enumerate(profile) if r[0]>=z),len(profile)-1)
 def fy(i):
  r=profile[i];return np.interp(abs(x),np.array(xs)*r[1],[front(w*r[1],r) for w in xs])
 return np.interp(z,[profile[row-1][0],profile[row][0]],[fy(row-1),fy(row)])
def face():
 h=Geo('01   Face & neck','Head',.46)
 jaw=bone('Jaw',(0,-8,84),(0,-30,102),'Head')
 rows=[];coords=[]
 # Deliberately place the last rows of the jaw progressively further towards the chin.
 for j,row in enumerate(profile):
  z,r,f,y,b,curve,n=row
  R=[];U=[]
  for i in range(-8,16):
   k=i if i<=12 else i-24
   if abs(k)<=8:
    a=xs[abs(k)]
    x=copysign(r*a,k);v=front(x,row)
    t=abs(k)/8
    # curve mandible towards the ear
    if z>91:
     v-=(y+11)*ramp(z,91,104)*a*a
    d=z-(max(0,z-91))*a**4*.112-max(0,z-89)*sm(v,-27,0)*.45
    u=x*fac+copysign(14*sm(a,.81,1.),x)
   else:
    t=(abs(k)-8)/4*pi/2
    x=copysign(cos(t)*r,k);v=y+(b-y)*sin(t);d=z-max(0,z-85)*(.47+.41*sin(t))
    u=copysign((r*fac+14)+(178-r*fac-14)*(abs(k)-8)/4,k)
   jawweight=sm(d,90,100)*sm(v,1,-22)*.87
   R.append(h.v((x,v,d),wmix('Head',jaw,jawweight)))
   U.append((u,min(419,pt(d))))
  # front/back seam is at 12, keep UV on the same island
  rows.append(R);coords.append(U+[U[0]])
 h.join(rows,'portrait',coords,caps=('hair',None))
 # throat
 rings=[]
 for j,(z,r,y,b) in enumerate([(83,15.6,3.8,17),(95,17,4,18.5),(102,17,4.8,19.6),(111,17.3,5,20),(119,17.7,5,20.3),(125,21.7,3,26),(131,28,2,33),(137,33,1,36),(141,34,1,36)]):
  R=[]
  for i in range(24):
   t=2*pi*(i-8)/24;d=z+sm(z,116,130)*((cos(t)-1)*4)
   w=wmix('Neck','Chest',sm(z,115,134))
   if z<104:w=wmix(w,'Head',.9*sm(z,105,86))
   R.append(h.v((r*sin(t),y-b*cos(t),d),w,.27))
  rings.append(R)
 # connect at the rear of the jaw
 h.join([r[20:]+r[:20] for r in rings],'throat',lambda j,i:((i-12)*64/12,h.V[rings[j][(i+20)%24]][2]),caps=(None,'shade'))
 # underjaw
 h.face(rows[-1],'shade',flip=True)
 h.build()
 e=Geo('02   Ears','Head',.4)
 ex=Geo('03   Expression','Head')
 for s,side in sides:
  a=np.array([.69*s,.72,-.27]);b=unit(np.array([s*.75,-.78,.1]));D=unit(np.cross(a,b))*(-s)
  center=np.array([24.15*s,5.,74.25])
  R=[];U=[]
  for j,(f,g) in enumerate([(1.7,.92),(.6,1),(-1,1),(-3.7,.7)]):
   rr=[];uu=[]
   for i in range(14):
    t=2*pi*i/14;u=6.5*cos(t)*g;v=9.6*sin(t)*g;rr.append(e.v(center+a*u+b*f+D*v));uu.append((u*1.32,v*1.24))
   R.append(rr);U.append(uu)
  # a cross D = b*s
  e.join(R,'flush',flip=s>0,caps=(None,'shade'));e.face(R[0],'ear',U[0],flip=s>0)
  lid=bone('Lid'+side,(s*9,-30,ht(255)),(s*9,-30,ht(244)),'Head')
  gaze=bone('Gaze'+side,(s*9,-30,ht(248)),(s*9,-36,ht(248)),lid)
  rr=[];uu=[]
  xx=[.15,4,10,16,23,30,39,47,53,58,65.3]
  for j in range(4):
   R=[];U=[]
   for i,u in enumerate(xx):
    yy=[(18.9,11.5,7,5,3.6,2.9,2.8,3.4,4.5,5.4,7.9)[i],(19.5,16.4,12.1,10,8,7,7,8,8,8,8.2)[i],(19.7,18,17,16,14,14,14,13,12,11,8.35)[i],(19.9,19.9,20.3,20.5,21,21,21,19.8,16,12,8.5)[i]][j]
    x=(u+11.6)*s/fac;z=ht(235+yy);y=surface(x,z)-.185
    w=wmix(lid,gaze,sm(u,4,17)*sm(u,55,40))
    R.append(ex.v((x,y,z),w));U.append((u,yy))
   rr.append(R);uu.append(U)
  ex.join(rr,'eye',uu,False,s<0)
 # mouth opening. Rest in a very narrow line, lower edge follows jaw.
 rows=[]
 for k,r in enumerate([0,.12,.38,.64,1]):
  R=[]
  for i,(u,v) in enumerate([(-39,336),(-35,338),(-26,338.45),(-12,337.8),(0,338.45),(14,337.9),(31,338.1),(36,337.5),(39,335.5)]):
   x=u/fac;z=ht(v)+(r-.5)*(.46 if abs(u)<37 else .34);y=surface(x,z)-.27
   R.append(ex.v((x,y,z),wmix('Head','Jaw',r*sm(abs(u),39,19))))
  rows.append(R)
 ex.join(rows,lambda j,i:'smile' if i in [0,7] else ['smile','smile','smile','smile'][j],close=False)
 ex.build();e.build()
def hair():
 g=Geo('04   Hair • crown','Head',.43)
 for s,suf in sides:
  bone('Locks'+suf,(s*19,-14,41),(s*32,-10,66),'Head')
 bone('Fringe',(-9,-26,39),(0,-34,68),'Head')
 bone('Nape',(0,19,57),(0,24,92),'Head')
 def cap(j,i,t,p):
  # pointed hairline rises over the forehead and drops over the nape
  return p+dz(sm(j,2,5)*(10*sm(abs(t-pi),2.9,2.1)+29*sm(abs(t-pi),2.1,.27)+2*(i%2)))
 g.body([(25,0,2,5,7),(29,0,1,18,20),(36,0,0,26,28.5),(42,0,0,29,33),(47,0,.3,29.3,33.2),(50,0,0,26,31.2)],'nape',24,cap=('hair','hair'),coord=lambda j,i,t,p:((i/24-.5)*200,p[2]),modify=cap)
 def lock(path,k=0,out=(0,-1,0),ratio=.56,bind=None,n=6,steps=2,fl=False):
  P=np.array(path,float)
  samples=[]
  for i in range(len(P)-1):
   a,b,c,d=P[max(0,i-1)],P[i],P[i+1],P[min(i+2,len(P)-1)]
   for j in range(steps):
    t=j/steps
    samples.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
  samples.append(P[-1]);samples=np.array(samples)
  T=np.linspace(0,1,len(samples))
  R=[];U=[]
  for j,((x,y,z,r),t) in enumerate(zip(samples,T)):
   center=np.array([x,y,z]);v=unit(samples[min(j+1,len(samples)-1),:3]-samples[max(j-1,0),:3])
   radial=unit(out if len(np.shape(out))==1 else interp(t,*out))
   b=unit(np.cross(radial,v));h=unit(np.cross(v,b))
   if fl:b=-b;h=-h
   R.append([]);U.append([])
   for i in range(n+1):
    a=i*2*pi/n
    p=center+b*(max(r,.075)*cos(a))+h*(max(r,.075)*ratio*sin(a))
    if i<n:R[-1].append(g.v(p,wmix('Head',bind,sm(t,.24,1)*.88) if bind else None,min(.345,.05+r*.09) if k not in (4,5) else 0))
    U[-1].append((i/n*100,t*200))
  g.join(R,'lock'+str(k),U,caps=(None,'ink'))
 # hanging temple locks, behind the ear
 for s,suf in sides:
  def side(path,k=1,out=(1,-.45,0),ratio=.62,bind='Locks'+suf,**kw):
   lock([(x*s,y,z,w) for x,y,z,w in path],k,mirror(out,s),ratio,bind,**kw)
  side([(19,3,45,6),(23,-6,54,7),(24,-10,65,5),(22,-8,74,.1)],4)
  side([(11,14,36,4),(25,14,52,9),(26,15,65,6),(30,18,75,3.4),(27,18,84,.1)],4)
  side([(12,21,41,5),(24,17,57,7),(30,17,68,4),(35,14,76,.13)],3)
  side([(10,17,40,5),(25,24,52,8),(34,20,58,5),(39,18,68,3),(36,17,73,.1)],5)
  side([(14,3,38,6),(28,6,53,9),(35,4,59,5),(43,7,62,2.7),(48,10,58,.11)],1,(.7,-.74,0))
  side([(15,3,42,7),(29,0,51,8),(35,-4,54,4),(41,-4,62,.12)],3,(.7,-.72,0))
  side([(13,-6,35,5),(27,-5,47,8),(35,-3,48,6),(42,0,49,4),(44,5,54,.1)],1,(.55,-.85,0))
  side([(9,19,47,6),(18,22,67,8),(19,20,84,4),(22,17,94,.1)],4,(.84,.57,0),bind='Nape')
  side([(10,12,64,5),(19,16,78,4),(20,11,88,2),(24,8,92,.08)],4,(.93,.35,0),bind='Nape')
 # full, staggered back tiers
 for i in range(-3,4):
  x=i*6
  lock([(x*.5,17,47,4),(x*.95,27-abs(i)*1.7,63,7),(x,27-abs(i)*1.6,80,5.5),(x,24-abs(i)*1.7,91-abs(i)*1.5,3),(x+1.2*sin(i*4),22-abs(i)*1.3,99-abs(i)*2-(i%3)*2,.1)],4,(x*.04,1,0),.74,'Nape',6,1)
 for i in range(-3,4):
  x=i*8.7
  lock([(-9+i*2,6,26,4),(-7+x*.72,24,32+abs(i)*2,9),(x-2,35-abs(i)**2,47,10),(x+3,35-abs(i)**2,63-abs(i)*3,7),(x-1,32-abs(i)**2,80-abs(i)*4,.16)], [1,5,3,0,5,3,1][i+3],(x*.05,1,0),.68,'Nape',6)
 for s,suf in sides:
  for j in range(2):
   lock([(s*7,5,31,4),(s*18,23,39+10*j,8),(s*30,24,48+10*j,7),(s*35,31,51+10*j,3),(s*36,36,47+10*j,.1)],1+j*2,(s*.7,.7,0),.7,'Locks'+suf)
 # crown across to behind the ears
 for s,suf in sides:
  for j in range(3):
   lock([(-10,-17+5*j,32,4),(-5+s*9,-8+6*j,26+j,7),(s*18,1+7*j,28+3*j,8.5),(s*29,9+7*j,36+5*j,7),(s*33,18+7*j,41+5*j,4.4),(s*31,29+6*j,38+4*j,.16)],[1,3,5][j],((s*.5,0,-1),(s*.8,.45,-.2)),.68,'Locks'+suf)
 lock([(-11,-15,32,4),(-12,-8,26,6),(-4,3,23.8,7),(7,14,25.5,7),(11,26,31,6),(7,34,43,.1)],2,((0,-.2,-1),(.2,1,-.35)),.64,'Nape')
 lock([(-11,0,29,2),(1,15,26,6),(17,26,35,8),(17,33,50,5),(13,36,59,.16)],1,((0,0,-1),(.22,1,0)),.65,'Nape')
 # Forehead part. Curls, cowlicks and breaking silhouette strands.
 L='Locks.L';R='Locks.R'
 lock([(-14,-23,40,5),(-8,-16,28,7),(4,-10,23.8,5.6),(14,-5,25.5,4.3),(24,-4,25,2.4),(29,-3,21.2,.1)],0,(0,-1,-.45),1.22,L)
 lock([(-11,-25,42,5),(-7,-23,32,7),(6,-18,28,8),(21,-12,31,6.8),(32,-5,36,4),(37,4,43,.12)],1,(0,-1,-.25),.96,L)
 lock([(-12,-23,39,4),(-7,-22,32,6),(6,-21,30,6.5),(19,-19,34,6.5),(29,-15,42,5),(36,-6,41,3),(41,-2,35,.1)],2,(.35,-1,-.12),.9,L)
 lock([(-10,-28,41,5),(-3,-27,34.5,6),(10,-25,36,6.6),(22,-19,43,6),(36,-12,47,5),(46,-4,44,3),(49,1,38,.1)],1,(.29,-1,0),.74,L)
 lock([(-11,-31,41,4),(-5,-30,37,5.4),(6,-28,40,6),(18,-24,47,7),(29,-19,48,4),(34,-16,44,.13)],0,(.16,-1,0),.73,L)
 lock([(-10,-32,39,4.2),(-3,-32,44,6),(10,-30,52,7),(22,-25,57,5.5),(30,-21,62,2.9),(34,-18,69,.06)],1,(.3,-1,0),.62,L)
 lock([(5,-30,47,3),(14,-30,55,4),(20,-24,63,4),(19,-22,73,2),(15,-23,79,.09)],5,(.3,-1,0),.65,L)
 lock([(5,-25,42,4),(16,-23,53,6),(27,-20,55,4),(34,-15,55,2),(38,-8,59,.09)],1,(.45,-1,0),.67,L)
 lock([(-13,-29,43,4),(-17,-23,38,6),(-25,-15,38,6),(-34,-10,38.8,4),(-38,-6,34,.09)],2,(-.2,-1,-.2),.85,R)
 lock([(-13,-29,42,4),(-21,-26,41,5),(-32,-18,42,5),(-40,-13,45,3),(-44,-10,52,1.5),(-43,-8,55,.09)],1,(-.3,-1,0),.72,R)
 lock([(-14,-28,42,5),(-25,-24,47,7),(-33,-17,55,6),(-37,-12,66,3),(-35,-11,71,.09)],3,(-.43,-1,0),.7,R)
 lock([(-14,-32,43,3),(-20,-30,47,5.3),(-29,-25,54,5),(-39,-19,56,3),(-46,-14,53,.07)],0,(-.24,-1,0),.71,R)
 lock([(-16,-30,44,3),(-24,-27,53,5),(-32,-25,58,3),(-39,-23,66,1.4),(-38,-24,71,.09)],3,(-.17,-1,0),.8,R)
 lock([(-18,-27,48,3),(-24,-26,60,4.5),(-28,-21,68,3),(-33,-18,70,.07)],5,(-.26,-1,0),.65,R)
 lock([(-12,-31,42,3.5),(-17,-32,48,4),(-21,-27,60,4),(-21,-24,72,2.3),(-18,-24,79,.08)],1,(-.1,-1,0),.73,R)
 lock([(-11,-33,44,3.6),(-17,-34,45,3.6),(-18,-34,55,2.9),(-16,-34,63,1.4),(-13,-34,67,.07)],2,(0,-1,0),.74,'Fringe')
 lock([(-15,-28,42,2.6),(-23,-24,34,3),(-24,-20,28,2.3),(-21,-16,24,1),(-18,-12,23,.06)],1,(0,-1,0),.96,R)
 lock([(-13,-28,40,2),(-16,-23,32,3.3),(-15,-19,24,2.7),(-11,-17,18.9,1.7),(-5,-14,17,1),(-3,-12,17.8,.1)],0,(0,-1,0),1.05,'Fringe')
 lock([(-13,-31,43,2),(-10,-35,36.5,3.5),(-6,-35,42,4),(0,-34.6,55,4.3),(.4,-34.6,67,2.3),(-3,-34.6,75.6,.05)],0,(0,-1,0),.9,'Fringe',8)
 lock([(-8,-32,42,3),(-5,-35,51,3),(-4.3,-35,57,1.2),(-7,-34,64,.07)],3,(0,-1,0),.9,'Fringe')
 lock([(-4,-34,50,1),(.2,-35,61,2.3),(1,-35,71,1.4),(4,-34,75.6,.08)],1,(0,-1,0),.85,'Fringe')
 lock([(-8,-35,40,2.1),(-.4,-35,49,4.2),(11,-32,59,3.5),(22,-26,66,.08)],0,(0,-1,0),.7,L)
 g.build()
