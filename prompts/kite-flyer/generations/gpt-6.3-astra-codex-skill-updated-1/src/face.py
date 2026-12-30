from geo import *
# head measured from the large portrait, in 4.47 artwork units per body unit
H=4.46
def z(y):return 69+(y-249)/H
def face():
 use('Portrait')
 # v, half-breadth, front, back, temple, bridge, slope around chin
 profile=A([
 (28,9,-8,14,3,0,0),(32,16,-19,23,3,0,0),(40,21,-27,29,3,0,0),
 (49,22.65,-30.8,31,3,0,0),(56,22.5,-31.55,31,3,0,0),(62,22.25,-31.5,30,3,0,0),
 (65,22,-31.3,29,3,0,0),(68,21.8,-30.55,28.5,3,0,0),(71,21.64,-30.25,28,3,.65,0),
 (75,21.3,-30.35,27,3,3.1,0),(79.55,20.8,-30.95,25,3,7.35,0),
 (80.5,20.63,-31.25,24,3,6.3,0),(82.5,20.18,-31.6,23,3,3.4,0),
 (84.5,19.78,-31.8,21,3,.55,0),(86.8,19.23,-32.65,19,2,.02,0),
 (89,18.6,-32.5,16,1,0,.12),(90.5,18.05,-31.9,14,.5,0,.28),(92,17.3,-31.25,12,-.4,0,.62),
 (94.4,15.28,-30.95,9,-3,0,1.35),(98,11.65,-30.75,4,-8,0,3.1),(101.4,7.65,-30.65,-2,-13,0,5),
 (103.4,5.15,-29.8,-9,-18,0,5),(104,3.4,-27.8,-18,-23.5,0,2)])
 a=A([0,.047,.112,.19,.29,.405,.52,.63,.73,.826,.9,.96,.991,1])
 def row(q):
  v,r,f,b,t,h,sl=q
  def front(u):
   # broad cheek plane rounding into temples
   return (r*u, f+(t-f)*(1-(1-u**2)**(.59+.15*np.exp(-((v-89)/3.75)**2))) -h*np.exp(-((u/.156)**2)),v-.025*sl*u**3)
  right=[front(u) for u in a]
  right.extend([(r*cos(w),t+(b-t)*sin(w),v-sl*(.025+1.62*sin(w))) for w in np.arange(1,6)*pi/10])
  return right+[(-x,y,v) for x,y,v in right[-2:0:-1]]
 rows=A([row(q) for q in profile])
 def at(x,v):
  x=abs(x)
  j=max(0,min(len(profile)-2,np.searchsorted(profile[:,0],v)-1));r,s=rows[j,:len(a)],rows[j+1,:len(a)]
  t=(v-profile[j,0])/(profile[j+1,0]-profile[j,0])
  def lerp(R):return np.interp(x,R[:,0],R[:,1])
  return float(mix(lerp(r),lerp(s),t))
 # continuous jaw shadow
 def shade(i,j):
  if j>=15 and (13<=i<23):return sk3
  if (12<=i<=23 and j>=6):return 'eb9e77'
  if j>=21 and 11<=i<=24:return sk2
  return skin
 grid(rows,'Head',shade,np.repeat([.55 if v<83 else .71 for v in profile[:,0]],len(rows[0])),True,(skin,sk3),ic='361919')
 # face graphics follow cheeks in depth
 def pt(x,y,off=.22):return (x/H,at(x/H,z(y))-off,z(y))
 # fine edge of sideburn shadow on cheek
 for sign in (1,-1):
  P=[]
  for x,v in [(18.8,70),(18.35,75),(17.8,79.4),(16.3,82.4)]:
   P.append([(sign*x,at(x,v)-.07,v),(sign*(x+.25),at(x+.25,v)-.07,v)])
  grid(P,'Head','d88965',loop=False,flip=sign>0)
 def patch(seq,c,d=.22,bone='Head'):
  # each row x, y-top, y-bottom
  P=[[pt(x,hi,d),pt(x,lo,d)] for x,hi,lo in seq]
  grid(P,bone,c,loop=False,flip=seq[-1][0]>seq[0][0])
 def stroke(points,c,d=.22,bone='Head',n=0):
  if n:points=spline(points,n)
  patch([(x,y-w/2,y+w/2) for x,y,w in points],c,d,bone)
 for s,suf in ((1,'.L'),(-1,'.R')):
  def mir(seq):return [(s*x,*ys) for x,*ys in seq]
  # amber eye
  eye='Eye'+suf;lid='Lid'+suf
  def lidtop(x):return 242.5+0.007*(x-44)**2-.08*(x-44)
  def lidlow(x):return np.interp(x,[23,33,44,56,65,73,78],[252,254.4,255.6,255.5,254,249,244.5])
  xs=[23,28,34,40,46,52,58,64,70,75,78]
  patch(mir([(x,lidtop(x)-1.5,lidlow(x)) for x in xs]),'fff5e3',.29)
  patch(mir([(x,lidtop(x)-.4,mix(lidtop(x),lidlow(x),.32)) for x in xs]),'cfbfae',.34)
  def iris(cx,cy,rx,ry,col,d,n=11):
   seq=[]
   for x in np.linspace(cx-rx+.01,cx+rx-.01,n):
    h=ry*sqrt(max(0,1-((x-cx)/rx)**2))
    seq.append((x,max(239.8,cy-h),min(255.6,cy+h)))
   patch(mir(seq),col,d,eye)
  iris(49,246,10,11.7,'291312',.43)
  iris(49,246,8.4,10.3,'a24511',.49)
  iris(49,251,7.5,4.6,'e48827',.55)
  iris(49,246,4.35,6.6,'20131a',.6)
  iris(53.4 if s==1 else 44.6,246.7,1.97,1.83,'fffce4',.66,6)
  # separate mobile upper lid, hides iris when slid down
  across=[20,26,32,39,46,53,60,67,73,78,82]
  top=[251,247,244,242,241,240.7,240.9,241.6,242.6,244,244.5]
  def blink(x):return weight('Head',lid,(lidlow(x)-np.interp(x,across,top)+1.15)/16)
  P=[[pt(s*x,228,.73),pt(s*x,y+1,.79)] for x,y in zip(across,top)]
  grid(P,[k for x in across for k in ('Head',blink(x))],skin,loop=False,flip=s>0)
  patch(mir([(x,y-h,y+k) for x,y,h,k in zip(across,top,[.15,1.35,2,2,2.45,2.8,3.1,3.55,3.75,2.3,.1],[.3,1.2,2,3,3.25,3.48,3.48,2.54,1.7,1,.1])]),'190f12',.94,[blink(x) for x in across for _ in range(2)])
  stroke(mir([(18,255,.2),(27,250,1.05),(32,249,.15)]),sk3,.86)
  stroke(mir([(57,255,.2),(65,254,1.1),(74,248,1.55),(78,245,.3)]),sk4,.8)
  stroke(mir([(19,261,.05),(26,258,.86),(30,257,.1)]),sk2,.46)
  # brows
  patch(mir([(12,243,243.5),(17,232,242),(28,229,240),(41,225,236),(55,221,231),(64,221,230),(75,227,235),(82,237,238)]),'1e1117',1.08,'Brow'+suf)
  patch(mir([(16,239,239.1),(19,233,240),(36,228,235),(57,223,229),(65,223,228),(76,230,231)]),'352129',1.38,'Brow'+suf)
 # nose
 patch([(-12,309,310),(-8,305,312),(-4,306,316),(0,309,319),(4,306,316),(8,305,312),(11,309,310)],'bf7556',.19)
 for s in [-1,1]:stroke([(s*3,312,.25),(s*5,310,2.35),(s*9,310,.25)],'572a21',.28)
 # narrow bridge stroke
 ridge=[]
 for v in [271,276,284,292,296,300,305,309,312,315]:
  slope=1-(abs(v-302)/32)**2
  ridge.append([pt(.55,v,.22),pt(.56+1.45*slope,v,.23)])
 grid(ridge,'Head','a05b40',loop=False)
 stroke([(-4.5,296,1),(-3,298,5),(-2,298,1)],'ffe9bb',.25)
 # smile, lower edge carried by jaw
 lip=[(-40,335.9,1.5),(-37,337.1,2.65),(-31,338.5,1.75),(-23,338.6,1.55),(-11,338,1.65),(0,338.7,1.6),(11,338,1.65),(23,338.4,1.6),(31,337.9,1.65),(37,336.1,2.65),(40,334.6,1.3)]
 patch([(x,y-w*.5,y+w*.5) for x,y,w in lip],'4d2018',.4,[k for x,*_ in lip for k in ('Head',weight('Head','Jaw',1-(x/40)**4))])
 stroke([(-16,351,.1),(-8,354,4.9),(0,355,6.2),(7,354,5),(16,351,.15)],'b76f53',.27,'Jaw')
 # ears, shell with antihelix
 e=Tile(532,12,210,304,'ffbf91',45,80)
 e.poly('b3684c',(3,72),(3,12),(23,1),(38,10),(44,46),(28,63),(19,77))
 e.poly('ffca9a',(7,53),(14,19),(35,4),(42,34),(41,12,23,1,15,15),(5,25))
 e.poly('7f3e2d',(9,41),(22,14),(36,6,35,21,36,33),(31,21,27,20,23,27),(28,36),(29,48,20,52,16,54),(24,38),(20,32))
 e.poly('f8af7d',(10,65),(27,50),(30,41),(28,32),(35,37),(28,53,16,59,13,65))
 e.poly('ffca99',(6,59),(12,55),(15,38),(23,32),(23,42),(17,56),(11,60))
 e.line('54291d',1.4,(7,56),(13,53,11,35,23,30));e.line('54291d',1.15,(23,21),(33,11,37,23,36,32))
 for s in [-1,1]:
  ed=A([(1,38),(6,17),(16,5),(26,1),(35,4),(42,17),(43,36),(41,47),(33,59),(22,72),(13,77),(6,75),(1,65)])
  P=[];uv=[]
  for fac,dep in [(.16,-2.15),(.79,-2.6),(1,-1.2),(.92,1.4),(.35,2.7)]:
   row=[];U=[]
   for u,v in (ed-[21,39])*fac+[21,39]:
    row.append((s*(18.5+u*.214),-3.7+u*.329+dep,z(246+v)))
    U.append(e(u,v))
   P.append(row);uv.append(U+[U[0]])
  grid(P,'Head',skin,.38,True,(sk2,sk2),s>0,uv=uv)
