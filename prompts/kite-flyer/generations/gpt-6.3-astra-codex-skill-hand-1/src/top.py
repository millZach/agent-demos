from core import *
sys.path.append('~/.agents/skills/blender-game-assets/hands')
import hands
SHAPE=.49
def armature():
 for s,suf in sides:
  bone('Clavicle'+suf,(s*12,1,137),(s*66,1,156),'Chest')
  bone('UpperArm'+suf,(s*66,1,156),(s*107,6,228),'Clavicle'+suf)
  bone('Forearm'+suf,(s*107,6,228),(s*148,-11,313),'UpperArm'+suf)
  bone('Hand'+suf,(s*148,-11,313),(s*169,-17,354),'Forearm'+suf)
def torso_w(d):
 if d>227:return wmix('Spine','Pelvis',sm(d,242,308))
 return wmix('Chest','Spine',sm(d,172,225))
def tee():
 g=Geo('05   Knit undershirt','Chest',.65)
 P=[(118,0,0,28.4,30),(120,0,0,30,32),(126,0,0,36,35.2),(150,0,0,54,44),(169,0,0,56,49.2),(193,0,0,55,47),(215,0,-1,51,44),(246,0,-2,50,41),(267,0,-2,49,39),(274,0,-1,49,38),(278,0,-1,52,40),(283,0,-1,51,39),(289,0,-1,48,36),(299,0,-1,47,35)]
 def mod(j,i,t,p):return p-back(sm(j,1,3)*sm(j,10,7)*max(0,p[1])*.19)+dz(sm(cos(t),0,1)*sm(j,4,0)*(15+3*cos(t*2))+(sin(4*t)*2+cos(t)*1)*sm(j,7,11))
 R=g.body(P,lambda j,i:'shirt' if j==0 else 'shirtpaint',20,weight=lambda j,i,t,p:torso_w(p[2]),shape=.91,angle=-pi,modify=mod,cap=(None,'shirt'),coord=lambda j,i,t,p:(t*40,p[2]))
 g.build()
def jacket():
 g=Geo('06   Flight jacket','Chest',.66)
 for s,suf in sides:
  # Shoulder loop starts atop shoulder and passes under arm.
  F=[(79,0,134),(75,16,138),(70,27,149),(66,31,166),(63,27,181),(61,17,192),(60,0,200)]
  T=[(57,0,216),(58,0,235),(60,0,252),(62,0,266),(61.5,0,268)]
  A0=[(27,0,117),(19.6,26,126.5),(17.45,41,140),(18.8,53,161),(18.9,54,178),(18.6,53,190),(18.5,52,200),(18.6,50,216),(18.9,49,235),(19,48.5,252),(19,48,266),(19,47.6,268)]
  B0=[(27,0,117),(0,31.9,119.6),(0,40.7,133),(0,47,161),(0,48,178),(0,47,190),(0,46,200),(0,43,216),(0,42,235),(0,43,252),(0,44,266),(0,43,268)]
  def shoulder_w(x,z):
   w=torso_w(z)
   e=sm(x,27,78)*sm(z,220,155)
   return wmix(w,wmix('Clavicle'+suf,'UpperArm'+suf,.48),e)
  parts=[];edge=[]
  for u,pts,name in [(-1,A0,'jacket'),(1,B0,'backcoat')]:
   rows=[];tc=[]
   for j,((x,y,d),(X,Y,D)) in enumerate(zip(pts,F+T)):
    R=[];U=[]
    for i,a in enumerate(([0,.19,.38,.6,.8,.93,1] if u<0 else [0,.24,.48,.70,.86,.957,1])):
     if (j==0 or i==6 and j>=6) and parts:
      v=parts[0][j][i]
     else:
      x1=x+(X-x)*a
      y1=y+(Y-y)*(a**2.6 if j<6 else 1-(1-a**2.05)**.55)
      if j==1:y1+=5*sin(pi*a)
      if j==2:y1+=2.6*sin(pi*a)
      d1=d+(D-d)*a**(1.7 if j>0 else .89)
      if j>=7:d1+=sin(3*a)*.8
      v=g.v((x1*s,y1*u,d1),shoulder_w(x1,d1))
     R.append(v)
     U.append((([0,11,23,38,53,68,84] if u<0 else [0,18,36,51,67,82,99])[i]*(1 if u<0 else s),([115,127,141,161,178,190,200,216,235,252,266,268][j]+(4*a if j==3 else 0))))
    rows.append(R);tc.append(U)
   parts.append(rows)
   g.join(rows,name,tc,False,u*s>0)
  front,backp=parts
  hem=front[-1]+backp[-1][-2::-1]
  def inner(v):
   x,y,z=g.V[v]
   return g.v((x*.936,y*.92,z-.7),g.W[v],.36)
  g.join([hem,[inner(v) for v in hem]],'rust',close=False,flip=s<0)
  # solid placket turns the corner inside the jacket.
  Fedge=[r[0] for r in front]
  def rollin(v):
   x,y,z=g.V[v];return g.v((x+s*.65,y+3,z),g.W[v],.45)
  turned=[rollin(v) for v in Fedge]
  g.join([Fedge,turned],'seam',close=False,flip=s<0)
  g.join([turned,[g.v(g.V[v]+A([s*(5 if j>0 else -2),4,7*sm(j,3,0)]),g.W[v]) for j,v in enumerate(turned)]],'rust',close=False,flip=s<0)
  # arm opening
  start=[r[-1] for r in backp[:7]]+[r[-1] for r in front[5:0:-1]]
  def roll(rows,diameter,cuff=False):
   R=[start] if not cuff else []
   heights=[0] if not cuff else []
   for j,(x,y,z,a,b,tilt,v) in enumerate(rows):
    rr=[]
    for i in range(12):
     t=pi*i/6
     q=cos(t);r=sin(t)
     wrinkle=.55*sin(4*t+.7*j)*sm(j,1,4)
     if not cuff and j in (2,3,5):wrinkle+=1.25*sin(t*3+2*j)
     x1=x+cos(tilt)*q*(a+wrinkle)
     d=z-sin(tilt)*q*(a+wrinkle)+.6*sin(t*3+j*.5)
     y1=y+r*(b+wrinkle)
     w=wmix('UpperArm'+suf,'Forearm'+suf,sm(v,70,115)) if not cuff else wmix('UpperArm'+suf,'Forearm'+suf,.68+.3*sm(v,0,28))
     if not cuff and j<2:w=wmix(shoulder_w(abs(g.V[start[i]][0]),g.V[start[i]][2]),w,.65 if j==0 else .87)
     rr.append(g.v((x1*s,y1,d),w))
    R.append(rr);heights.append(v)
   name='roll' if cuff else 'sleeve'
   R=[row[6:]+row[:6] for row in R]
   g.join(R,name,lambda j,i:((i-6)*diameter/12,heights[j]),flip=s<0,caps=('rust','rust') if cuff else (None,'rust'))
  roll([(78,2,167,24.5,30,.78,24),(86,4,182,24.4,28,.6,46),(90,5,189,26.5,29.5,.54,54),(93,5,196,25,27,.54,63),(98,5,205,28,30,.45,74),(100,5,213,25.5,26,.44,85),(105,5,218,22,23,.42,94),(108,5,225,22,23,.45,105)],190)
  roll([(103,5,216,22,23,.47,.6),(104,5,217,25.2,25.2,.47,3),(106,5,220,26.5,26.5,.47,7),(109,5,226,25,25,.46,13),(111,4,231,26.4,25.9,.48,20),(112,4,234,25.5,25.2,.5,24),(113,4,236,23,23,.5,27),(112,4,234,19,18,.5,29.6)],180,True)
 g.build()
def collar():
 g=Geo('07   Stand collar','Chest',.59)
 for s,suf in sides:
  rings=[];coords=[]
  for j,(rx,ry,dy,u) in enumerate([(28,32,20,24),(32,35,1,0),(33.3,36,0,.25),(34,36.5,.85,1),(32.2,38.8,16.45,19),(31.8,38.9,18,23.75),(28,32,20,24)]):
   R=[];U=[]
   for i in range(12):
    t=.54+(pi-.54)*i/11;x=sin(t)*rx;z=104.7+dy+sm(cos(t),-.86,.99)*16.9+sin(t)*1.05
    y=1.8-cos(t)*(ry+(7+dy*.24)*sm(cos(t),0,.9))
    if i==0:
     x,y=[(19.5,-34.5),(17.75,-32.9),(17.9,-34.5),(18.1,-35.8),(18.9,-41.1),(19.2,-41.8),(19.5,-34.5)][j]
    if j in (0,5,6) and i>1:z+=2.5*sm(i,1,5)
    R.append(g.v((s*x,y,z),l=.205 if j in(0,5,6) else .39 if j==4 else .57))
    U.append((98*i/11,u))
   rings.append(R);coords.append(U)
  g.join(rings,lambda j,i:'rust' if j==0 else 'collar' if j in (2,3,4) else 'seam',coords,False,s<0)
  g.face([r[0] for r in rings[:-1]],'seam',flip=s<0)
  # inner collar facing
  inner=[]
  for i,v in enumerate(rings[0]):
   x,y,z=g.V[v];inner.append(g.v((x*.62,y*.67,z-5.55),l=0))
  g.join([rings[0],inner],'rust',close=False,flip=s>0)
 g.build()
def arms():
 g=Geo('08   Forearms & hands','Head',.45)
 for s,suf in sides:
  wrist=A([148*s,-11,313])
  V=unit([.491*s,-.159,1]);palm=unit([-.13*s,-1,-.09])
  H=hands.build(suf[-1],wrist*[1,1,-1],V*[1,1,-1],palm*[1,1,-1],89.75,shape=SHAPE,finger_length=1.075,finger_width=.955)
  for n,(h,t,z) in H['bones'].items():
   if n[-1].isdigit():bone(n+suf,h*[1,1,-1],t*[1,1,-1],('Hand' if n[-1]=='1' else n[:-1]+str(int(n[-1])-1))+suf,z)
  vs=[g.v(p*[1,1,-1],{k+suf:float(w[i]) for k,w in H['weights'].items() if w[i]>1.e-5},.445) for i,p in enumerate(H['verts'])]
  for f,tc in zip(H['faces'],H['uv']):g.face([vs[i] for i in f],'HAND',tc)
  ring=[vs[i] for i in H['ring']]
  # order by hand topology so arm shares vertices and has no wrist seam
  pts=A([g.V[i] for i in ring]);mid=pts.mean(axis=0)
  T=unit(mid-A([107*s,6,228]));X=unit(np.cross(back(1),T));Y=unit(np.cross(T,X))
  angles=np.unwrap(np.arctan2((pts-mid)@Y,(pts-mid)@X))
  if angles[-1]<angles[0]:
   ring.reverse();angles=angles[::-1]
  # align UV origin with underside of forearm
  offset=np.argmax(np.sin(angles))
  ring=ring[offset:]+ring[:offset];angles=np.unwrap(np.roll(angles,-offset))
  R=[];U=[]
  for j,(x,y,d,r,b,v) in enumerate([(107,5,225,17.3,17,0),(111,4,232,17.5,17.7,6),(114,2,239,18.1,18.4,12),(118,0,247,18.6,18.7,20),(123,-2.5,257,17.7,17.5,31),(129,-5,268,15,15.3,44),(134,-6,277,13.4,13.7,54),(0,0,0,0,0,68)]):
   if j==7:R.append(ring)
   else:
    rr=[]
    for i,t in enumerate(angles):
     a=interp(sm(j,4,7),i*pi/10+angles[0],t)
     loc=A([s*x,y,d])+cos(a)*r*X+sin(a)*b*Y
     if j==6:loc=interp(.3,loc,g.V[ring[i]]-T*9)
     rr.append(g.v(loc,wmix('UpperArm'+suf,'Forearm'+suf,sm(d,205,236)),.596))
    R.append(rr)
   U.append([((i-10)*6,v) for i in range(21)])
  g.join(R,'forearm',U,caps=('shade',None))
 g.build()
