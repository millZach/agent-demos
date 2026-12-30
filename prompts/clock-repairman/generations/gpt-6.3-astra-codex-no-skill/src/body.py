def spine(p):
 z=p.z
 return blend('chest','spine',(z-191)/77) if z<240 else blend('spine','hips',(z-245)/54) if z>268 else blend('chest','spine',(z-191)/77)
def throat(p):
 return blend('head','neck',(p.z-83)/34) if p.z<118 else blend('neck','chest',(p.z-119)/24)
Part('05   Collarbone   •   Neck',throat)
neckprof=[(80,0,-7,19.3,17),(94,0,-9,22,22),(106,0,-10,22.6,24),(117,0,-10,22.8,22.8),(124,0,-9,23.5,26),(130,0,-9.5,25,30),(137,0,-10,27,36.5),(143,0,-11,28,39.5),(151,0,-15,23,40.8),(159,0,-18,16,41.3),(166,0,-21,6,41.4)]
loft(neckprof,lambda j,i:'throat' if min(i,24-i-1)<6 else 'skin',24,uv=lambda j,i,p:((p.x+53)/106,clamp((p.z-75)/96)),cap='skin')
Part('06   Bottle green   •   Waistcoat',spine)
# z x y rx ry
coat=[(124,0,-7,22,28),(128,0,-7,34,34),(134,0,-6.7,46,38),(140,0,-6.5,58,41),(147,0,-7,65,45),(160,0,-8.5,69,48.5),(179,0,-10,69,53.7),(196,0,-12,67,56.5),(211,0,-13,65,56.5),(226,0,-14.8,62,54.8),(242,0,-16.7,58.3,51.2),(255,0,-18.5,55,47.5),(260,0,-18.5,54.6,47.2),(267,0,-18.5,57.2,48.5),(272,0,-19,56.1,48.4),(276,0,-18,54.7,47.2),(286,0,-17.5,58.3,48.8),(293,0,-17.5,58.1,48.5),(299,0,-17,59,48),(305,0,-17,58,47)]
def dress(x,z,b=-1,extra=0,prof=coat,e=.89):
 _,y,w,d=interp(prof,z)
 return V((x,y+b*(d*max(.000001,1-(abs(x)/w)**(2/e))**(e/2)+extra),z))
def upperuv(j,i,p):return (.5+p.x/144,clamp((p.z-120)/186))
coatrows=[]
for z,x,y,w,d in coat:
 row=oval((x,y,z),X*w,Y*d,32,.89)
 for pt in row:
  if pt.y<-13:pt.y+=max(0,1-abs(pt.x)/24)**.75*clamp((159-z)/25)*7
 coatrows.append(row)
grid(coatrows,lambda j,i:'waistcoat' if min(i,31-i)<8 else 'tunicBack',uv=upperuv,caps='forest')
# sewn collar and radial fold
Part('07   Ivory   •   Shirt',spine)
def panel(rows,front,back,delta,sides=None,wt=None,uv=None,smooth=True):
 n=len(rows[0]);m=len(rows)
 a=grid(rows,front,wt,uv,wrap=False,smooth=smooth)
 b=grid([[V(p)+delta for p in row] for row in rows],back,wt,wrap=False,flip=True,smooth=smooth)
 idx=[(0,i) for i in range(n)]+[(j,n-1) for j in range(1,m)]+[(m-1,i) for i in range(n-2,-1,-1)]+[(j,0) for j in range(m-2,0,-1)]
 for (j,i),(l,k) in zip(idx,idx[1:]+idx[:1]):
  obj.face([a[j][i],a[l][k],b[l][k],b[j][i]],sides or back,None,False)
def band_arc(cc,n,rows,tex,power=1,angle0=0,angle1=tau):
 res=[]
 for wid,d,h in rows:
  res.append([V(cc)+V((wid*sin(t),-d*cos(t),h(t))) for t in [angle0+(angle1-angle0)*i/n for i in range(n+1)]])
 grid(list(zip(*res)),lambda j,i:tex[i],caps=tex[0])
band_arc((0,-9,0),22,[(24,28,lambda t:119+8*cos(t)),(26,30,lambda t:120+8*cos(t)),(30,34,lambda t:135+7*cos(t)),(25,32,lambda t:134+7*cos(t))],['cream','linen','crease','cloth'],angle0=.74,angle1=tau-.74)
for s in [-1,1]:
 def l(p):return V((p[0]*s,p[1],p[2]))
 collar=[[(16,-35,126),(21,-32,122),(24,-24,120),(25,-16,118)],[(18,-40.4,130),(23,-36,126),(27,-29,123),(28,-19,124)],[(21,-46.5,134),(26,-45,132),(30,-38,132),(32,-27,132)],[(23,-50.3,139),(27,-50,136),(34,-48,140),(41,-43,147)],[(24,-52,140),(27,-52,137),(37,-50,145),(43,-46,151)]]
 panel([[l(p) for p in r] for r in collar],'linen','cloth',Y*1.35,'shadecloth')
 tube([l(p) for p in collar[-1]],.47,'ink',5)
 tube([l(r[0]) for r in collar],.47,'crease',5)
 inner=[[(17,-35,128),(20,-36,128),(22,-37,129)],[(18,-43,135),(21,-45,135),(23,-45,135)],[(15,-49,143),(19,-51,143),(24.5,-51,140)],[(10,-54.5,151),(16,-56,150),(22,-56,146)],[(6,-58,158),(9,-59,157),(22.8,-57,150)],[(1.5,-61.7,165),(2.5,-62,165),(8,-61,160)],[(.25,-63.5,168),(1,-63.7,168),(2.6,-63.5,166)]]
 panel([[l(p) for p in r] for r in inner],'cream','cloth',Y*1.7,'crease')
 tube([l(r[0]) for r in inner],.38,'shadecloth',5)
 tube([l(r[-1]) for r in inner[2:]],.38,'shadecloth',5)
 # piping to emphasize vest opening
 edge=[dress(s*x,z,-1,.34) for x,z in [(28,138),(26,147),(22,158),(16,170),(9,180),(0,191)]]
 tube(edge,.54,'seam',6)
for z in [204.4,229.7,255,280.3]:
 button(dress(3,z,-1,1.05),-Y,4.55)
button(dress(3,179,-1,.86),-Y,2.13,['shadecloth','cloth','linen','cream','linen'],10)
# rounded rectangular harness, around chest and over shoulders
def ribbon(path,width,normals,th=1.4,k='strap',bottom='edge',wts=None,cyc=3):
 rows=[]
 for j,pt in enumerate(path):
  d=tangent(path,j);n=proj(normals[j],d);u=unit(d.cross(n));w=width if type(width)!=list else width[j]
  rows.append([V(pt)+u*x*w+n*y*th for x,y in [(-.5,-.62),(-.51,.27),(-.46,.61),(.46,.61),(.51,.27),(.5,-.62)]])
 grid(rows,lambda j,i:k if i==2 else bottom if i in [0,4,5] else 'light',wt=wts,uv=lambda j,i,p:(1 if i==3 else 0,(j%cyc)/cyc),caps=bottom)
def frame(c,u,v,rx,ry,r,wire,k='brass',wt=None):
 coords=rectangle(rx,ry,r,2)
 cent=V(c)
 axis=u.cross(v)
 # metal bevel with dark underlay
 m=len(coords);rows=[]
 for (x,y),(ix,iy) in zip(coords,rectangle(rx-wire*1.6,ry-wire*1.6,max(.1,r-wire*1.6),2)):
  rows.append([cent+(x+(ix-x)*b)*u+(y+(iy-y)*b)*v+axis*(d*wire) for b,d in [(0,-.89),(0,.35),(.25,.72),(.78,.72),(1,.36),(1,-.89)]])
 grid(rows+[rows[0]],lambda j,i:['bronze','gold',k,'buckle','bronze','edge'][i],wt)
Part('08   Harness   •   Suspenders',spine)
for s in [-1,1]:
 path=[];normals=[]
 def strapPoint(x,z,b,ex):
  pt=dress(x*s,z,b,ex)
  _,y,w,d=interp(coat,z)
  nz=clamp((156-z)/22)
  pt.z-=nz*1.84
  n=unit((pt.x*(.68-.25*nz),(pt.y-y)*(1-.32*nz),-47*nz))
  path.append(pt);normals.append(n)
 for x,z in [(40,299),(40,286),(40,275),(40.6,267),(41,254),(43,239),(45,215),(46,193),(46,180),(45.5,160),(44,147),(42,140),(39,135)]:strapPoint(x,z,-1,1.34)
 for x,y,z in [(38,-21,130),(36.5,-11,128.1),(35,-1,128.2),(34,10,130)]:path.append(V((s*x,y,z)));normals.append(unit((.49*s,.025*(y+8),-1)))
 for x,z in [(31,136),(27,146),(20,158),(10,176),(0,194),(-11,215),(-23,240),(-30,255),(-35,267),(-39,277),(-44,290),(-45,300)]:
  strapPoint(x,z,1,1.53+(s>0)*max(0,2.15*(1-abs(z-194)/24)))
 ribbon(path,11.2,normals,1.7,cyc=4)
 for z,x,r in [(197,46,6.15),(292,40,5)]:
  p=dress(x*s,z,-1,3.45)
  u=unit((1,s*.61,.036*s));v=unit((0,-.07,-1));n=unit(u.cross(v))
  frame(p,u,-v,r,r*.83,1.5,1.4 if z<200 else 1,'brass')
  if z==292:block(p+v*9.2,u,v,-n,5.7,7,1.4,.74,.53,['edge','saddle','hide'])
button(dress(0,194,1,4.2),Y,3.8)
# Sleeves and cuffs
def shoulder(s):return V((s*73,-8,174))
def elbow(s):return V((s*130,-10,251))
def wrist(s):return V((s*179,-30,333))
def armweight(s,p):
 suf=lr(s)
 a=shoulder(s);b=elbow(s)
 ab=unit(b-a)
 t=(V(p)-a).dot(ab);h=(V(p)-b).dot(unit(wrist(s)-a))
 if h>-18:return blend('upper_arm'+suf,'forearm'+suf,(h+18)/35)
 return blend('clavicle'+suf,'upper_arm'+suf,(t+22)/36)
for s in [-1,1]:
 Part('09   Poplin   •   Rolled sleeve'+lr(s),lambda p,s=s:armweight(s,p))
 a=shoulder(s);b=elbow(s);u=unit(b-a);v=unit(wrist(s)-b)
 profile=[(-35,8,13),(-30,20,24),(-22,29,31),(-10,34,35),(5,34.5,35.8),(21,33.2,34.5),(32,31,32),(39,29,30),(43,31,31),(47,32.6,31),(53,29.5,30),(58,28.8,29),(66,31.8,30.6),(74,31,30),(81,26,26),(86,25.7,25.4),(91,24,24),(102,20,20)]
 rows=[]
 for j,(t,r,ry) in enumerate(profile):
  ctr=a+u*t+Z*(5.6*clamp((18-t)/36));d=unit(mix(u,v,clamp((t-73)/31)))
  out=unit((d.z*s,0,-abs(d.x)))
  face=unit(out.cross(d))*s
  row=[]
  for i in range(18):
   ang=i*tau/18
   h=max(0,sin(pi*clamp((t-5)/93)))
   offset=h*(2.8*sin(ang*2+t*.056)+2*sin(3*ang-t*.047))
   k1=h*(1.8*sin(3*ang+t*.052)+.67*cos(4*ang-t*.071))
   row.append(ctr-out*(r+k1)*cos(ang)+face*(ry+k1)*sin(ang)+d*offset)
  rows.append(row)
 grid(rows,'sleeve',uv=lambda j,i,p:(i/18,(profile[j][0]+35)/137),caps='cloth')
 # roll around elbow
 rows=[];cupprof=[(-15,23),(-15,26),(-12,28.4),(-8,29),(-4,28.6),(-2,27),(1,28.3),(4,29.1),(8,28.6),(10,26.75),(9,21.6),(5,20.1)]
 for j,(t,r) in enumerate(cupprof):
  d=unit(mix(u,v,.47));out=unit((d.z*s,0,-abs(d.x)))
  front=unit(out.cross(d))*s
  row=[]
  for i in range(20):
   ang=i*tau/20
   row.append(b+d*(t+sin(ang*2.0-j*.09)*1.6)+(-out*cos(ang)+front*sin(ang))*(r+.75*sin(ang*3.0+j*.28)))
  rows.append(row)
 grid(rows,lambda j,i:'cuff' if j<9 else 'crease',uv=lambda j,i,p:(i%10/10,j/9),caps='shadecloth')
if os.path.exists('leg.py'):run('leg')
if os.path.exists('kit.py'):run('kit')
