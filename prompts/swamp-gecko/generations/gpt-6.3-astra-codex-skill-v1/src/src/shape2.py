from math import *
from mathutils import Vector, Matrix, Quaternion
import bpy,bmesh
V=Vector
def sat(x):return min(1,max(0,x))
def sm(x):
 x=sat(x);return x*x*(3-2*x)
def signed(x,p):return copysign(abs(x)**p,x)
def mix(a,b,t):return a+(b-a)*t
def unit(v):return V(v).normalized()
def pair(a,b):return (min(a,b),max(a,b))
def mirror(v,d):return V((v[0]*d,v[1],v[2]))
def only(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
parts={}
class Cage:
 def __init__(self,name,kind):
  self.name=name;self.kind=kind;self.v=[];self.f=[];self.tags=[];self.seams=set();self.pins=set();self.rings=[]
 def add(self,p,*tag):
  self.tags.append(tuple(tag)+(0,)*(4-len(tag)));self.v.append(tuple(p));return len(self.v)-1
 def seam(self,a,b):self.seams.add(pair(a,b))
 def cut(self,r):
  for a,b in zip(r,r[1:]+r[:1]): self.seam(a,b)
 def bridge(self,a,b,cut=None,skip=()):
  for k in range(len(a)):
   if k in skip:continue
   j=(k+1)%len(a);self.f.append([a[k],a[j],b[j],b[k]])
  if cut!=None:self.seam(a[cut],b[cut])
 def cap(self,a,p,cut=None):
  for k in range(len(a)):self.f.append([a[k-1],a[k],p])
  if cut!=None:self.seam(a[cut],p)
 def skin(self,r,cut=0,closed=False):
  for a,b in zip(r,r[1:]+([r[0]] if closed else [])):self.bridge(a,b,cut)
  if closed:self.cut(r[0])
  self.rings.extend(r)
 def obj(self):
  obj=make(self.name,self.v,self.f,self.seams)
  self.ob=obj; parts[self.name]=self
  return obj
def make(name,v,f,seams=()):
 m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
 bm=bmesh.new();bm.from_mesh(m)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 for e in bm.edges:
  if pair(*[u.index for u in e.verts]) in seams:e.seam=True
 bad=[e for e in bm.edges if not e.is_manifold]
 if bad:print('WARNING',name,len(bad),'nonmanifold')
 bm.to_mesh(m);bm.free();m.update()
 for p in m.polygons:p.use_smooth=True
 obj=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(obj)
 return obj

# Axial stations. Root of tail continues the same topology as the chest.
body=[
# x, y, z, horizontal, vertical
(0,-.997,.968,.346,.313),(0,-.892,.950,.503,.439),
(0,-.777,.908,.600,.506),(0,-.660,.864,.659,.55),(0,-.530,.831,.710,.594),
(0,-.388,.814,.758,.631),(0,-.244,.803,.799,.66),
(0,-.08,.8,.839,.679),(0,.113,.795,.876,.693),(0,.30,.787,.896,.689),
(0,.482,.770,.890,.676),(0,.641,.757,.858,.65),
(0,.765,.745,.822,.613),(0,.91,.733,.770,.572),
(0,1.053,.714,.700,.523),(0,1.186,.691,.616,.464),
(0,1.303,.653,.525,.394),(0,1.425,.606,.442,.342),
(.006,1.563,.555,.420,.318),(.020,1.712,.513,.44,.339),
(.04,1.89,.477,.491,.384),(.080,2.073,.459,.522,.407),
(.151,2.260,.451,.528,.410),(.253,2.435,.45,.510,.403),
(.380,2.598,.453,.465,.373),(.528,2.73,.461,.417,.332),
(.692,2.841,.476,.366,.295),(.859,2.925,.507,.305,.251),
(1.027,2.983,.569,.238,.204),(1.181,3.011,.66,.173,.157),
(1.302,3.012,.769,.122,.115),(1.394,2.996,.869,.082,.078),
(1.456,2.97,.933,.050,.050)]
def axis(i):return V(body[i][:3])
def limb(h):
 if not h:
  j=[(.57,-.502,.74),(1.035,-.263,.448),(1.154,-.848,.163)]
  poses=[(*j[0],.26,.252),(.744,-.438,.644,.24,.229),(.898,-.338,.552,.213,.211),(.997,-.289,.499,.197,.196),(*j[1],.194,.187),(1.082,-.325,.389,.189,.182),(1.12,-.437,.323,.174,.163),(1.141,-.561,.265,.149,.144),(1.153,-.680,.216,.122,.122),(1.157,-.777,.187,.111,.11),(*j[2],.111,.103)]
  f=unit((.462,-.887,0))
 else:
  j=[(.598,.898,.642),(1.09,.529,.422),(1.249,1.112,.159)]
  poses=[(*j[0],.285,.28),(.752,.785,.586,.295,.288),(.915,.644,.536,.292,.277),(1.035,.557,.489,.257,.238),(*j[1],.22,.221),(1.145,.605,.366,.210,.192),(1.181,.739,.307,.195,.17),(1.161,.864,.252,.157,.144),(1.159,.985,.208,.125,.126),(1.183,1.065,.18,.111,.113),(*j[2],.107,.107)]
  f=unit((.988,-.157,0))
 return [V(p) for p in j],f,poses
def trunk():
 m=Cage('01 • Ripple | body, limbs & tail','body')
 n=32;rs=[]
 for i,(_,_,_,w,h) in enumerate(body):
  c=axis(i);a=unit(axis(min(len(body)-1,i+1))-axis(max(i-1,0))) if i>16 else V((0,1,0))
  b=unit((a.y,-a.x,0));up=b.cross(a)
  r=[]
  for k in range(n):
   t=k*tau/n
   if (2<i<6 or 10<i<14) and (5<k<11 or 21<k<27):
    r.append(-1);continue
   p=c+b*w*sin(t)+up*h*signed(cos(t),.94)
   r.append(m.add(p,0,i,sin(t),cos(t)))
  rs.append(r)
  if i:
   skip=list(range(5,11))+list(range(21,27)) if 2<i<=6 or 10<i<=14 else []
   m.bridge(rs[i-1],r,n//2,skip)
  if i in (2,17,29):m.cut(r)
 m.cap(rs[0],m.add((0,-1.108,.992),0,-1),16)
 m.cap(rs[-1],m.add((1.504,2.946,.967),0,33),16)
 for d in (1,-1):
  for h,start in enumerate((2,10)):
   j,f,poses=limb(h)
   def hole(u,k):return rs[start+u][(k*d)%n]
   r=([hole(u,5) for u in (2,3)]+[hole(4,k) for k in range(5,11)]+[hole(u,11) for u in range(4,0,-1)]+[hole(0,k) for k in range(11,5,-1)]+[hole(u,5) for u in (0,1)])
   m.cut(r)
   side=V((-f.y,f.x,0));up=V((0,0,1))
   arm=[r]
   for i,pose in enumerate(poses[1:],1):
    c=V(pose[:3]);w,b=pose[3:]
    a=unit(V(poses[min(i+1,10)][:3])-V(poses[i-1][:3]))
    if i==10:a=f
    if h and i>=9:
     a=unit((.61,.60,-.49)) if i==9 else unit((.953,.176,-.315))
    if i==4:a=unit((.72,-.09 if not h else .08,-.83))
    lateral=unit((1 if not h else -1,.35,0)) if i>4 else V((0,1,0))
    if h and i==9:lateral=V((-.657,.75,0))
    if i==10:lateral=side
    if not h and i==9:lateral=side
    t=unit(a.cross(lateral));s=unit(t.cross(a))
    r1=[]
    for k in range(20):
     ang=k*tau/20
     p=c+s*w*sin(ang)+t*b*cos(ang)
     if i==1:
      p=mix(mirror(m.v[r[k]],d),p,.60)
      p.x+=.032
     r1.append(m.add(mirror(p,d),d*(1+h),i,k,0))
    m.bridge(r,r1,10);r=r1
    arm.append(r)
    if i==9:m.cut(r)
   # palm cross-section to a flat web at the base of each digit
   wrist=j[2];palm=1.015 if h else 1.
   for i,(u,z,w,b,flat) in enumerate(((.057,.124,.145,.096,.18),(.130,.096,.203,.086,.57),(.204,.072,.223,.067,1.))):
    r1=[]
    for k in range(20):
     ang=k*tau/20
     x=mix(sin(ang),max(-1,min(1,(5-abs(k-5) if k<=15 else k-20)/4)),flat)
     y=mix(cos(ang),max(-1,min(1,5-abs(k if k<=10 else k-20))),flat)
     p=wrist+f*(u-.044*x*x*flat)*palm+side*x*w*palm
     p.z=z+y*b*(1-.24*x*x)
     r1.append(m.add(mirror(p,d),d*(1+h),i+11,k,0))
    m.bridge(r,r1,10);r=r1
    arm.append(r)
   # relax inner radii while preserving the outer joint silhouette
   for iteration in range(11):
    new={}
    for k in range(20):
     for i in range(1,13):
      ids=[arm[jj][kk%20] for jj,kk in ((i-1,k),(i+1,k),(i,k-1),(i,k+1))]
      key=arm[i][k];v=V(m.v[key])
      a,b,l,r2=[V(m.v[u]) for u in ids]
      weight=.46 if iteration<2 else .08
      if 2<=i<=6:
       inner=(1 if h else -1)*sin(k*tau/20)
       weight=max(weight,sm((inner+.14)/1.10)*.89)
      if h and 7<=i<=12:weight=max(weight,sm((-sin(k*tau/20)+.24)/.98)*.89)
      new[key]=tuple(mix(v,(a+b)*.44+(l+r2)*.06,weight))
    for key,v in new.items():m.v[key]=v
   mids=[r[-5]]+[m.add((V(m.v[r[k]])+V(m.v[r[10-k]]))*.5+mirror(f,d)*.014,d*(1+h),13,k,0) for k in (-2,0,2)]+[r[5]]
   for q in range(4):
    k=-3+q*2
    rr=[r[k],r[k+1],mids[q+1],r[10-k-1],r[10-k],r[10-k+1],mids[q],r[k-1]]
    m.cut(rr)
    x=k*.25
    center=wrist+f*(.204-.044*x*x)*palm+side*x*.223*palm
    angle=[-1.04,-.345,.325,1.05][q];length=[.258,.344,.351,.261][q]*palm
    forward=f*cos(angle)+side*sin(angle);l=unit(up.cross(forward))
    for b,(t,w,z,hgt) in enumerate(((.095,.049,.062,.048),(.32,.041,.059,.04),(.535,.038,.052,.036),(.687,.056,.046,.042),(.817,.071,.045,.045),(.937,.056,.044,.039),(.993,.032,.044,.024))):
     new=[]
     for a in range(8):
      ang=tau*a/8;ac=unit(mix(side,l,sm(t*2+.23)))
      p=center+(f*(1-t)*.23+forward*(.77+.23*t))*length*t+ac*sin(ang)*w*palm
      p.z=z+cos(ang)*hgt
      new.append(m.add(mirror(p,d),d*(1+h),14+t*4,q,a))
     m.bridge(rr,new,4);rr=new
    p=center+forward*length*1.022;p.z=.044
    m.cap(rr,m.add(mirror(p,d),d*(1+h),18.1,q,0),4)
 return m.obj()

# Sculpted cheek and smile profile, from chin through nose to crown.
headrings=[
# z   width  front depth    rear depth   mouth offset  indentation
(.517,.391,.409,.346,.22,0),(.542,.639,.671,.491,.33,0),
(.592,.836,.818,.620,.49,0),(.677,.975,.897,.750,.67,0),
(.758,1.046,.941,.812,.85,0),(.82,1.092,.964,.843,.955,0),
(.852,1.110,.966,.858,1,0),(.875,1.12,.962,.867,1,.014),
(.903,1.132,.964,.882,1,.047),(.936,1.143,.982,.897,1,.015),
(.967,1.156,.997,.908,1,0),(1.045,1.184,1.001,.937,.95,0),
(1.151,1.204,.989,.954,.79,0),(1.295,1.201,.935,.935,.51,0),
(1.420,1.165,.858,.895,.27,0),(1.542,1.067,.779,.83,.11,0),
(1.653,.911,.655,.729,0,0),(1.747,.721,.525,.597,0,0),
(1.81,.477,.367,.428,0,0),(1.842,.246,.205,.228,0,0)]
def smile(t):return .209*exp(-((abs(t)-1.17)/.53)**2)+.012*cos(5*t)+.025*sin(t)*exp(-((abs(t)-1.17)/.4)**2)
def headp(r,t):
 z,w,fd,bd,f,g=r
 t=(t+pi)%tau-pi; u=1-sm((abs(t)-1.09)/.31)
 x=(w-u*g)*signed(sin(t),.891)
 y=-1.03-((fd if cos(t)>0 else bd)-u*g)*signed(cos(t),.883)
 return V((x,y,z+smile(t)*f))
def head():
 m=Cage('02 • Smile | head','head');rs=[]
 for i,r in enumerate(headrings):
  rr=[]
  for k in range(48):
   t=((k+24)%48-24)*tau/48
   rr.append(m.add(headp(r,t),i,t,cos(t),sin(t)))
  rs.append(rr)
 m.skin(rs,24);m.cut(rs[4]);m.cut(rs[15])
 m.cap(rs[0],m.add((0,-1.054,.506),-1,0),24)
 m.cap(rs[-1],m.add((0,-1.025,1.854),20,0),24)
 return m.obj()

def orbit():
 n=unit((.475,-.872,.116));x=unit((-n.y,n.x,0));u=n.cross(x)
 c=V((.686,-1.536,1.468))
 return c,n,x,u
def eyes():
 c,n,x,u=orbit()
 for d,suf in ((1,'L'),(-1,'R')):
  # raised, fleshy hood and recessed dark eyelid
  m=Cage('03 • Hoods.'+suf,'hood');rs=[]
  profile=[(-.503,.145),(-.428,.271),(-.327,.383),(-.193,.461),(-.057,.498),(.033,.492),(.104,.468),(.157,.434),(.19,.398),(.186,.367),(.158,.344),(.102,.336),(.023,.322),(-.109,.300),(-.228,.240),(-.288,.135)]
  for i,(dc,rad) in enumerate(profile):
   rr=[]
   for k in range(32):
    t=k*tau/32
    top=sm((cos(t)+.48)/1.35)
    p=c+n*(dc+.03*top*sm(i/7))+ (x*sin(t)+u*cos(t))*(rad+top*.032*sm(i/3)*(1-sm((i-5)/4)))
    p.z+=.03*max(0,cos(t))**2*sm(i/2)*(1-sm((i-6)/4))
    rr.append(m.add(mirror(p,d),i,sin(t),cos(t),d))
   rs.append(rr)
  m.skin(rs,16);m.cut(rs[5]);m.cut(rs[11])
  m.cap(rs[0],m.add(mirror(c-n*.542,d),-1,0,0,d),16)
  m.cap(rs[-1],m.add(mirror(c-n*.314,d),16,0,0,d),16)
  m.obj()
  # eye
  m=Cage('04 • Amber.'+suf,'eye');rs=[]
  for i,a in enumerate([.106,.218,.328,.438,.551,.662,.778,.901,1.041,1.18,1.345,1.54,1.80,2.12,2.52,2.855]):
   rr=[]
   for k in range(32):
    t=k*tau/32;v=n*cos(a)+(x*sin(t)+u*cos(t))*sin(a)
    rr.append(m.add(mirror(c+v*.405,d),v.dot(x),v.dot(u),v.dot(n),d))
   rs.append(rr)
  m.skin(rs,None);m.cut(rs[10])
  m.cap(rs[0],m.add(mirror(c+n*.405,d),0,0,1,d))
  m.cap(rs[-1],m.add(mirror(c-n*.405,d),0,0,-1,d))
  m.obj()
 # smile ink variable profile
 m=Cage('05 • Grin','mouth');rs=[]
 for i in range(31):
  t=(i-15)*1.23/15
  ps=headp(headrings[8],t)
  along=unit(headp(headrings[8],t+.0001)-headp(headrings[8],t-.0001))
  normal=unit((along.y,-along.x,0));top=normal.cross(along)
  f=1-sm((abs(t)-1.142)/.12)
  ps+=normal*.03
  rr=[]
  for k in range(8):
   a=tau*k/8
   rr.append(m.add(ps+top*(.026+.016*(abs(t)/1.2)**2)*cos(a)*f+normal*.025*sin(a)*f,t,cos(a)))
  rs.append(rr)
 m.skin(rs,6)
 for i in (-1,0):
  p=sum((V(m.v[k]) for k in rs[i]),V())/8
  m.cap(rs[i],m.add(p,1.23 if i else -1.23,0),6)
 m.obj()
 # nose
 for d,suf in ((1,'L'),(-1,'R')):
  m=Cage('06 • Nose.'+suf,'nose')
  n=unit((.24,-1,.32));s=unit((-n.y,n.x,0));u=n.cross(s)
  c=V((.275,-1.996,1.211))
  rs=[]
  for i,(dep,w) in enumerate([(-.053,1.08),(-.007,1),(.012,.83),(.014,.63),(.010,.49),(.008,.36)]):
   rr=[]
   for k in range(14):
    t=tau*k/14
    p=c+n*dep+(s*(.067*sin(t)+.025*cos(t))+u*.079*cos(t))*w
    rr.append(m.add(mirror(p,d),i,sin(t),cos(t),d))
   rs.append(rr)
  m.skin(rs,7);m.cut(rs[1]);m.cap(rs[0],m.add(mirror(c-n*.071,d),-1),7)
  m.cap(rs[-1],m.add(mirror(c+n*.007,d),6),7);m.obj()
def padframe():
 c=V((.269,-.803,1.84));n=unit((.236,.092,1));x=unit((1,0,-.236));y=n.cross(x)
 return c,n,x,y
def lily():
 c,n,x,y=padframe()
 m=Cage('07 • Lily pad','pad');rs=[]
 # An actual cut in the leaf, with a slightly rolled edge
 angles=[(0,.267),(.111,.58),(.177,.912),(.265,.986)]+[(.27+k*(tau-.54)/30,1.) for k in range(1,30)]+[(tau-.265,.984),(tau-.177,.912),(tau-.111,.58)]
 for i,(r,h) in enumerate([(.265,-.012),(.644,.025),(.924,.071),(.988,.08),(1.,.053),(.975,.026),(.716,-.021),(.365,-.058)]):
  rr=[]
  for t,cut in angles:
   a=t+.35
   amp=(.022*sin(4*a-.44)+.013*sin(7*a-.91))*(r**2)
   dr=r*cut*(1+.031*cos(5*a)+.025*sin(3*a))
   u=dr*cos(a);v=dr*sin(a)
   z=h*cut+amp*cut-.034*(1-cut)
   p=c+x*u*.557+y*v*.472+n*z
   rr.append(m.add(p,i,u,v,0))
  rs.append(rr)
 m.skin(rs,None);m.cut(rs[4])
 m.cap(rs[0],m.add(c-n*.021,-1,0,0))
 m.cap(rs[-1],m.add(c-n*.083,8,0,0))
 m.obj()
 c+=x*.062+y*.026+n*.001
 n=unit((.31,-.32,1));x=unit((1.,0,-.31));y=n.cross(x)
 m=Cage('08 • Water lily','petals')
 for j in range(11):
  a=(j*tau/6+.157) if j<6 else ((j-6)*tau/5+.65)
  f=x*cos(a)+y*sin(a);s=n.cross(f)
  rs=[]
  for i,(t,r,w,h) in enumerate(((.14,.108,.060,.033),(.39,.169,.102,.035),(.69,.245,.099,.031),(.924,.329,.041,.018))):
   if j<6:
    z=.029+.135*t**1.9+.021*sin(a*3+.29)*t;dist=r
   else:
    z=.055+.241*t**1.55+.022*sin(a*3+.7)*t;dist=r*.73;w*=.84
   o=c+f*dist+n*z
   rr=[]
   for k in range(8):
    b=k*tau/8
    p=o+s*w*sin(b)+(n-f*(.4 if j<6 else .88))*(h*cos(b)+.031*sin(b)**2*(w/.102))
    rr.append(m.add(p,t,sin(b),cos(b),j))
   rs.append(rr)
  m.skin(rs,4)
  m.cap(rs[0],m.add(c+n*.027+f*.026,0.,0,0,j),4)
  m.cap(rs[-1],m.add(o+n*(.031 if j<6 else .055)+f*(.042 if j<6 else .026),1.,0,0,j),4)
 m.obj()
 m=Cage('09 • Pollen','gold')
 rs=[]
 for i,(z,w) in enumerate(((.084,.104),(.129,.122),(.181,.107),(.214,.06))):
  rr=[]
  for k in range(16):
   t=tau*k/16;rr.append(m.add(c+n*z+(x*sin(t)+y*cos(t))*w,i,sin(t),cos(t)))
  rs.append(rr)
 m.skin(rs,None);m.cut(rs[1]);m.cap(rs[0],m.add(c+n*.04,-1));m.cap(rs[-1],m.add(c+n*.226,4))
 m.obj()
def design():
 trunk();head();eyes();lily()
