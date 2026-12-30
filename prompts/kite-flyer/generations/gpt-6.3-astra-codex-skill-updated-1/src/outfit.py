from geo import *
canvas='eedbc5';fold='a58d77';crease='614632';cloth='f2dfc8';boot='2c4043'
def pants():
 use('Wind pants')
 t=Tile(12,1036,980,694,canvas,264,364)
 t.fill(t.grad([(0,'dbc6ac'),(.07,'f2dfc8'),(.42,'eedcc6'),(.81,'ecdbc6'),(1,'f0ddc4')],(0,0),(0,360)))
 P=t.poly;L=t.line
 P('c4ae95',(0,4),(200,2),(211,22),(147,19),(94,25),(60,19),(0,20))
 # topstitching, fly and star folds
 P('f6e5d0',(1,20),(6,20),(5,57),(0,65));L(fold,.95,(1,15),(0,80));L('977b60',.61,(7,20),(6,55),(3,61),(0,64))
 P('a38a70',(2,61),(15,54),(22,53),(34,49),(12,58))
 P('a69076',(0,68),(32,66),(12,72),(44,95),(8,78),(0,81))
 P('8d765f',(2,71),(28,67),(9,73),(33,86),(8,76),(0,77))
 P('b49b81',(0,72),(6,80),(21,136),(17,127),(32,180),(9,119),(0,105))
 P('a38c74',(0,82),(10,101),(23,146),(12,126),(6,115))
 P('ad967c',(209,59),(170,73),(154,75),(192,80),(200,79))
 P('947c64',(194,74),(225,75),(241,89),(191,94))
 P('89725d',(200,74),(165,76),(199,78))
 P(fold,(199,78),(162,96),(190,83),(185,102),(197,89))
 P(fold,(200,83),(171,163),(194,121),(207,160),(226,78))
 P('9f8b76',(195,83),(172,153),(194,111),(210,174),(233,199),(211,98))
 P('aa957e',(242,92),(273,70),(273,157),(253,137))
 P('bfaa91',(222,65),(227,146),(243,173),(242,122),(227,90))
 P('927c67',(246,109),(252,130),(257,189),(249,164))
 P('b49b81',(65,162),(69,184),(74,196),(85,190),(118,193),(130,184),(128,155))
 P('b29b81',(117,141),(138,184),(129,179),(126,182))
 P('baa48e',(63,180),(72,191),(95,194),(122,191),(124,165))
 # large faceted shadows at knee and ankle, mirrored design with two variants
 P('a18c74',(199,186),(183,216),(159,242),(163,233),(175,216))
 P('a38e77',(228,154),(251,199),(252,219),(248,245),(243,220),(222,188))
 P('a48f79',(3,188),(31,219),(34,227),(33,254),(25,240),(18,219))
 P('a18972',(65,195),(54,225),(49,253),(53,277),(59,252),(61,228))
 P('99836c',(77,185),(76,218),(78,229))
 P('a48c76',(101,206),(115,215),(130,222),(144,244),(140,229),(126,211),(119,208))
 P('a28b73',(142,225),(154,251),(171,268),(164,251))
 P('a9947e',(4,252),(24,273),(43,286),(32,301),(25,298),(20,289))
 P('a38e76',(111,257),(122,277),(120,291),(121,300),(105,283))
 P('a5907a',(82,261),(81,289),(73,307),(63,315),(56,312),(63,294))
 P('aa937e',(131,268),(133,287),(147,305),(150,303),(138,285))
 P('a28b72',(157,282),(175,295),(183,296),(179,303),(173,304))
 P('aa947c',(60,323),(78,311),(83,312),(78,323),(59,338),(10,336),(20,315),(45,333))
 P('9b856d',(96,317),(111,302),(123,300),(130,306),(117,319),(110,322))
 P('a58d73',(144,307),(163,322),(177,331),(158,328))
 P('a8907b',(212,314),(230,286),(242,289),(249,310),(269,324),(266,339),(199,336))
 P('c5ac92',(8,330),(64,334),(97,326),(124,328),(171,333),(214,330),(267,341),(268,356),(0,353))
 for a in [100,230]:
  L('b5997d',.92,(a,26),(a,224),(a+1,283),(a-1,320),(a,337))
  L('f5e6ce',.85,(a+1,26),(a+1,224),(a+2,283),(a,320),(a+1,337))
 P('f4e1c8',(0,335),(264,335),(264,354),(0,354))
 L('7b624a',.94,(0,335),(264,335))
 for a in [18,23,68,76,113,126,164,188,231]:
  P('d0b89d',(a,335),(a+4,352),(a-1,349))
  L('b69d7f',.74,(a,335),(a+2,345),(a,351))
 L('b39b84',1.6,(0,352),(264,352))
 L('5e4635',1.1,(0,353),(264,353))
 P('906452',(0,354),(264,354),(264,364),(0,364))
 # opposing diagonal tension on the other knee
 tw=Tile(12,1748,980,271,'eddcc6',264,151)
 tw.fill(tw.grad([(0,'eedcc6'),(.8,'ecdbc6'),(1,'efdfc7')],(0,0),(0,151)))
 P=tw.poly
 P('a28b75',(2,0),(2,27),(20,49),(37,67),(34,47),(19,24))
 P('ad9680',(69,0),(75,0),(65,17),(52,39),(61,19))
 P('a08c75',(78,0),(128,0),(120,7),(90,8))
 P('a48c74',(0,76),(5,69),(35,96),(56,112),(70,118),(54,112),(16,99))
 P('a69077',(92,59),(75,72),(68,86),(74,99),(84,108),(81,87))
 P('af9880',(108,0),(132,12),(153,36),(171,50),(146,21),(139,0))
 P('ac947c',(201,-5),(187,10),(172,23),(143,52),(154,47),(193,27))
 P('a08a73',(199,10),(184,41),(160,67),(165,49),(185,24))
 P('a99279',(157,82),(174,95),(190,99),(182,103),(173,101))
 P('ab947d',(126,72),(126,87),(144,117),(143,99))
 P('a48e79',(99,101),(113,106),(117,115),(109,124),(98,129),(102,120))
 P('a9937b',(204,73),(215,46),(221,28),(229,0),(253,0),(232,33),(218,61))
 P('b2977d',(217,99),(251,80),(243,92),(224,108))
 P('a48a71',(3,116),(24,122),(49,132),(27,133),(12,129))
 P('a58b73',(16,150),(52,138),(79,134),(78,130),(60,131),(36,138))
 P('aa917a',(27,151),(75,142),(65,150))
 P('ac967e',(134,127),(159,143),(187,152),(155,147),(137,140))
 P('c5ac92',(0,146),(45,148),(88,143),(128,146),(185,148),(260,141),(270,155),(0,157))
 for x in [100,230]:
  tw.line('bb9e7f',.72,(x,0),(x,42),(x+1,95),(x-1,135),(x,153))
  tw.line('f7e7d2',.82,(x+1,0),(x+1,42),(x+2,95),(x,135),(x+1,153))
 for s,l in [(1,'L'),(-1,'R')]:
  thigh='Thigh.'+l;calf='Shin.'+l
  def leg(x,y,v):
   if v<390:
    q=sat((v-313)/70+.12*(abs(x)/70))
    if abs(x)<18 and v<377:
     m=sat(abs(x)/18);return {'Pelvis':1-q,thigh:q*(.5+.5*m),'Thigh.'+('L' if s<0 else 'R'):q*(.5-.5*m)}
    return weight('Pelvis',thigh,q)
   return weight(thigh,calf,(v-463)/78)
  P=[];uv=[]
  hip=[(290,50,43,-2),(300,53,43,-2),(313,58,44.5,-2),(333,65,46.2,-1),(348,68,46.5,0),(357,69,44,0),(365,70,42.5,0)]
  # half-rings of yoke converge at saddle
  for k,(v,r,d,y) in enumerate(hip):
   row=[];st=[]
   for i in range(13):
    a=i*pi/12;x=r*sp(sin(a),.96);f=cos(a);e=sat((k-4)*.5)
    row.append((s*x,y-(d-e*10*abs(f)**22)*sp(f,.88),v-e*2.4*abs(f)**6))
    st.append(t(i/12*200,v-290))
   P.append(row);uv.append(st)
  grid(P,leg,canvas,.42,False,flip=s<0,uv=uv)
  # bridge coincident medial vertices at crotch, continue around leg
  row=P[-1]+[(0,12,366),(0,0,367),(0,-12,366)]
  legrows=[row];uv=[uv[-1]+[t(200+64*i/4,76) for i in range(1,5)]]
  rows=[
   (374,36,35.5,-.3,40.5),(388,39,35.5,-2,40),(405,43,35.5,-2.9,39.5),
   (444,52,34.8,-4,38),(470,58.5,34.6,-4.8,37.7),(485,62,34,-5,37),
   (498,65.5,33,-5,37.3),(508,68,31,-4.5,36),(519,71,30.5,-3,35),
   (540,74,36,0,39),(549,74,38,2,40),(560,75,36,3,38),
   (575,78,31.5,4,34),(587,80,29,7,33),(598,81,32,8,36),(606,81,32,9,35),(615,82,27.5,9,30),(620,83,24,9,26),
   (624,84,23,9,25),(627,84.5,21.3,9,24),(628,84.5,18.6,9,22.5),(639,85,18,9,21.7),(643,85,17.3,9,21.3),(644,85,15,9,17),(657,85,15,8,17)]
  for k,(v,x,rx,y,ry) in enumerate(rows):
   points=[];tex=[];a0=.25*pi
   for i in range(16):
    a=i*pi/8-a0;c=cos(a);u=sin(a);w=sin(3*a+.07*v+s)*sat((v-455)/80)*sat((627-v)/15)*.67;bump=w*(2.65 if v>523 else 1.2)
    xx=x+(rx+bump)*sp(u,.93);yy=y-(ry+bump)*sp(c,.93);vv=v+2*w+u*sat((v-510)/50)*sat((628-v)/30)*s*2.4
    if v<405 and i in [0,1,11,12]:
     lift=sat((395-v)/26)
     xx-=lift*(12 if i in [0,12] else 6);yy*=1-.12*lift
    if v>=623:vv-=u*2.8
    if s==-1 and 512<=v<=620:xx+=(2.8*sin(v*.1)+1.8*u)
    points.append((s*xx,yy,vv))
    tu=200*i/12 if i<=12 else 200+64*(i-12)/4
    if s<0 and v>466 and v<623:
     tu+=sat((v-466)/24)*sat((623-v)/14)*16*sin(tu/44+v*.025)*sin(i/16*pi)
    tex.append(t(tu,v-290))
   legrows.append(points);uv.append(tex+[t(264,v-290)])
  offset=len(parts['Wind pants'][1])
  grid(legrows,leg,canvas,.63,True,(False,'865433'),s<0,uv=uv)
  if s==-1:
   st=parts['Wind pants'][2]
   for j,((v,*_),(v2,*_)) in enumerate(zip(rows,rows[1:])):
    if v<470 or v2>620:continue
    for i in range(16):
     u=lambda i:200*i/12 if i<=12 else 200+(i-12)*16
     st[offset+(j+1)*16+i]=[tw(u(i),v-470),tw(u(i+1),v-470),tw(u(i+1),v2-470),tw(u(i),v2-470)][::-1]
def edge(w,h,r,point=0):
 # clockwise as viewed from front
 return A([(-w+r,-h),(w-r,-h),(w-r*.32,-h+.32*r),(w,-h+r),(w,h-r),(w-r*.29,h-.32*r),(w-r,h),(0,h+point),(-w+r,h),(-w+r*.29,h-.32*r),(-w,h-r),(-w,-h+r),(-w+r*.32,-h+.32*r)])
def pouch(O,U,V,D,b,scale=1,bag=False):
 c,c2,c3,light,stitch,shadow=('ae905d','947648','74562f','d8b675','705630','4b371d') if bag else ('eedcc4','d3bea5','a18c76','fff0dc','a28565','624a35')
 w,h,r,d=(20,29,6,19) if bag else (27,39,6,13)
 def point(u,v,p):
  if bag:
   a=radians(74+u*1.55)
   return A([(68+.14*v+p)*sin(a),-4-(49+p*.93)*cos(a),330+v-u*.07])
  k=np.sign(O[0]);a=radians(88+u*2.055)
  return A([k*(49.8+.221*v+(35.7+p)*sin(a)),-3.4-.021*v-(31.3+p*.59)*cos(a),432+v-4.3*sin(a)])
 def slab(y,width,height,start,thick,k,flap=False):
  dx=width-k
  us=[-width,-width+.29*k,-dx,-dx*.5,0,dx*.5,dx,width-.29*k,width]
  def surface(u,size,p):
   a=abs(u)/width
   ofs=max(0,abs(u)-width+k);z=k-math.sqrt(max(0,k*k-ofs*ofs))
   peak=(4 if flap else 1)*max(0,1-abs(u)/dx)
   return [point(u*size,y+v*size,p) for v in [-height+z,height-z+peak]]
  n=len(us);P=[];F=[];colors=[]
  rim=list(range(0,2*n,2))+list(range(1,2*n,2))[::-1]
  for j,(size,off) in enumerate([(.955,start),(1,start+1.6),(1,start+thick-1.62),(.925,start+thick)]):
   P.extend([v for u in us for v in surface(u,size,off)])
   base=2*n*j
   if j>0:
    for i,(u,v) in enumerate(zip(rim,rim[1:]+rim[:1])):
     F.append([base-2*n+u,base-2*n+v,base+v,base+u])
     colors.append([c3,c2,light if i<n-1 else c if i in [n-1,2*n-1] else c3][j-1] if i<=n-1 or i==2*n-1 else [shadow,c3,c2][j-1])
   if j in [0,3]:
    for i in range(n-1):
     q=base+2*i;F.append([q,q+2,q+3,q+1][::1 if j else -1]);colors.append(c if j else c3)
  geo(P,F,colors,b,.78,flip=cross(U,V)@D<0,ic='321c13' if bag else '412c20')
  if flap:
   edge1=[v for u in us for v in surface(u,.813,start+thick+.29)]
   tube([edge1[i] for i in rim+[rim[0]]],.415,b,stitch,n=4)
   pp=[surface(u,.99,start+thick-1.17)[1] for u in us]
   tube(pp,.53,b,shadow,n=4)
  else:
   pp=[surface(u,.926,start+thick+.19)[1] for u in us]
   tube(pp,.39,b,stitch,n=4)
  return y+height
 slab(0,w,h,-5,d+6,r)
 y=slab(-h+11,w+1,12,d-.6,5.5,4,True)
 base=point(-9 if bag else -6,y-4,d+5)
 sweep([base,base+D,base+D*1.9],[3.45,3.55,2.65],b,lambda i,j:'533b27' if j==0 else '6d5035',.28,9,cap=('44301c','866746' if bag else 'bc9f79'))
 tube([base+2*D,base+2.36*D],1.37,b,'392923' if bag else '765639',n=7)
def pockets():
 use('Wind pants')
 for s,l in [(1,'L'),(-1,'R')]:
  D=unit([s*.844,-.53,-.218]);U=unit([s*.53,.844,0]);V=cross(D,U)*s
  pouch(A([s*72,-23,432]),U,V,D,'Thigh.'+l)
def belt():
 use('Tackle')
 b='Pelvis';N=28
 oval([(0,-2,v,r,d) for v,r,d in [(285.8,51,43),(287.4,54,45.5),(291,55,46.4),(302.8,57.1,47),(305,56,46),(306,55,45)]],b,lambda i,j:['9e7952','75462b','623b2a','39251e','40271d'][j],.58,n=N,power=.91)
 for a in [-148,-110,-70,-33,33,70,110,148]:
  a=radians(a);o=-2*Y;T=A([sin(a),-cos(a),0]);U=A([cos(a),sin(a),0])
  paths=[]
  for v,d in [(284,0),(286,2),(305.5,3),(308,1)]:
   c=o+A([(54+d)*sp(sin(a),.91),-(46+d)*sp(cos(a),.91),v])
   paths.append([c+u*U+T*q for u,q in [(-3,-3),(3,-3),(3,1),(2,1.8),(-2,1.8),(-3,1)]])
  grid(paths,b,lambda i,j:'896342' if j==2 or i==1 else 'c7a575' if i==3 else 'a07a4d',.48,True,('66432e','493021'),True)
 # brushed buckle and prong
 O=A([0,-50,296.3])
 for X0,Y0 in [(12,9.25)]:
  path=[O+u*X+v*Z for u,v in edge(X0,Y0,2.4)]
  tube(path+[path[0]],1.86,b,lambda i,j:'dccdba' if i in (0,1) else '98928c' if i==5 else '675e58',.47,6,up=-Y)
 tube([O-13*X-1.1*Y,O-9*X-2.3*Y,O-4*X-1.6*Y],1.48,b,'c5bfb9',.44,6)
 for i in [-22,4,17]:
  y=-48.75+.006*i*i
  tube([(i,y,296),(i,y-.99,296)],1.25,b,'26181b',n=7)
 # satchel mounted over front of left hip
 o=A([54,-38,330]);U=unit([.852,.52,-.14]);D=unit([.524,-.847,-.14]);V=unit(cross(U,D)*-1)
 pouch(o,U,V,D,'Pouch',bag=True)
 # strap D ring
 tube([(41,-29,297),(45,-33,294),(53,-37,303),(59,-37,318)],5.2,lambda x,y,v:weight(b,"Pouch",(v-292)/17),'6e4831',.42,7)
def reel():
 use('Tackle')
 b='Spool';o=A([-86,-30,330]);axis=unit([.918,-.375,.148]);U=unit(cross(axis,Z));V=cross(axis,U)
 def at(t,u=0,v=0):return o+t*axis+u*U+v*V
 # leather keeper and spindle
 tube([(-40,-29,294),(-49,-34,294),(-57,-29,300),(-73,-32,319)],5.4,lambda x,y,v:weight("Pelvis","Spool",(v-294)/16),'795038',.52,n=7)
 for sign in [-1,1]:
  path=[at(15*sign+k) for k in [-3.1,-2,1.7,3.2]]
  sweep(path,[32.4,34,34,32.4],b,lambda i,j:['532d21','9b5e3b' if i<=9 else '63371f','6c3921'][j],.62,22,up=U,cap=('78432c','79432b'))
  sweep([at(18*sign),at(19*sign),at(19.7*sign)],[6.3,5.8,4.4],b,'512d20',.4,10,cap=('372018','a26745'))
  # incised concentric turned line
  pp=[at(18.34*sign,29*cos(t),29*sin(t)) for t in np.linspace(0,2*pi,23)]
  tube(pp,.41,b,'542e1e',n=3)
 # close-laid linen texture
 t=Tile(1526,1033,478,457,'e9d5bd',166,31)
 t.fill(t.grad([(0,'e8d6bc'),(.28,'f9ead6'),(.41,'ecdac3'),(.46,'b99e82'),(.7,'b79b81'),(.82,'f6e8ce'),(1,'e8d6bc')],(0,0),(166,0)))
 rng=np.random.default_rng(12)
 for j in np.arange(-2,35,.89):
  y=j+rng.uniform(-.16,.16);f=rng.uniform(-1,1)
  t.line(['b8997b','d0b896','b6997f','d9c6aa'][int(j)%4],rng.uniform(.11,.28),(-1,y),(19,y+.7*f,39,y-f,52,y),(89,y+.4*f),(126,y-f,144,y+f,169,y))
  t.line('fff2db',.17,(-1,y+.38),(40,y+.49),(85,y+.4*f),(136,y+.63),(168,y+.38))
 for i in range(13):
  u=rng.uniform(-10,130);v=rng.uniform(.1,32);t.poly('aa8b70',(u,v),(u+24,v-.3),(u+41,v+rng.uniform(-4,4)))
 uv=[[t(i*166/22,k) for i in range(23)] for k in [0,1,5,15,26,30,31]]
 sweep([at(j) for j in [-13,-12,-10,0,10,12,13]],[27.3,28,28.1,27.6,28,28,27],b,'d5bfa5',.36,22,up=U,cap=False,uv=uv)
 # peg handle
 q=at(-14,26,-1)
 sweep([q,q+8*U+axis*3,q+10*U+axis*18,q+10*U+axis*20],[5.9,6.1,5.2,4.7],b,lambda i,j:'ad6b45' if i in (0,1,2,9) else '6e3c27',.53,10,up=-Z,cap=('824828','8b4d30'))
def boots():
 use('Trail boots')
 t=Tile(1025,1560,476,464,boot,200,100)
 P=t.poly;L=t.line
 t.fill(t.grad([(0,'263638'),(.21,'2b3e41'),(.42,'2f4447'),(.69,'2d4145'),(.91,'27383b'),(1,'172021')],(0,0),(0,100)))
 P('172224',(35,0),(63,0),(65,31),(73,53),(66,72),(47,79),(31,71),(31,26))
 P('263537',(37,0),(60,0),(61,30),(67,52),(62,67),(46,75),(36,67))
 P('1c282a',(6,14),(30,14),(28,24),(17,24),(18,45),(13,41))
 P('162022',(73,19),(115,22),(88,28),(69,26))
 P('182326',(85,51),(100,52),(122,47),(109,56),(91,57),(98,54))
 P('374c4e',(74,49),(101,48),(84,50))
 P('1c2a2c',(106,62),(137,53),(164,54),(188,64),(203,76),(205,94),(103,94))
 P('324548',(108,63),(130,55),(156,55),(176,58),(191,65),(203,79),(201,88),(105,88))
 P('1e2c2f',(113,88),(114,71),(121,65),(130,59),(152,57),(137,60),(121,75),(121,90))
 P('213032',(55,75),(83,61),(91,37),(88,62),(73,79),(90,72),(121,68),(105,86),(73,88))
 P('1b2528',(25,63),(32,77),(62,77),(70,71),(77,82),(79,99),(21,99))
 P('324448',(22,72),(32,73),(51,74),(70,72),(74,85),(71,95),(25,95))
 t.dot('556666',47,80,12.5,1.9)
 for i in (29,68):
  L('10191e',1.2,(i,1),(i,31),(i+(-5 if i==29 else 6),60),(i,73))
  L('3c5556',.7,(i+1,1),(i+1,31),(i+(-4 if i==29 else 7),60),(i+1,73))
 L('192223',1,(149,17),(149,51));L('405455',.65,(151,17),(151,50))
 for s,l in [(1,'L'),(-1,'R')]:
  ft='Foot.'+l;toe='Toe.'+l;shin='Shin.'+l
  O=A([s*95,7,0]);U=A([s*.942,.335,0]);V=A([-s*.335,.942,0])
  def shoe(x,y,v):
   u=O+U*x+V*y+Z*v
   u[0]-=s*sat((696-v)/54)*7
   return u
  def wt(x,y,v):
   b=([x,y,v]-O)@V
   if v<=695:return weight(shin,ft,(v-652)/42)
   return weight(ft,toe,(-b-33)/22)
  rows=A([(642,17.5,-21,18,.78),(647,18,-23,20,.8),(655,19,-24,21,.76),(669,19,-24,21,.74),(680,19,-25,20,.79),(686,21,-27,21,.84),(692,19.5,-30,20,.8),(700,20,-36,21.5,.75),(708,21.6,-46,25,.71),(713,22.5,-59,27,.68),(717,24,-72,28,.65),(721,25,-78,29,.66),(728,25.5,-80,29,.63),(734,25.5,-80,29,.62),(738,25.2,-79,29,.66)])
  def loc(v,a):
   _,rx,front,rear,p=[np.interp(v,rows[:,0],col) for col in rows.T]
   y=(front+rear)*.5-(rear-front)*.5*sp(cos(a),p);x=(rx-3*sat((v-696)/25)*sat((y+41)/53))*sp(sin(a),p)
   return shoe(x,y,v)
  n=16;angs=np.arange(n)*2*pi/n-pi/2
  P=[[loc(v,a) for a in angs] for v in rows[:,0]]
  uv=[[t(200*i/n,v-640) for i in range(n+1)] for v in rows[:,0]]
  grid(P,wt,boot,.52,True,('1a2326',False),s<0,uv=uv,ic='121319')
  # padded ankle strap
  cuff=[(648,18,21),(649,21,22),(651,21.3,23),(666,21,24),(668,20,23)]
  cp=[[shoe(r*sp(sin(a),.73),-d*sp(cos(a),.73),v+1.7*sin(a)) for a in angs] for v,r,d in cuff]
  grid(cp,wt,lambda i,j:('182224' if j<1 or j==3 else '2d4144') if i not in [3,4] else '1c292e',.43,True,('1a2629','1d2628'),s<0)
  # continuous outsole, cut away between forefoot and heel
  prof=[(0,-82),(14,-80),(22,-75),(26,-66),(26.6,-49),(25,-32),(22,-18),(21,-5),(22,-3),(22,19),(18,28),(10,31),(0,31)]
  prof=prof+[(-x,y) for x,y in prof[-2:0:-1]]
  base=[]
  for j,(v,k) in enumerate([(734,.978),(736,1),(739,1),(749,1),(751.45,.974)]):
   row=[]
   for x,y in prof:
    arch=np.interp(y,[-83,-58,-37,-32,-18,-5,-3,35],[2,0,0,2,8.7,9.8,0,0])
    row.append(shoe(x*k,-20+(y+20)*k,v-arch*(.53 if j<=2 else 1.)))
   base.append(row)
  grid(base,wt,lambda i,j:['17171b','50494a' if i<7 or i>16 else '403d3d','403d40','201e21'][j],.58,True,('161619','1c1b1c'),s<0,ic='100e12')
  # molded tread grooves
  for j in [2,3,4,5,8,9,10,14,15,16,19,20,21,22]:
   v=base[-1][j];u=base[-2][j]
   path=[v,u+.3*(u-base[-3][j])*-1]
   tube(path,1.31,wt,'191719',n=4)
  # flat woven laces and metal keepers
  def shoept(v,x,z):
   m=abs(x);a=(m/np.interp(v,rows[:,0],rows[:,1]))**(1/np.interp(v,rows[:,0],rows[:,4]))
   p=loc(v,np.sign(x)*math.asin(a))
   return p-V*z
  lace='ea6715'
  def cord(path,col=lace,r=1.92):
   tube(path,r,wt,lambda i,j:('f78021' if i==0 else 'b3450e' if i in [2,3] else col),.39,n=5,up=-Z,ic='381c0b')
  levels=[661,673,685,696,705,713]
  for index,h in enumerate(levels):
   for side in [-1,1]:
    x=side*(10.8 if index<5 else 11.8)
    start=shoept(h,x,1.3)
    tube([start+.9*V,start-1.25*V],3.25,wt,'191e1d',n=6)
    if index+1<len(levels):
     e=levels[index+1]
     middle=(h+e)*.5
     cord([start,shoept(middle,0,4.7 if (side==1)^(index%2) else 2.7),shoept(e,-x,1.35)],r=1.63)
  cord([shoept(713,-12,1),shoept(713,0,3.2),shoept(713,12,1)])
  q=shoept(655,0,4)
  for r in [-1,1]:
   cord([q,q+r*U*11+Z*.4,q+r*U*13-Z*1,q+r*U*4-Z*.45],r=2.1)
   cord([q,q+r*U*4+Z*4-V,q+r*U*9+Z*10-V*3,q+r*U*10+Z*13-V*4],r=1.9)
  tube([q-Z*3.1-V,q-V*2,q+Z*4-V],[2.46,3.25,2.76],wt,'ef6c16',.5,n=7,ic='4d210d')
def outfit():pants();pockets();belt();reel();boots()
