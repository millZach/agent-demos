from forms import *
from anatomy import torpos,surface,armpos,legpos
rng=np.random.default_rng(2140)
def stud(c,r,b,mat='stud',o=None,n=6):
 ball('Boss',c,(r,r*.71,r) if o is not None else (r,r*.95,r),'stud' if mat is None else mat,b,n,3 if r>4.4 else 2,orient=o,density=1.15)
def beltpos(t,offset=0,lift=0):
 c=cos(t)
 h=337+12*c+16*sm(c)**4+offset+2*sin(t*3-.5)
 x=(139+lift-offset*.045)*sin(t)
 d=-c*(120+7*c+lift+6*sm(c)**3)+offset*sm(c)*.31
 return stack(x,d,h)
def belt():
 b='Pelvis'
 t=sample(2*pi,48)[None,:]-pi
 sec=A([(-19,-8),(-20,1),(-18,5),(-15,5),(-13,4),(0,3),(13,4),(16,5),(18,5),(20,2),(19,-6)])
 p=beltpos(t,sec[:,0:1],sec[:,1:])
 add('Oxhide girdle',p,'belt',b,loop=True,density=1.25)
 for angle in [.46,1.31,1.82,2.47,2.85]:
  for s in (1,-1):stud(beltpos(angle*s,0,5),5.1,b,'iron')
 for s in (1,-1):
  for angle in [.31,.65,1.14,1.56,2.04,2.28,2.66,3.06]:
   stud(beltpos(angle*s,0,3.4),2.4,b)
 for angle in [-.84,.92,2.27,-2.29]:
  t=(angle+np.linspace(-.063,.063,6))[None,:]
  q=A([[-21,-7],[-24,-2],[-22,7],[-16,10],[6,9],[17,12],[22,10],[23,2],[21,-6]])
  p=beltpos(t,q[:,0:1],q[:,1:])
  add('Keeper',p,'keeper',b,wrap=False,loop=True,cap=False,density=1.2)
  for edge in [0,-1]:
   # flash the cut ends so there is no daylight through a keeper
   q=p[:,edge]
   k=q.mean(0)
   add('Keeper edge',np.stack([q,k+.02*(q-k)]),'hide',b,cap=[-1],rev=edge==0,density=.96)
 # central repoussé shield
 c=A([7,-141,365])
 shield(c,34.4,29.3,9.8,'Pelvis',7,0)
def shield(c,r,z,depth,b,count,angle):
 # concentric radial bevels
 t=sample(2*pi,26)[None,:]-pi
 rr=A([(.05,1),(.38,.93),(.65,.64),(.76,.41),(.79,.06),(.84,.32),(.94,.34),(.99,.12),(1,-.45),(.86,-.85)])
 a=rr[:,0:1]
 x=a*r*sin(t);d=-rr[:,1:]*depth
 p=c+stack(x*cos(angle)-d*sin(angle),d*cos(angle)+x*sin(angle),-a*z*cos(t))
 # CCW from inside
 add('Hammered rondel',p,'shield',b,rev=True,cap=[0],density=1.75)
 for i in range(count):
  a=i*2*pi/count
  x=.89*r*sin(a);d=-.41*depth
  stud(c+[x*cos(angle)-d*sin(angle),d*cos(angle)+x*sin(angle),-.89*z*cos(a)],r*.109,b)
def straps():
 for s in [1,-1]:
  b='Forearm'+ids(s)
  t=sample(2*pi,16)[None,:]-pi
  add('Bracer lining',armpos(t,np.linspace(278,364,8)[:,None],s,2.9),'hide',b,rev=s<0)
  for i,(h,w) in enumerate([(284,27),(302,27),(321,30),(342,28),(361,26)]):
   f=A([[-.52,-1],[-.51,4],[-.44,6],[.32,4.2],[.46,5.4],[.5,4],[.5,-1]])
   wave=sin(t+i*1.5)*4+cos(t*2+.3*i)*2.9
   p=armpos(t,h+w*f[:,0:1]+wave,s,f[:,1:]+1.25*(i%2))
   add('Tooled bracer '+str(i),p,'wrap',b,rev=s<0,density=1.28,info=i)
   for a in [-.2,1.4,-1.8]:
    stud(armpos(a+i*.35,h+5,s,5.7),1.95,b)
 for y in [510,542]:
  t=sample(2*pi,20)[None,:]-pi
  q=A([[-8,-2],[-8,2],[-6,4],[6,3.5],[8,2],[8,-2]])
  p=legpos(t,y+q[:,0:1]+7*sin(t-.7),-1,q[:,1:])
  add('Knee greave strap',p,'wrap','Leg.R',rev=True,info=1,density=1.35)
 ball('Greave liner',[-109,-52,530],[39,18,35],'hide','Leg.R',16,6)
 shield(A([-110,-63,531]),41.3,37,14,'Leg.R',8,-.185)
def sashpath(h,front):
 if front:
  cur=curve([[53,98],[80,105],[110,95],[146,75],[190,35],[225,-11],[262,-55],[291,-83],[319,-101],[347,-111]])
 else:
  cur=curve([[53,98],[80,97],[110,80],[146,43],[190,-1],[225,-36],[262,-69],[291,-89],[319,-105],[347,-111]])
 return cur(h)[...,0],cur.derivative()(h)[...,0]
def sashpos(h,w,raised,front):
 x,dx=sashpath(h,front)
 r=(1+dx*dx)**(-.5)
 x=x+w*r
 h=h-w*r*dx
 y=surface(x,h,front)
 if not front:y+=1.25*G((h-181)/35)+1*G((h-90)/19)
 if front:y-=2*G((h-214)/12)+1*G((h-177)/23)
 y+=(-1 if front else 1)*(raised+1.8+6*sm((144-h)/60)-17*sm((106-h)/41)-8*sm((h-312)/30))*(1+.5*(x/125)**2)
 return stack(x,y,h)
def sash():
 sec=A([[-16,-3],[-17,2],[-16,5],[-13,6],[-10,5],[0,5],[10,5],[13,6],[16,5],[17,2],[16,-3]])
 for front in [True,False]:
  h=np.linspace(69,343 if front else 326,37)[None,:]
  p=sashpos(h,sec[:,0:1],sec[:,1:],front)
  add('Baldric | '+('front' if front else 'back'),p,'sash','Body',wrap=False,loop=True,rev=front,density=1.37)
  for y in ([132,144,164,229,250,313] if front else [132,156,285,309]):
   stud(sashpos(y,0,6,front),2.33,'Body')
 # rounded tang buckle
 def strapframe(x,y,d):
  return sashpos(189+y*.72,x,d,True)
 path=[]
 for i,(x,y) in enumerate([(17,-12),(17,12),(-17,12),(-17,-12)]):
  for a in np.linspace((i-1)*pi/2,i*pi/2,4):
   path.append(strapframe(x+4*cos(a),y+4*sin(a),10.4))
 tube('Cast buckle',path,3.85,'iron','Body',8,axis=(0,1,0),loop=True,tilt=pi/8,density=1.6)
 tube('Tongue',[strapframe(1,i,13) for i in [-18,-14,-7,2,4]],[2,2.7,2.15,1.8,.8],'stud','Body',7)
 stud(strapframe(1,3,10),3.25,'Body','iron')
def shoulder():
 # splines over the shoulder, from gorget to outer edge
 rails=A([
 [[81,-66,115],[85,-64,94],[90,-58,72],[95,-43,57],[98,-18,46],[99,8,39],[97,31,39],[94,62,47],[89,88,61],[85,108,78],[78,119,98]],
 [[111,-70,124],[116,-68,105],[118,-60,87],[122,-42,69],[125,-20,57],[124,5,51],[120,32,50],[118,63,55],[114,92,70],[109,111,90],[105,121,112]],
 [[132,-67,148],[137,-64,131],[142,-57,109],[149,-40,85],[155,-18,74],[157,8,70],[153,38,68],[145,65,78],[140,89,91],[133,108,111],[129,116,132]],
 [[138,-67,173],[149,-61,165],[166,-48,150],[180,-33,141],[187,-14,133],[191,12,129],[190,42,126],[186,70,129],[178,95,135],[166,112,145],[154,119,160]]])
 rails[3,:,:2]+=[5,-3]
 # evaluate across and along
 def sheet(s,t):
  s,t=np.broadcast_arrays(s,t);out=[]
  for k in range(3):
   from scipy.interpolate import RectBivariateSpline
   cur=RectBivariateSpline([0,.33,.67,1],np.linspace(0,1,11),rails[:,:,k])
   out.append(cur.ev(s,t))
  p=stack(*out)
  p[...,0]+=sm(s)*5.2*sm((1-t)*4)*sm(t*5)
  p[...,1]+=5*(t-.48)*2-6*sm((t-.7)*4)*sm((s-.4)*2)
  p[...,2]-=1*sin(pi*t)*sin(pi*s)-5*sm(s)*sin(pi*t)
  return p
 def pos(s,t,d):
  p=sheet(s,t)
  a=sheet(s+.005,t)-sheet(s-.005,t);b=sheet(s,t+.005)-sheet(s,t-.005)
  n=unit(np.cross(b,a))
  return p+n*broad(d)
 b='Pauldron'
 for lo,hi,offset,mat in [(0,1,0,'plate'),(.74,1.08,-6,'lame')]:
  v=np.linspace(lo,hi,12 if lo==0 else 5)[:,None]
  u=np.linspace(0,1,21)[None,:]
  out=pos(v,u,offset)
  if lo>0:
   out[...,2]+=(v-lo)*47
   out[...,0]-=(v-lo)*14
  add('Blackened shoulder steel',out,mat,b,wrap=False,density=1.97)
  path=np.vstack((out[0,:-1],out[:-1,-1],out[-1,:0:-1],out[:0:-1,0]))
  # roll covers edge
  tube('Rolled edge',path,4.25 if not lo else 3.85,'iron',b,6,axis=(1,.3,1),loop=True,density=1.43)
  for idx in (range(0,len(path),4) if lo else range(0,len(path),3)):
   p=path[idx]
   stud(p,4,b,'stud')
 # laminated shoulder reinforcing strips, rivets
 for lo,hi in [(0,.115),(.9,1.)]:
  v=np.linspace(lo,hi,3)[:,None];u=np.linspace(0,1,21)[None,:]
  add('Plate border',pos(v,u,3.5),'trim',b,wrap=False,density=1.35)
  for t in np.linspace(.02,.98,10):stud(pos((lo+hi)*.5,t,5.75),3.32,b)
 for t in [0,.953]:
  v=np.linspace(.04,1,12)[:,None];u=np.linspace(t,t+.047,3)[None,:]
  add('Plate border',pos(v,u,3.1),'trim',b,wrap=False,density=1.35)
  for j in [.12,.37,.62,.87]:stud(pos(j,t+.0235,4.8),3.5,b)
def build():
 straps();belt();sash();shoulder()

def skirts():
 def skirtpos(t,h,off=0):
  s=sin(t);c=cos(t)
  z0=beltpos(t)[...,2]
  k=sm((h-z0+13)/125)
  width=130+31*k+5*sm((h-447)/70)
  depth=108+7*c+4*sm(c*3)+6*k+6*G((h-412)/53)
  folded=(sin(t*17+sin(.05*h)*.34)+.73*cos(t*28+.014*h)+.6*sin(t*40-.032*h)+.27*sin(t*67+.024*h))*(1.8+1.45*k)
  width+=folded+off;depth+=folded+off
  depth-=13*sm(c)**4*sm((427-h)/45)
  depth+=3.4*sin(t*13+.018*h)*k*sm(c*5)
  # drape across thighs
  return stack(s*width,-c*depth-sm(c*2)*sm((h-467)/110)*5,h)
 # ragged underskirt with an irregular scalloped edge
 n=82
 t=(sample(2*pi,n)-pi)[None,:]
 f=A([0,.2,.45,.71,.87,.96,1])[:,None]
 end=497+12*sin(t*8+1.13)+10*sin(t*14)+rng.uniform(-9,10,(1,n))+25*cos(t)**8
 h=mix(beltpos(t)[...,2]-7,end,f)-41*G((t+.755)/.29)*f**2
 t1=t+.048*sin(f*3+t*6)
 add('Kilt | gathered lining',skirtpos(t1,h),'kilt','Skirt',density=1.18,info=-1)
 for i in range(16):
  center=i*2*pi/16
  long=i%8==0
  span=.34 if long else .23
  n=32 if long else 17
  x=np.linspace(-1,1,n)[None,:]
  f=A([0,.24,.51,.71,.83,.925,.97,1])[:,None]
  tilt=rng.uniform(-.11,.11)
  if long:
   end=(604 if i==0 else 598)-105*abs(x+.11)-11*sin(x*12+i)-8*sin(x*20)-rng.uniform(0,22,(1,n))
   end[0,n//2-2]=605 if i==0 else 599
  else:
   peak=[0,518,478,498,527,498,479,526,0,520,484,512,530,503,493,523][i]
   end=peak-38*abs(x+tilt*2)+8*sin(x*6+i)+rng.uniform(-13,13,(1,n))
  end[0,4]-=25;end[0,-3]-=22
  if i==14:end-=21
  if i==15:end-=25
  t=center+x*span*(1-.27*f**4)+tilt*f**2+.028*sin(x*5+i+f*4)*f
  h=mix(beltpos(t)[...,2]-7,end,f)+sin(5*x+11*f)*1.65*f
  # gathered overlapping tatters
  offset=sm(f*6)*(7+2*(i%2==0)+sin(x*8)*2+2*sin(x*5+i+f*4)+(3 if long else 0))-2*(1-sm(f*4))
  p=skirtpos(t,h,offset)
  p[-3:,:,0]+=rng.uniform(-2.2,2.2,(3,n));p[-3:,:,1]+=rng.uniform(-1.6,1.6,(3,n))
  mask=np.ones((len(f)-1,n-1),bool)
  for _ in range(4):
   row=rng.integers(3,6);j=rng.integers(1,n-2)
   if rng.random()<.62:
    mask[row,j]=False
    cp=p[row:row+2,j:j+2].mean((0,1))
    weights=A([[.27,.75],[.75,.43]])
    p[row:row+2,j:j+2]=cp+(p[row:row+2,j:j+2]-cp)*broad(weights)
  add('Tatter %02d'%i,p,'kilt','Skirt',wrap=False,density=1.31,info=i,mask=mask)
def lantern():
 b='Lantern'
 # lantern on the right hip
 c=A([-114,-126,0])
 tube('Lamp hanger',[[-108,-88,341],[-110,-97,342],[-112,-110,349],[-112,-114,358],[-111,-110,364],[-110,-102,365],[-109,-94,359],[-108,-88,348]],np.tile([5,8],(8,1)),'hide','Pelvis',8,axis=(0,1,.21),loop=True)
 def cyl(h,r,mat='iron',k=10):
  loft('Horn lantern',[[y,*c[:2],u,u] for y,u in zip(h,r)],k,mat,b,ex=.93,density=1.52)
 ring('Hanger',[-109,-112,362],14,16,3.3,'iron',b,14,6,axes=[(.89,-.456,0),(0,0,1)])
 tube('Clasp',[[-110,-119,365],[-112,-124,368],[-114,-126,382]],5,'stud',b,8)
 cyl([374,377,382,398,399,404,406],[6,11,12,30,32,32,26])
 cyl([405,408,447,452],[23,25,25,23],'horn',8)
 cyl([450,452,457,461,464],[26,32,32,27,9])
 for z,r in [(399,31),(406,26),(427,26),(450,26),(457,31)]:
  ring('Cage band',c+[0,0,z],r,r,1.46,'stud',b,10,5,axes=[(1,0,0),(0,1,0)])
 for i in range(8):
  a=pi*i/4;x=26*sin(a);d=-26*cos(a)
  tube('Lantern stave',c+[[x,d,404],[x,d,453]],2.62,'iron',b,6,axis=(1,0,0))
  for y in [402,455]:stud(c+[1.12*x,1.12*d,y],1.95,b)
def keys():
 b='Keys'
 tube('Key hanger',[[116,-82,338],[116,-97,339],[117,-110,344],[117,-114,353],[116,-110,360],[116,-98,360],[116,-91,354],[116,-84,349]],np.tile([6,9],(8,1)),'hide','Pelvis',8,axis=(0,1,.21),loop=True)
 ring('Jailer ring',[116,-111,377],22,23,4.5,'iron',b,22,7,axes=[(.89,.456,0),(0,0,1)])
 for i,(x,d,y,dx,L) in enumerate([(102,-118,395,-9,69),(116,-111,402,5,70),(131,-103.5,393,14,67)]):
  v=unit(A([dx,-21,L]));w=A([v[2],0,-v[0]])
  a=A([x,d,y])
  ring('Bow',a,8.1,9.7,2.92,'stud',b,13,6,axes=[unit([-.46,.88,.15]),v])
  tube('Key barrel',a+broad(A([8,11,14,16,L-11,L-6,L-2,L]))*v,[4,6,5,3.6,4.45,5.7,5.4,3.4],'iron',b,8)
  r=1 if i==0 else -1
  for j in [0,1]:
   u=a+(L-7-9*j)*v+r*2.65*w
   tube('Key ward',[u,u+7*r*w,u+(10+3*j)*r*w],[3.5,4.4,3.25],'stud',b,5)
def build():
 straps();belt();sash();shoulder();skirts();lantern();keys()
