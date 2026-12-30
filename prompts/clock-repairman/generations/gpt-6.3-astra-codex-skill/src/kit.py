def rectpts(x,y,r,detail=2):
 a=[]
 for j,(dx,dy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
  a.extend([(dx*(x-r)+r*cos(u),dy*(y-r)+r*sin(u)) for u in np.linspace(j*pi/2,(j+1)*pi/2,detail+1)])
 return a
def ring(O,A,B,N,H,K,r,t,w,small=False):
 G=[]
 for u,z in [(0,0),(0,t-.44),(-.58,t),(-r+.42,t),(-r,t-.49),(-r,.05)]:
  G.append([O+x*A+y*B+N*z for x,y in rectpts(H+u,K+u,max(.3,min((H+u)*.58,1.31*r+u)),1 if small else 2)])
 G.append(G[0])
 for P in [G[1],G[4]]:twig(P,.44 if small else .63,'line',w,4,closed=True)
 grid(G,['metal','flash','brass','gold','bronze','ochre'],w,.89 if small else .99,True,cross(A,B)@N<0)
def spoint(x,d,b,off=2.26):
 return surface(x,d,off,b)
def fram(D,B,T):return B
def straps():
 group('12  •  Shoulder harness')
 # leather laid around the shoulder and over the cloth
 for s,L in sides:
  path=[(295,42.3),(288,42.3),(280,42),(271,42.4),(258,43),(246,44.5),(230,46.3),(211,47.7),(198,48.4),(183,48),(167,47),(154,45),(144,43),(137,41),(134,40),(132,39),(131,38)]
  route=[]
  for d,x in path:
   row=[]
   for k in (-1,0,1):
    a=s*(x+5.65*k);dd=max(d,127.62+(abs(a)-32)*.50)
    row.append(spoint(a,dd,False,2.45+1.35*sm((156-dd)/20)))
   route.append(row)
  # back to front bridge through shoulder high point
  back=[]
  for d,x in [(131,38),(134,35.4),(139,31.8),(144,28.5),(154,21.6),(167,12.9),(184,3.5),(194,-1.5),(199,-4),(211,-10.5),(230,-20.7),(247,-28.8),(258,-34.2),(266,-37.6),(274,-41.2),(285,-45),(294,-47.5)]:
   row=[]
   for k in (-1,0,1):
    a=s*(x+k*5.67);dd=max(d,127.62+(abs(a)-32)*.50)
    t=sm((d-161)/18)*sm((220-d)/17)
    row.append(spoint(a,dd,True,(3.65 if s==1 else 1.67)*t+(2.45+1.35*sm((156-dd)/20))*(1-t)))
   back.append(row)
  # sample a smooth arch between 139 and the top
  t0=route[-4];t1=back[2];route=route[:-3]
  def bridge(t):
   row=[]
   for k,(p,q) in enumerate(zip(t0,t1)):
    y=mix(p[1],q[1],t)
    x=mix(p[0],q[0],t)+s*.25*sin(pi*t)
    d=np.interp(abs(x),vest[:,1][:5],vest[:,0][:5])-1.9
    for __ in range(3):
     W,F,R=lin(vest,d);center=(R+F)*.5;h=abs((y-center)/((R-F)*.5))
     radius=(abs(x)**(2/.82)+(min(1.1,h)*W)**(2/.82))**.41
     d=np.interp(radius,vest[:,1][:7],vest[:,0][:7])-2.12
    row.append(v(x,y,min(138.6,d)))
   return row
  route+=[bridge(t) for t in [.12,.27,.5,.73,.88]]+back[2:]
  def strapC(i,j,I):
   return [uv('strap',[0,.5,1][b],a/(len(route)-1)) for a,b in I]
  ids=grid(route,strapC,topW,.51,out=-Z)
  for j,sign in [(0,-1),(-1,1)]:
   P=[p[j] for p in route];Q=[p+v(-p[0]*.033,-p[1]*.082,sm((143-p[2])/12)*2.3) for p in P]
   grid([[a,b] for a,b in zip(P,Q)],'hideink',topW,.64,out=X*sign*s)
  d=196.7;x=s*48.3;o=spoint(x,d,False,2.65)
  A=unit(spoint(x+2,d,False)-spoint(x-2,d,False));N=unit(cross(A,Z))
  ring(o+N*1.14,A,Z,N,9.1,6.9,2.8,2.86,topW,True)
  for x,d,b in [(42.4,292,False),(-47.6,292,True)]:
   x=x*s
   o=spoint(x,d,b,2.7);A=unit(spoint(x+2,d,b)-spoint(x-2,d,b));N=unit(cross(A,Z))*(-1 if b else 1)
   twig([o-7.9*A,o+7.9*A],2.35,'brass',topW,6,.52)
   section(o+Z*4.3,A,N,Z,[(-4.8,5.22,2.7),(-2.3,5.15,3.8),(2,5.3,2.25),(7,5.14,1.85)],['hidehi','hide','hideedge'],topW,8,.56,cap=('hide','hideedge'),power=.45)
   if not b:
    for y in [274.5,277.5]:
     twig([spoint(x+i,y,False,2.71) for i in [-4.9,.0,4.9]],.42,'hideedge',topW,4)
 button(spoint(0,191,True,4.18),Y,3.55,topW)
def at(t,off=0,d=310):
 return v((68.2+off)*signpow(sin(t),.88),-2.15-(51.9+off)*signpow(cos(t),.88),d)
def axes(t):
 A=unit(at(t+.02)-at(t-.02));return A,cross(A,Z)
def belt():
 group('13  •  Tool belt')
 n=32;G=[]
 for d,h in [(298.2,-10.6),(297.5,-1),(299,0),(321,0),(322.5,-1),(322.5,-4),(318,-5),(299,-10.6)]:
  G.append([at(t,h,d) for t in np.linspace(-pi,pi,n,endpoint=False)])
 def strap(i,j,I):
  if i!=2:return ['hidedk','hidehi','hide','hideedge','hidedk','hidedk','hidedk'][i]
  return [uv("belt",b/n,(G[a][b%n][2]-297)/26) for a,b in I]
 grid(G,strap,'Hips',.81,True)
 O=v(2,-54.7,309.8)
 ring(O,X,Z,-Y,13.8,13.6,4.3,4.8,'Hips')
 twig([O+v(-15,-4,0),O+v(-7,-4.4,0),O+v(-4,-2,0)],1.42,'brass','Hips',8,.52)
 for t in (1.37,-1.96,-.88,2.34,-2.34):
  A,N=axes(t);p=at(t)
  section(p,A,N,Z,[(-13,4,3.5),(-11,4,3.65),(11,4,3.65),(13,4,3.5)],['hidehi','hide','hideedge'],'Hips',6,.57,('hideedge','hideedge'),power=.36)
def case(O,A,B,N,k,w,h,t,r,kind):
 # bevelled, rounded leather bellows
 G=[]
 profiles=[(.5,1),(0,0)]
 if kind=='pouch':profiles=[(0,1.4),(2,.4),(t-2,.1),(t-.6,.74),(t,1.9)]
 else:profiles=[(0,.5),(t-1,0),(t,1.15)]
 for a,b in profiles:
  G.append([O+A*x+B*y+N*a for x,y in rectpts(w-b,h-b,r-b)])
 col=['hidedk','hideedge','hide','hidehi'] if kind=='pouch' else ['hideedge','hidehi']
 I=grid(G,col,k,.85,True,cross(A,B)@N<0,('hideedge',None))
 F=I[-1];uvs=[uv(kind,.5+x/(2*(w-profiles[-1][1])),.5+y/(2*(h-profiles[-1][1]))) for x,y in rectpts(w-profiles[-1][1],h-profiles[-1][1],r-profiles[-1][1])]
 fc(F,uvs,out=N)
def pouches():
 group('14  •  Parts cases')
 for i,(a,width) in enumerate([(32,16.3),(65,16.1)]):
  t=radians(a);A,N=axes(t);O=at(t,.3,301)
  # hinge and slight kick over the hip
  w='Case.'+str(i+1);B=unit(Z+N*.147);N=unit(cross(A,B))
  bone(w,O,O+B*44,'Hips')
  section(O+Z*9,A,N,Z,[(-12,9,3),(12,9,3)],'hidedk','Hips',8,.6,('hide','hideedge'),.5)
  case(O+B*24-N*1,A,B,N,w,width,26,16.5,4.6,'pouch')
  case(O+B*11+N*14.7,A,B,N,w,width+.14,14,4.8,4.8,'flap')
  button(O+B*16.3+N*20,N,3.72,w)
def wrench():
 group('15  •  Spanner')
 # Slightly angled steel wrench, with a flared saddle at each jaw
 O=v(-66.8,-28.45,313.5);A=unit(v(1,-1.12,0));B=unit(v(-.152,-.17,1));N=unit(cross(A,B))
 W='Spanner';bone(W,O,O+B*83,'Hips')
 def local(x,z,q=0):return O+A*x+B*z+N*q
 G=[]
 for z,h in [(11,8),(16,5.5),(29,5.1),(55,5),(70,5.1),(76,8.2)]:
  G.append([local(x*h,z,q) for x,q in [(-1,1),(-.79,2.33),(.79,2.33),(1,1),(1,-1),(.78,-2.3),(-.78,-2.3),(-1,-1)]])
 def steel(i,j,I):
  if j==1 or j==5:return [uv('wrench',1-b%4+1,(G[a][b][2]-323)/66) for a,b in I]
  return ['silver','tool','steel','iron','steel','tool','silver','iron'][j]
 grid(G,steel,W,.75,True)
 # open-ended jaws, paired concentric profiles
 for top in [True,False]:
  def end(x,z,q=0):return local(x,z if top else 86.6-z,q)
  out=[(-8.25,-10.55),(-10.7,-9),(-13,-4),(-13.7,1),(-12,7),(-8.2,11.3),(0,14.7),(8.2,11.3),(12,7),(13.7,1),(13,-4),(10.7,-9),(8.25,-10.55)]
  inside=[(-6.61,-10.19),(-6.1,-8.9),(-6.38,-4.5),(-6.52,-1),(-5.4,1.6),(-3.1,3.2),(0,3.54),(3.1,3.2),(5.4,1.6),(6.52,-1),(6.38,-4.5),(6.1,-8.9),(6.61,-10.19)]
  G=[[end(x,z,q) for x,z in ring] for ring,q in [(out,-2.6),(out,2.6),(inside,2.6),(inside,-2.6),(out,-2.6)]]
  grid(G,['steel','tool','iron','tool'],W,.79,rev=top)
  for j in [0,-1]:patch([row[j] for row in G[:-1]],'steel',W,-B if top else B)
  P=[end(x,z,2.66) for x,z in out]
  Q=[end(.87*x,.87*z+.17,2.7) for x,z in out]
  ribbon(P,Q,'silver',W,N)
 # belt hanger and handle keeper
 section(local(0,2,-2.7),A,N,B,[(-14,14,3),(-11,17,4),(12,16,4),(16,12,4)],['hidehi','hideedge','hidedk'],'Hips',8,.71,('hide','hideedge'),.48)
 section(local(0,-6,2.8),A,N,B,[(-9,4.6,3),(6,4.4,3),(9,3.6,2.5)],['hide','hideedge'],'Hips',8,.68,('hideedge','hideedge'),.5)
 section(local(0,21),A,N,B,[(-7.6,8.1,5.7),(-5.9,9.2,6.2),(5.7,9.2,6.2),(7.4,8.2,5.7)],['hidehi','hide','hideedge'],W,8,.83,('hideedge','hidedk'),.47)
def coil():
 group('16  •  Coiled line')
 O=v(0,53,317);W='Coil';bone(W,O,O+v(0,5,62),'Hips')
 for i in range(3):
  rx=18.2+5.44*i;rz=28.65+4.99*i;n=24;M=6;G=[]
  for j in range(n):
   t=j*2*pi/n
   center=O+v((rx+.55*sin(3*t))*sin(t)+1.5*(1-cos(t)),2.85+3.02*i+.82*sin(t*2+.48*i)-3.1*(1-cos(t))+8.4*sin(t)**2,39-rz*cos(t))
   radial=unit(v(rz*sin(t),0,-rx*cos(t)))
   G.append([center+2.98*(radial*cos(u)+Y*sin(u)) for u in np.linspace(0,2*pi,M,endpoint=False)])
  G.append(G[0])
  def coilC(k,j,I):return [uv('coil',b/M,((k%8)+(a-k))/8) for a,b in I] if j not in (3,5) else 'ropesh'
  grid(G,coilC,W,.55,True,rev=False)
 # leather cinch and brass hook
 section(v(0,60.7,326),X,Y,Z,[(-12,4.5,6),(-10,4.8,6.2),(7,4.8,6.2),(9,4.5,6)],['hidehi','hide','hideedge'],W,8,.7,('brass','hideedge'),.5)
 ring(v(0,51,314),X,Z,Y,8.5,6.7,3.1,5.7,'Hips',True)
 ring(v(0,50,298),X,Z,Y,5.8,6.8,2.6,4.9,'Hips',True)
 twig([(0,42,298),(0,55,298),(0,56,309),(0,59,314)],2.65,'brass','Hips',8,.65)
def kit():
 straps();belt();pouches();wrench();coil()

