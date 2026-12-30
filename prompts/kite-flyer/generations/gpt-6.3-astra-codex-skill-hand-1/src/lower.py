from core import *
def legbones():
 for s,suf in sides:
  bone('Thigh'+suf,(s*35,0,336),(s*69,-5,510),'Pelvis')
  bone('Shin'+suf,(s*69,-5,510),(s*99,8,690),'Thigh'+suf)
  bone('Foot'+suf,(s*99,8,690),(s*113,-39,738),'Shin'+suf)
  bone('Toe'+suf,(s*113,-39,738),(s*121,-68,738),'Foot'+suf)
def legweight(p,suf):
 x,y,z=p;x=abs(x)
 if z<438:
  spread=sm(z,314,399)
  amount=sm(z+sm(x,3,36)*12,315,391)*(.63+.37*sm(x,0,23))
  return wmix('Pelvis',wmix('Thigh'+suf,'Thigh'+('.L' if suf=='.R' else '.R'),.5*sm(x,18,0)),amount)
 return wmix('Thigh'+suf,'Shin'+suf,sm(z,467,551))
def pants():
 g=Geo('09   Parachute trousers','Pelvis',.75)
 seam={}
 for s,suf in sides:
  R=[];U=[]
  def point(p):
   if abs(p[0])<.001:
    key=tuple(round(v,3) for v in p[1:])
    if key in seam:return seam[key]
    seam[key]=g.v(p,legweight(p,suf))
    return seam[key]
   return g.v(p,legweight(p,suf))
  for j,(d,r,y,b) in enumerate([(291.3,46,-.5,33.2),(297,50,-.6,36.4),(305,53,-.7,38.7),(318,58,0,41),(337,64,1,44),(351,67,1,43),(360,69,.5,40)]):
   rr=[];uu=[]
   for i in range(13):
    t=pi*i/12
    x=r*sin(t);v=y-b*copysign(abs(cos(t))**.87,cos(t))
    z=d
    if j==6:
     x=r*(.72*sin(t)+.28*sin(t)**2)
     v=y-b*copysign(abs(cos(t))**.75,cos(t))*(.75+.25*sm(sin(t),0,.43))
     z+=6*sm(sin(t),.6,0)
    rr.append(point((s*x,v,z)));uu.append((28+i*14,d+(.6*(z-d))))
   R.append(rr);U.append(uu)
  k='cargo'+str(s)
  g.join(R,k,U,False,s<0)
  last=R[-1]
  R=[[point((0,0,371)),point((0,-13,370))]+last+[point((0,13,370))]]
  U=[[(0,371),(14,369)]+U[-1]+[(210,369),(224,371)]]
  legs=[(379,36,-1,35,40.5),(396,39,-1.7,35.5,40),(426,45,-2.8,35.5,39.5),(455,52,-3.7,35,40.6),(476,58,-4,34.5,41.5),(489,62,-4,33,41),(507,68,-3,31,38),(519,72,-1,31,37),(538,75,2,35.5,39),(550,77,4,37,41),(560,79,4.5,34,38),(580,84,4,29.5,32),(590,85,4,30.6,35.5),(599,88,5,33.5,39.2),(607,89,6,32.2,37),(615,91,7,26.6,30),(620,92,7,22,26),(624,93,7,22,24),(628,94,7,17.6,19)]
  for j,(d,x,y,r,b) in enumerate(legs):
   rr=[];uu=[]
   for i in range(17):
    t=i*pi/8
    f=sm(d,427,561)
    wrinkle=f*(1.3*cos(t*3+s*j*.5)+.82*sin(5*t+s*j*.9))
    u=x-(r+wrinkle)*cos(t);v=y-(b+wrinkle)*sin(t)
    z=d+f*(sin(t*3+j*.76)*1.25+sin(2*t+s*j*.4)*1.5)
    if i!=16:rr.append(point((s*u,v,z)))
    uu.append((i*14,d))
   R.append(rr);U.append(uu)
  g.join(R,k,U,True,s<0,caps=(None,'khaki'))
  g.body([(619,s*93,7,17.7,19),(625,s*94,7,19.5,21.5),(640,s*96,7,18.4,21),(643,s*96,7,17,19.4)],'elastic',14,weight=lambda *args:'Shin'+suf,coord=lambda j,i,t,p:(i*9,[0,5,22,25][j]),cap='khaki',modify=lambda j,i,t,p:p+dz(-s*2.4*sin(t)))
 g.build()
def pockets():
 g=Geo('10   Cargo pockets','Pelvis',.71)
 for s,suf in sides:
  # Pouch fronts lie on an arc around the thigh.
  outward=unit([s*.978,0,-.19]);p=back(1);down=unit(np.cross(outward,p))*s
  center=np.array([s*85.6,-1.,434.2])
  wrap(g,center,outward,down,82,'twill',s,lambda pt:legweight(pt,suf))
 g.build()
def belt():
 g=Geo('11   Harness','Pelvis',.78)
 g.body([(286.5,0,0,52,39.2),(288,0,0,54.7,41.25),(304.6,0,0,55,41.6),(306.5,0,0,53,40.6)],'strap',24,shape=.91,coord=lambda j,i,t,p:(t*53,[.4,2.6,19.5,21.6][j]),cap='bark',angle=-pi)
 for s,suf in sides:
  for j,t in enumerate((.6,1.37,2.58)):
   t*=s;a=axis(t);b=pol(t)
   g.block(A([56*sin(t),-42*cos(t),296]),(a,-b,dz(1)),(6.2,5,22.4),1.2,'linen' if j!=1 else 'hide','tan' if j!=1 else 'bark')
 # buckle with mitred corners
 for x,z,w,h in [(0,286,24,3.2),(0,306,24,3.2),(-11.7,296,3.3,19.4),(11.7,296,3.3,19.4),(-7,296,11,2.5)]:
  g.block(A([x,-44-(z==296 and w>8)*1.6,z]),(right(1),back(1),dz(1)),(w,3.4,h),0,'steel','iron')
 g.tube([(-1,-45.5,296),(-1,-46.3,296)],1.5,'iron',7)
 g.build()
def spool():
 s=-1;center=np.array([-81.,-23.,332.]);a=unit([.938,-.32,.187]);up=unit(np.cross(a,dz(1)));d=unit(np.cross(a,up))
 b=bone('Reel',(-55,-19,295),center,'Pelvis')
 b2=bone('Spindle',center,center-a*25,b)
 g=Geo('12   Line & reel',b2,.64)
 g.sweep([center-a*15,center+a*15],lambda j:(up,d),[27,27],'line',20,caps='khaki',coords=lambda j,i:(j*40,i*9))
 for s in [-1,1]:
  # rolled wood edges, radial grain, axle seat
  R=g.sweep([center+s*(a*v) for v in (12,13.3,17.8,19)],lambda j:(up,d*s),[32,34,34,32.5],lambda j,i:['belt','hide','oak'][j],20,caps=False)
  g.face(R[0],'belt')
  g.face(R[-1],'whorl',[(33*cos(i*pi/10),33*sin(i*pi/10)) for i in range(20)],True)
  g.tube([center+s*a*18,center+s*a*20.5],4.3,'belt',10)
 c=center-a*19+up*22-d*2.25
 k=A([-97.5,-62.5,331.2])
 g.tube([c,c-a*3.4,k-a*1.65,k],[3.6,3.8,3.4,3.7],'belt',8)
 h=unit([.997,.025,.077])
 g.tube([k+h*10.8,k+h*8.7,k-h*9.2,k-h*10.75],[3.9,5.35,5.35,3.8],'hide',10)
 g.tube([k+h*9,k+h*11.23],1.7,'bark',7)
 g.tube([k-h*9,k-h*11.23],1.65,'bark',7)
 g.bind=b
 g.block(A([-56,-17,305]),(right(1),back(1),dz(1)),(15,17,31),3,'hide','bark',uvfn=None)
 g.tube([(-56,-25.3,295),(-56,-26.2,295)],2.1,'brass',7)
 g.block(A([-62,-12,323]),(right(1),back(1),dz(1)),(10,11,33),2,'belt','bark')
 g.build()
def pouch():
 center=A([73.8,-2.3,331.]);out=unit([.982,0,-.184]);d=unit([.184,0,.982])
 b=bone('Satchel',(51,-1,295),center,'Pelvis')
 g=Geo('13   Belt pouch',b,.58)
 for u in [-1,1]:
  g.block(A([54,u*15-1,302]),(back(1),-right(1),dz(1)),(7,19,30),2,'bag','bark')
  g.block(A([46.5,u*27-1,302]),(right(1),back(1),dz(1)),(7,8,27),1.75,'hide','belt')
  g.tube([(46.5,u*30.5-1,294),(46.5,u*32.-1,294)],1.4,'brass',6)
 wrap(g,center,out,d,56,'oilskin',1,lambda p:b)
 g.build()

def wrap(g,center,out,down,H,fabric,s,w):
 cloth=fabric=='twill'
 # Saddle-shaped gussets hug both the front and rear planes of the hip.
 coords=[(0,7.5),(13,7),(19,5),(26,1.8),(29,-3),(33,-9),(36,-16),(38.5,-21)] if cloth else [(0,7),(10,7),(18,6),(23,1),(27,-6),(30,-13),(33,-22),(35,-29)]
 reverse=[(-v,q)for v,q in coords[:0:-1]]
 geom=A(reverse+coords)
 n=len(geom)
 for flap in (0,1):
  R=[];U=[];rim=[]
  height=27 if flap else H
  for j,y in enumerate([0,2.35,height-4.5,height-2.2,height]):
   rr=[];uu=[]
   for i,(z,t) in enumerate(geom):
    edge=i in (0,n-1)
    sec=abs(i-7)
    a=unit(geom[min(n-1,i+1)]-geom[max(0,i-1)])
    normvec=out*a[0]-back(a[1]);tangent=out*a[1]+back(a[0])
    bevel=(1.65 if j in (0,4) or edge else 0)
    pos=center+out*t+back(z)+normvec*((4.1 if flap else 0)-bevel)
    tip=0
    if edge:
     if j in (0,4):pos-=copysign(2,z)*tangent;tip=1.7 if not j else -2.6
    h=y-H/2+tip
    if flap:
     h+=(-1.3 + y/height*([-1.1,-1.8,-2.1,-1.6,-.6,.9,2.2,-.75][sec]))
    if not flap:h+=sm(y,height-8,height)*(-1.8 if edge else .2)
    pos=pos+down*h
    rr.append(g.v(pos,w(pos)))
    uu.append((i,(y/height-.5)*(30 if flap else 88)))
   R.append(rr);U.append(uu)
  # a bound flap folds over both corners
  for j in range(len(R)-1):
   for i in range(n-1):
    mn,mx=0,14
    def uvp(j,i):return ((i-mn)/(mx-mn)*58-29,U[j][i][1])
    ids=[R[j][i],R[j+1][i],R[j+1][i+1],R[j][i+1]]
    g.face(ids,fabric+('flap' if flap else 'bag'),[uvp(j,i),uvp(j+1,i),uvp(j+1,i+1),uvp(j,i+1)],s<0)
  rim=R[0]+[r[-1] for r in R[1:-1]]+R[-1][::-1]+[r[0] for r in R[-2:0:-1]]
  inner=[]
  for v in rim:
   q=g.V[v]-center;z=q[1]
   pt=g.V[v]-out*(3.4 if flap else 15)*sm(np.dot(q,out),-25,1)-back(z*(.1 if flap else .26))
   inner.append(g.v(pt,w(pt)))
  sides='canvas' if cloth else 'suede'
  g.join([rim,inner],sides,lambda j,i:(j*24,i*180/len(rim)),flip=s>0)
  # closed return on the back wraps inside the garment
  g.face(inner,'khaki' if cloth else 'bag',flip=s<0)
def footwear():
 g=Geo('14   Trail boots','Pelvis',.64)
 l=Geo('15   Tangerine laces','Pelvis',0)
 for s,suf in sides:
  theta=s*.406;F=axis(theta);B=-pol(theta);O=A([97.3*s,7,0])
  def place(x,y,z):return O+F*x+B*y+dz(z)
  def wt(y,z):
   toe=sm(y,-39,-63)
   return wmix('Shin'+suf,wmix('Foot'+suf,'Toe'+suf,toe),sm(z,658,708))
  def rings(data,n,k,cap,uvfn,sole=False,pad=False):
   R=[];U=[]
   for j,(z,f,b,r,shape) in enumerate(data):
    rr=[];uu=[]
    for i in range(n+1):
     t=(i/n*2-1)*pi
     x=r*copysign(abs(sin(t))**shape,sin(t));y=(b+f)/2-(b-f)/2*copysign(abs(cos(t))**shape,cos(t))
     u=y
     x*=1+.09*sm(z,691,719)*sm(y,-32,-63)-.12*sm(z,690,727)*sm(y,-20,14)
     if z<660:x-=s*sm(z,661,637)*3.3
     if pad:z1=z+1.5*sin(t)*s
     elif sole:z1=z-3.5*sm(y,-51,-82)-(3.+5.6*sm(z,738,750))*sm(y,-45,-23)*sm(y,4,-4)
     else:z1=z-3.5*sm(y,-51,-82)*sm(z,721,740)-(3.+5.6*sm(z,738,750))*sm(y,-45,-23)*sm(y,4,-4)*sm(z,728,740)
     if i<n:rr.append(g.v(place(x,y,z1),wt(y,z)))
     uu.append(uvfn(j,i,t,z))
    R.append(rr);U.append(uu)
   if not sole:return g.join(R,k,U,caps=cap)
   g.join(R,k,U,caps=(cap,None))
   ring=R[-1]
   for i in range(n//2):
    q=[ring[i],ring[i+1],ring[(-i-1)%n],ring[-i%n]]
    g.face(list(dict.fromkeys(q)),cap,flip=True)
  # sock
  rings([(635,-15,14,13,.9),(655,-15,14,14,.9)],12,'hide','bark',lambda *a:None)
  # shaft / vamp / toe
  D=[(642,-20,16,14.5,.85),(650,-23,20,18,.86),(668,-22.2,19,18,.84),(676,-23.2,20.5,18.4,.84),(684,-25.5,21,18,.85),(689,-28,23.2,19.5,.83),(694,-31,22,19.8,.82),(701,-41,25,20.1,.84),(709,-53,27.7,21,.8),(715,-61,29,21.8,.76),(718,-71,29.6,22,.74),(721,-78,30.2,22.5,.72),(726,-80,30.7,23,.7),(733,-80.5,30.7,23.3,.7),(739,-80,30,23,.72)]
  rings(D,16,'leather','deep',lambda j,i,t,z:(109.9*t/pi,z))
  rings([(646,-24,21,19,.84),(648,-25,22,20.5,.83),(665,-25,22,20.3,.83),(667,-23,20,19.2,.84)],16,'padding','deep',lambda j,i,t,z:(80*t/pi,[0,2,20,22][j]),pad=True)
  rings([(735,-81,31,23.5,.7),(737,-82,32,24.8,.7),(740,-82,32.5,24.9,.69),(750.5,-82,32,24.8,.69),(750.97,-81,31.5,24,.7)],24,'outsole','rubber',lambda j,i,t,z:(149*t/pi,[.1,2,4,18,20][j]),sole=True)
  # Raised segmented heel

  def lace(path,r=1.35):
   l.tube([place(*p) for p in path],r,'cord',5,up=(0,-1,-.65),caps='lace',w=lambda j,i:wt(*path[j][1:]),coords=lambda j,i:(2*i,j*6))
  # In the eyelets, alternating over/under
  studs=[(9.1,-22.4,657),(10.6,-19.6,670),(10.8,-21.,680),(11.3,-24.3,691),(12,-32.2,700),(12.5,-43.5,708),(12.8,-53,714)]
  for k in range(1,6):
   x,y,z=studs[k];x1,y1,z1=studs[k+1]
   for v in (-1,1):
    lift=2.15 if v==(-1)**k else 0
    lace([(x*v-s*sm(z,661,637)*3.3,y+2,z),(x*v*.86,y-4,z-.8),(0,(y+y1)*.5-6-lift,(z+z1)*.5-1.3-lift*.4),(-x1*v*.87,y1-4,z1-1.7),(-x1*v,y1+2,z1)])
  lace([(-13,-53,714),(-10,-58,712),(0,-60,712),(10,-58,712),(13,-53,714)],1.8)
  for v in (-1,1):
   lace([(0,-28,657),(6*v,-27.5,656),(11*v,-25,654),(11.6*v,-20,653)],2.1)
   lace([(1*v,-29,657),(4*v,-30,661),(9*v,-28,665),(11*v,-24,667)],[2,2.1,2,.9])
   lace([(1*v,-27,657),(2*v,-27,664),(9*v,-24,669),(11*v,-19,671)])
  lace([(0,-27,653),(0,-28,655),(0,-28.4,659),(0,-27,660)],[2.5,3.5,3.4,2])
 g.build();l.build()
