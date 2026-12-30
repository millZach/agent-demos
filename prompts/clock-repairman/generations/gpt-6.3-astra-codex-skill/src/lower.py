# Continuous breeches. The split at the saddle reuses the centre vertices.
legs=arr([(382,38.2,38.2,-50.8,47.5),(390,39.4,38,-51,46),(407,42.3,37.5,-50,42),(436,48.1,35.5,-48,39),(459,53.3,34,-45,36),(472,56.3,34.1,-42,34),(484,58.7,32.8,-42,37),(495,60,30.8,-42,35),(505,62.1,31,-41,34),(514,64.5,32.5,-40,38),(524,66.8,31.2,-38,36),(535,68.4,29.5,-35,40),(543,69.3,28.2,-32,40),(557,71.8,32.3,-29,47),(574,73.9,35.9,-26,51),(589,76.5,34,-23,51),(610,78.2,29.6,-20,49),(630,80.2,28.1,-21,47),(641,80.9,29.6,-24,48.6),(653,81.6,33.2,-21,51),(660,82.3,31.8,-19,47),(671,82.5,26.8,-13,44),(674,82.4,25,-10,43)])
def legsW(P):
 x,y,d=P;s=1 if x>0 else -1;L='.L' if s==1 else '.R'
 a=sm((d-321)/79)*(.38+.62*sm(abs(x)/39))
 a=mix(a,1,sm((d-375)/41))
 b=sm((d-471)/69)
 c=.19*sm((d-649)/34)
 return {'Hips':1-a,'Thigh'+L:a-b,'Shin'+L:b-c,'Foot'+L:c}
def legpos(s,d,t):
 x,rx,F,R=lin(legs,d)
 return v(s*(x+rx*signpow(sin(t),.92)),(R+F)/2-(R-F)*.5*signpow(cos(t),.93),d)
def trousers():
 group('10  •  Work trousers')
 n=20
 cached={}
 for s,L in sides:
  G=[]
  for d,w,F,R in [(302,60,-47.5,41),(316,66,-49,43),(330,70,-51,47),(346,74,-52,51),(360,75,-53,52),(371,76,-52,51)]:
   row=[]
   for j in range(1,n):
    t=j*pi*2/n-pi/2; h=(j-1)*pi/(n-2);z=sm((d-335)/53)
    x=w*signpow(sin(h),.91);y=(F+R)*.5-(R-F)*.5*signpow(cos(h),.91)
    p=legpos(1,382,t)
    p[0]=max(0,p[0]-2.7)
    if j==1 or j==n-1:p[0]=0
    if j==1 or j==n-1:z0=z*.42
    else:z0=z*.54
    row.append(v(s*mix(x,p[0],z0),mix(y,p[1],z0),d))
   G.append([None]+row)
  for d,*_ in legs:
   row=[legpos(s,d,j*pi*2/n-pi/2) for j in range(n)]
   if d==382:
    for j in [1,n-1]:row[j][0]=0;row[j][2]+=1.64
    row[0][2]+=5.3
   if d>495:
    for j in range(n):row[j][2]+=s*1.6*sin(j*3*pi/n+.081*d)*sm((d-495)/17)
   if d>634:
    for j in range(n):row[j][2]+=1.8*sin(j*4*pi/n+.7)*sm((d-635)/20)
   G.append(row)
  I=[]
  for i,row in enumerate(G):
   rr=[]
   for j,P in enumerate(row):
    if P is None:rr.append(None);continue
    if abs(P[0])<.001:
     key=(i,j)
     if key not in cached:cached[key]=vert(P,legsW,.91)
     rr.append(cached[key])
    else:rr.append(vert(P,legsW,.95))
   I.append(rr)
  for i in range(len(G)-1):
   for j in range(1 if i<6 else 0,n-1 if i<6 else n):
    ij=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
    J=[I[a][b%n] for a,b in ij]
    U=[uv('brown',b/n,(G[a][b%n][2]-300)/380) for a,b in ij]
    fc(J,U,rev=s<0)
  fc(I[-1],'clfold',rev=s<0)
  # curved and stitched reinforcement panel
  G=[]
  for z,k in [(-36,12),(-34,17.2),(-30,20.1),(-23,21),(-11,21),(0,21),(11,21),(23,21),(30,20.1),(34,17.2),(36,12)]:
   d=507+z;P=[]
   for t in np.linspace(-1,1,5):
    offset=2.3+2.8*(1-(abs(z)/36)**3)*(1-t*t)
    pos=legpos(s,d,asin((k*t+1)/lin(legs,d)[1]))
    pos[1]-=offset
    P.append(pos)
   G.append(P)
  def padC(i,j,I):
   return [uv('pad',.5+(abs(G[a][b][0])-lin(legs,G[a][b][2])[0]-1)/45,(G[a][b][2]-471)/72) for a,b in I]
  ids=grid(G,padC,legsW,.63,out=-Y)
  outline=G[0]+[r[-1] for r in G[1:]]+G[-1][-2::-1]+[r[0] for r in G[-2:0:-1]]
  grid([outline,[p+5*Y for p in outline]],'clseam',legsW,.84,True,s<0)
  twig(outline,.64,'line',legsW,4,closed=True)
 # centre fly
 def rise(x,d):
  w,F,R=lin(arr([(312,66,-49,43),(330,70,-51,47),(346,74,-52,51),(360,75,-53,52),(371,76,-52,51)]),d)
  return v(x,F-.96+sm((d-335)/53)*(11+max(0,10-x)*.46)+x*x/210,d)
 twig([rise(x,d) for x,d in [(10,317),(10,340),(10.5,359),(9.5,363),(5,367),(.3,369)]],.73,'clseam',legsW,5)
bootP=arr([(646,14,22,-11,39),(662,14,23,-13,41),(674,12,22.8,-13,42),(683,12,23.1,-15,42),(690,10,23.2,-21,44),(697,7,23.9,-28,45),(702,5,24.7,-36,46),(707,1,25.5,-48,47),(711,-3,26.9,-57,47),(719,-6,27.6,-62,47),(727,-7,27,-63,46),(731,-8,25.5,-64,45)])
def bpos(s,x,y,z):return v(s*(80+x*.975+(14-y)*.328),y+x*.165,z)
def boot(s,d,t):
 y,rx,F,R=lin(bootP,d)
 return bpos(s,rx*signpow(sin(t),.85),y-(R-y if cos(t)<0 else y-F)*signpow(cos(t),.80),d)
def boots():
 group('11  •  Ironshod boots')
 for s,L in sides:
  def footW(p):
   x,y,d=p; k=sm((687-d)/26);a=sm((-y-18)/36)
   return {'Shin'+L:k,'Foot'+L:1-a-k,'Toe'+L:a}
  n=18;G=[[boot(s,d,t) for t in np.linspace(-pi,pi,n,endpoint=False)] for d in bootP[:,0]]
  def shoeC(i,j,I):return [uv('leather',b/n,(G[a][b%n][2]-646)/96) for a,b in I]
  grid(G,shoeC,footW,.85,True,s<0,('bootlo','bootlo'))
  # brass cap sits forward of the welt
  toeP=[(708.2,16),(709,27),(711,39),(714,45),(719,48),(727,48),(730,48)]
  G=[]
  for d,h in toeP:
   G.append([boot(s,d,t)+v(s*1.14*sin(t),-1.25*cos(t),-.84) for t in np.linspace(-radians(h),radians(h),11)])
  def toeC(i,j,I):return [uv("toe",b/10,(G[a][b][2]-707)/22) for a,b in I]
  grid(G,toeC,footW,.86,out=-Y)
  ribbon(G[0],[p+Y*4 for p in G[0]],'metal',footW,-Z,.53)
  twig(G[0],.47,'lacquer',footW,5)
  for j in [0,-1]:
   P=[row[j] for row in G]
   ribbon(P,[p+Y*4 for p in P],'metal',footW,X*s*(1 if j else -1),.68)
   twig(P,.56,'lacquer',footW,4)
  # welt with raised arch
  perimeter=[(0,-69),(14,-68),(23,-62),(27,-52),(28,-35),(27,-19),(24,1),(24,20),(23,39),(18,46),(8,49),(0,49)]
  perimeter+= [(-x,y) for x,y in perimeter[-2:0:-1]]
  G=[]
  for off,d in [(.957,727),(1,729),(1,735),(.975,741.8)]:
   P=[]
   for x,y in perimeter:
    z=d-(8*sm((y+22)/32)+2.8*sm((-y-54)/15))*sm((d-727)/14)
    P.append(bpos(s,x*off,y*off,z))
   G.append(P)
  grid(G,['welt','sole','rubber'],footW,.99,True,s<0,('bootlo','rubber'))
  P=[(-21,7),(21,7),(23,10),(23,38),(19,46),(12,49),(-13,49),(-19,46),(-23,38),(-23,10)]
  grid([[bpos(s,x*k,y,d) for x,y in P] for d,k in [(730,.95),(734,1),(741.8,.98)]],['bootlo','sole'],footW,.86,True,s<0,('bootlo','rubber'))
  # cross laces
  def lace(x,d):
   y,rx,F,R=lin(bootP,d);t=asin(signpow(x/rx,1/.85));return boot(s,d,t)-Y*1.25-Z*.72
  for j,d in enumerate([677,685,692,700]):
   for a in [-1,1]:
    P=[lace(a*8,d),lace(0,d+3.75)-Y*(1.12 if a>0 else 0),lace(-a*8,d+6.52)]
    twig(P,1.16,'laces',footW,4,.5)
    twig([P[0]+2*Y,P[0]],1.91,'lacquer',footW,5)
def lower():
 trousers();boots()

