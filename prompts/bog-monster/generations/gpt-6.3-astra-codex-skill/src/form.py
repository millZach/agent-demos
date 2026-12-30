"""Reedmaw / sculpted ring cage in the coordinates of the model sheet.
X measured from sagittal plane, Y in profile, V measured from top."""
import numpy as np,math,random,pickle,sys,os
from math import sin,cos,pi,sqrt,exp,atan2,radians
from collections import defaultdict,Counter
A=lambda *v: np.array(v,float) if len(v)!=1 else np.asarray(v[0],float)
unit=lambda v:v/max(1e-9,np.linalg.norm(v))
mix=lambda a,b,f:a+f*(b-a)
def sat(x):return max(0.,min(x,1.))
def sm(x):
 t=sat(x);return t*t*(3-2*t)
def bell(x):return exp(-x*x)
rng=random.Random(143)
rand=rng.uniform
X,Y,V=np.eye(3)
P=[]; W=[]; F=[]; C=[]; B={}
def bone(name,parent,a,b):
 assert name not in B and (not parent or parent in B), (name,parent)
 B[name]=[parent,A(a),A(b)]
 return name
def weights(d):return {d:1.} if isinstance(d,str) else d
def wsum(*pairs):
 d=defaultdict(float)
 for w,k in pairs:
  for key,q in weights(w).items():d[key]+=q*k
 keys=[k for k in sorted(d,key=d.get,reverse=True)[:4] if d[k]>1e-5]
 total=sum(d[k] for k in keys)
 return {k:d[k]/total for k in keys}
def blend(a,b,f):return wsum((a,1-f),(b,f))
def ramp(s,stops):
 if s<=stops[0][0]:return weights(stops[0][1])
 for (p,a),(q,b) in zip(stops,stops[1:]):
  if s<q:return blend(a,b,(s-p)/(q-p))
 return weights(stops[-1][1])
def pt(p,w):
 i=len(P);P.append(A(p));W.append(weights(w));return i
def cen(rr):return np.mean([P[i] for i in rr],axis=0)
def ring(n,fun,w):return [pt(fun(t*2*pi/n),w) for t in range(n)]
def tagmat(tag):
 return tag.split(':')[0]
def chart(tag,size):
 C.append([tag,*size]);return len(C)-1
def face(c,ids,uv):
 keep=[]
 for i,k in enumerate(ids):
  if k not in [ids[j] for j in keep]:keep.append(i)
 if len(keep)>=3:F.append([c,[ids[j] for j in keep],[uv[j] for j in keep]])
def grid(rows,tag,wrap=True,skip=None,sz=None,vs=None,quality=1.,us=None):
 n=len(rows[0]);m=len(rows);assert all(len(r)==n for r in rows)
 pts=np.array([[P[i] for i in row] for row in rows])
 if wrap:pts=np.concatenate([pts,pts[:,0:1]],axis=1)
 wd=np.linalg.norm(np.diff(pts,axis=1),axis=2).sum(1)
 ht=np.linalg.norm(np.diff(pts,axis=0),axis=2).mean(1)
 h=ht.sum()
 if vs is None:vs=np.cumsum([0,*np.maximum(ht,h*.2/(m-1))]);vs=vs/vs[-1]
 if us is None:us=np.linspace(0,1,pts.shape[1])
 c=chart(tag,sz or (max(4,(wd.mean()*.6+wd.max()*.4)*quality),max(4,h*quality)))
 for j in range(m-1):
  for i in range(len(us)-1):
   if skip and skip(i,j):continue
   ns=(i+1)%n
   face(c,[rows[j][i],rows[j][ns],rows[j+1][ns],rows[j+1][i]],[(us[i],vs[j]),(us[i+1],vs[j]),(us[i+1],vs[j+1]),(us[i],vs[j+1])])
 return c
def ziploop(a,b,tag,shift=0):
 # Bridge unequal circumferences while retaining quads whenever possible.
 b=b[shift:]+b[:shift];n,m=len(a),len(b)
 c=chart(tag,(sum(np.linalg.norm(P[j]-P[k]) for j,k in zip(a,a[1:]+a[:1])),np.mean([np.linalg.norm(P[j]-P[b[round(i*m/n)%m]]) for i,j in enumerate(a)])))
 i=j=0
 while i<n or j<m:
  di=1 if (i<n and (j==m or (i+.5)/n<=(j+1)/m)) else 0
  dj=1 if (j<m and (i==n or (j+.5)/m<=(i+1)/n)) else 0
  face(c,[a[i%n],a[(i+di)%n],b[(j+dj)%m],b[j%m]],[(i/n,0),((i+di)/n,0),((j+dj)/m,1),(j/m,1)])
  assert di or dj
  i+=di;j+=dj
def socket(rows,lo,hi,a,b,start):
 # path around window on right flank, front to top to back to bottom
 n=len(rows[0]);out=[]
 for j in range(start,a,-1):out.append(rows[j][lo%n])
 for i in range(lo,hi):out.append(rows[a][i%n])
 for j in range(a,b):out.append(rows[j][hi%n])
 for i in range(hi,lo,-1):out.append(rows[b][i%n])
 for j in range(b,start,-1):out.append(rows[j][lo%n])
 return out
def loft(seq,w,tag,n=9,axis=X,fn=None,quality=.85,sz=None,cap=True):
 # point, radius in first direction, second direction, optional controlled frame
 rows=[]
 for j,e in enumerate(seq):
  p=A(e[0]);r=e[1];d=e[2] if len(e)>2 else r
  tangent=unit(A(seq[min(j+1,len(seq)-1)][0])-A(seq[max(j-1,0)][0]))
  u=A(axis)
  if len(e)>3:u=A(e[3])
  if abs(tangent@u)>.98:u=np.eye(3)[np.argmin(abs(tangent))]
  v=unit(np.cross(tangent,u));u=np.cross(v,tangent)
  if len(e)>4:u=A(e[3]);v=A(e[4])
  ww=w(p,j) if callable(w) else w
  if r==0:rows.append([pt(p,ww)]*n);continue
  def f(t):
   x,y,z=fn(t,j) if fn else (1.,1.,0.)
   return p+u*(r*cos(t)*x)+v*(d*sin(t)*y)+tangent*z
  rows.append(ring(n,f,ww))
 if cap:
  for k in [0,-1]:
   if len(set(rows[k]))>1:rows.insert((len(rows) if k else 0),[pt(cen(rows[k]),W[rows[k][0]])]*n)
 grid(rows,tag,quality=quality,sz=sz)
 return rows
def oval(p,axes,r,w,tag,n=10,m=6,quality=.85):
 p=A(p);u,v,z=axes;a,b,c=r
 seq=[(p+z*c*(-cos(pi*j/m)),a*sin(pi*j/m) if j not in (0,m) else 0,b*sin(pi*j/m),u,v) for j in range(m+1)]
 return loft(seq,w,tag,n,quality=quality)
def roundoff(indices,loops=1,k=.4,weight=.2):
 adj=defaultdict(set)
 for c,ids,uv in F:
  for a,b in zip(ids,ids[1:]+ids[:1]):adj[a].add(b);adj[b].add(a)
 st=set(indices)
 for _ in range(loops):
  ps={};ws={}
  for i in st:
   if not adj[i]:continue
   a=list(adj[i]);ps[i]=mix(P[i],cen(a),k)
   if weight:ws[i]=wsum((W[i],1-weight),*((W[j],weight/len(a)) for j in a))
  for i,p in ps.items():P[i]=p
  for i,w in ws.items():W[i]=w
def mirrored(fn):
 start=len(P);a=len(F);bones=set(B);fn()
 def opposite(n):return n[:-2]+'.R' if n.endswith('.L') else n
 neg=A(-1,1,1)
 for n in [n for n in B if n not in bones]:
  parent,h,t=B[n];bone(opposite(n),opposite(parent),h*neg,t*neg)
 table={}
 for i in range(start,len(P)):table[i]=pt(P[i]*neg,{opposite(n):w for n,w in W[i].items()})
 for c,f,uv in F[a:]:
  face(c,[table.get(i,mirrorid.get(i)) for i in reversed(f)],uv[::-1])
mirrorid={}
root=bone('Root',None,(0,662,674),(0,662,620))
hip=bone('Pelvis',root,(0,666,368),(0,662,318))
spine=bone('Spine',hip,(0,662,318),(0,660,246))
chest=bone('Ribcage',spine,(0,660,246),(0,651,155))
neck=bone('Neck',chest,(0,651,155),(0,585,97))
head=bone('Skull',neck,(0,585,97),(0,490,93))
jaw=bone('Mandible',head,(0,570,99),(0,491,110))
tails=[(0,692,356),(0,739,393),(0,783,437),(0,833,476),(0,887,508),(0,940,537),(-14,981,574),(-31,1004,598),(-58,1018,626)]
tail=[]
for i in range(len(tails)-1):tail.append(bone('Tail.%02d'%(i+1),tail[-1] if tail else hip,*tails[i:i+2]))
# Rings in profile. Front/underside, lateral crest, dorsal ridge.
bodydef=[
(582,153,577,91,577,54,54), #0 skull
(582,157,585,95,596,52,55),
(583,160,596,102,611,52,58),
(583,163,608,111,627,55,63),
(581,166,619,120,643,60,69), #4
(576,169,629,130,661,68,75),
(572,181,638,142,682,81,82),
(568,192,646,155,700,98,87),
(566,204,652,170,714,117,93),
(566,216,655,185,725,133,97), #9
(568,228,659,199,735,151,99),
(573,237,661,211,742,165,97),
(578,243,662,224,746,180,94),
(584,249,663,235,748,197,90),
(587,259,664,246,749,212,85), #14
(591,268,665,256,747,229,80),
(596,279,666,269,744,246,73),
(601,290,667,281,740,261,67),
(603,301,667,294,737,276,64),
(604,313,668,306,736,290,65),
(604,324,668,318,738,305,72),#20
(606,336,669,330,742,319,77),
(609,350,670,341,748,332,80),
(610,362,670,352,754,344,81),
(612,375,672,362,764,355,79),
(616,387,676,374,772,366,75), #25
(620,400,681,386,779,378,70),
(626,412,691,399,787,389,65),
(635,421,705,411,794,399,59),
(647,426,717,423,802,409,54),
(662,424,733,435,812,420,50), #30
(680,418,745,442,823,430,46),
(697,422,757,452,834,443,44),
(711,432,770,462,846,455,41),
(725,445,784,473,858,467,39),
(742,459,800,485,871,479,36),
(761,475,817,497,884,489,33),
(782,491,837,510,899,501,30),
(807,506,857,521,914,512,27),
(832,522,878,532,930,523,25),
(855,535,898,541,945,532,22),
(878,546,914,548,958,538,19),
(902,555,930,552,969,543,16),
(925,562,946,556,980,548,14),
(944,566,960,561,990,554,12),
(959,568,974,566,1001,562,10),
(976,572,989,572,1010,573,8),
(992,579,1003,581,1017,585,5.7),
(1006,588,1012,590,1020,595,3.7),
(1015,597,1017,598,1019,599,1.6)]
br=[]
N=40
def trunk(j,t):
 f,u,y,z,b,v,r=bodydef[j]
 c=cos(t);s=sin(t);aa=abs(s)
 # broaden the shoulders, draw in the crease of the throat
 ff=(f-y) if c>0 else (b-y);vv=(u-z) if c>0 else (v-z)
 q=abs(c)
 xx=s*r
 yy=y+q*ff;zz=z+q*vv
 if j<6:
  zz+=-3*aa*aa*bell((j-2)/2)
 if c>0 and j<30:
  mid=zz
  pec=sm((mid-156)/49)*sm((247-mid)/23)
  gap=bell(xx/8)
  yy+=pec*(-11*bell((abs(xx)-37)/37)+gap*9+2*aa)
  yy+=4*bell((mid-246)/5)*bell((abs(xx)-36)/31)
  yy-=5*bell((abs(xx)-36)/12)*bell((mid-148)/35)
  yy+=4*gap*bell((mid-164)/32)
  yy+=6*gap*bell((mid-277)/52)
  yy-=6.1*pec*bell((abs(xx)-51)/26)
  yy+=7*bell((mid-247)/5)*bell((abs(xx)-40)/41)
  yy-=4.8*bell((mid-228+abs(xx)*.21)/16)*bell((abs(xx)-34)/39)
  yy+=1.9*cos(abs(xx)*.58+mid*.22)*bell((mid-151)/35)
  yy+=6*bell((mid-287+abs(xx)*.37)/14)*bell((abs(xx)-55)/11)
  yy-=4*bell((mid-330+abs(xx)*.6)/7)*bell((abs(xx)-48)/15)
  for i,vl in enumerate((254,274,295,315,334,354,374)):
   yy-=(9-i*.49)*bell((mid-vl+abs(xx)*.49)/9)*bell((abs(xx)-17)/22)
  yy-=4*bell((abs(xx)-52)/12)*bell((mid-302)/28)
  yy-=4*bell((mid-346+(abs(xx)-45)*.81)/8)
 if c<0 and j<30:
  yy+=bell((abs(xx)-34)/18)*bell((zz-168)/76)*7
  yy+=4*bell((abs(xx)-27)/15)*bell((zz-285)/56)
  yy+=3*sin(zz*.23+abs(xx)*.07)*bell((abs(xx)-35)/21)
  yy+=3*bell((abs(xx)-51)/10)*bell((zz-159)/64)
 if j>=28:
  # Bend of tail: thin out the prismatic underside towards its tip
  frac=sm((j-28)/9)
  ca=math.pi*.21+sm((j-43)/7)*.65
  front=A(-sin(ca),cos(ca))
  geom=mix(A(f,u),A(b,v),.5)
  pp=geom+front*(r*1.10*c)+A(y-geom[0],z-geom[1])*(aa**2)*.25
  yy,zz=mix(A(yy,zz),pp,frac)
  if j<=37:
   # ease dorsal join to straightened tail
   g=[(794,399),(801,408),(809,416),(816,425),(822,431),(829,437),(836,443),(843,450),(851,459),(861,469)][j-28]
   l=[(635,421),(647,425),(662,423),(681,418),(699,421),(716,434),(738,450),(764,472),(792,497),(820,522)][j-28]
   yy,zz=mix(A(l),A(g),.5-.5*c)
   yy-=aa*aa*bell((j-29)/2)*9
   zz+=aa*aa*bell((j-30)/2)*7
  if j>37:
   yy-=4*bell((j-43)/3)
   zz-=4*bell((j-43)/3)
  xx-=58*(max(0,(j-36)/14))**2.80
  xx+=s*2.8*bell((j-46)/2.35)
  if j>=40:zz-=s*4.5*bell((j-45.2)/3.1)+c*1.8*bell((j-46)/2.2)
  yy-=sin(ca)*3.7*c*bell((j-46)/2.35)
  zz+=cos(ca)*3.7*c*bell((j-46)/2.35)
  zz+=26*sm((j-36)/14)+5.3*bell((j-40)/3)-4*bell((j-45.6)/2.5)
  yy+=.86*c*bell((j-42)/4)
  xx+=s*sm((j-35)/7)*(1-sm((j-44)/6))*4.1+1.8*s*bell((j-35)/3)
  yy-=2*bell((j-45)/2.8)
 return A(xx,yy,zz)
def bodyw(j,t):
 c=cos(t)
 return ramp(j,[(0,blend(head,neck,.21)),(2,blend(head,neck,.67)),(4,neck),(7,blend(neck,chest,.73)),(9,chest),(13,chest),(16,blend(chest,spine,.6)),(18,spine),(21,blend(spine,hip,.65)),(23,hip),(25,hip),(29,tail[0]),(33,tail[1]),(36,tail[2]),(38.5,tail[3]),(41,tail[4]),(44,tail[5]),(46.5,tail[6]),(49,tail[7])])
windows=[(6,14,5,15),(4,16,21,29)]
def cut(i,j):
 return any(a<=j<b and (lo<=i<hi or lo<=39-i<hi) for lo,hi,a,b in windows)
for j in range(len(bodydef)):
 n=N if j<=30 else (24 if j<=39 else 16)
 rr=[pt(trunk(j,t*2*pi/n),bodyw(j,t*2*pi/n)) for t in range(n)]
 br.append(rr)
 for i in range(n):mirrorid[rr[i]]=rr[(-i)%n]
for a,b in [(0,5),(5,15),(15,21),(21,29),(29,30),(31,39),(40,49)]:
 grid(br[a:b+1],'torso',skip=lambda i,j:cut(i,j+a),quality=1.16)
for j in (30,39):ziploop(br[j],br[j+1],'torso')
tip=pt((-58,1018,626),tail[-1]);grid([br[-1],[tip]*16],'torso')
# The mouth uses actual lip edges and two continuous interior roofs.
# y of cheek, width, dorsal, upper edge V, jaw underside, lateral swell
mask=[
 (476,12,96.8,98.4,101,1),
 (479,17,90,99,108,2),
 (484,22,87,100,114,2),
 (490,26,85,101,117,3),
 (496,30,83,100,118,4),
 (503,34,80,98.5,119,4),
 (510,37,77,97,121,5),
 (517,40,74,95,123,5),
 (524,42,71,93.5,126,6),
 (531,44,68,93,128,6),
 (539,46,65,92,127,6),
 (546,48,62,92,125,6),
 (554,51,59,94,121,6),
 (562,55,57,97,120,4),
 (569,56,55,96,121,2),
 (574,53,53,94,123,1)]
up=[];low=[];gums=[];floor=[]
for j,(y,wide,top,lip,bot,cheek) in enumerate(mask):
 u=[];l=[];g=[];d=[]
 for k in range(-10,11):
  t=k*pi/20;s=sin(t);c=cos(t);r=abs(s);p=r**3
  py=y-5.3*c*c*sm((6-j)/6)
  bx=wide*s
  corner=lip+1.25*sm((13-j)/4)
  # blunt ridged snout and scowling eye hollows
  v=lip-(lip-top)*c**.86+2.1*sm((y-508)/40)*c
  v+=sm((7-j)/3)*(2.3*r-2*bell(s/.21))
  x=bx*(1+.04*r*bell((j-6)/6)*sin(c*pi))
  x+=np.sign(s)*cheek*bell((c-.22)/.21)*sm(j/3)
  orbit=bell((y-535)/19)*bell((v-81)/6)
  v+=3.9*bell((y-524)/22)*r
  orbit=bell((y-527)/17)*bell((v-81)/6.7)
  x*=1-.23*orbit*r-.05*bell((y-518)/23)
  x-=np.sign(s)*2.5*bell((y-524)/12)*bell((v-87)/6)
  v-=3.1*bell((r-.71)/.19)*bell((y-537)/27)+1.9*bell((r-.35)/.12)*bell((y-508)/23)
  v-=2.15*bell((r-.31)/.13)*bell((y-552)/34)+.74*cos(18*s+.07*y)*bell((y-536)/49)*c
  if j==0:v=98.6+1.65*r
  v+=1.8*sm((c-.04)/.39)*sm((y-517)/18)*sm((566-y)/21)
  x+=np.sign(s)*1.55*bell((y-499)/14)*sm((r-.56)/.44)
  v-=2.5*bell((y-519)/18)*bell((r-.61)/.21)
  v-=1.6*bell((y-528)/24)*bell((r-.24)/.19)
  wt=ramp(j,[(0,head),(12,head),(15,blend(head,neck,.13))])
  wt2=ramp(j,[(0,jaw),(11,jaw),(13,blend(jaw,head,.24)),(15,blend(jaw,neck,.35))])
  if abs(k)==10 and j>0:v=corner-.13+.35*sin(j*2.1)*sm((11-j)/4)
  u.append(pt((x,py,v),wt))
  # a soft slope from the jaw to the ventral neck
  bottom=bot+1.2*bell((y-511)/31)-3.3*bell((y-533)/35)+30*sm((y-539)/41)
  v2=corner+.49+(bottom-corner-.49)*c**.87
  v2-=2.4*bell((c-.5)/.19)*sm((y-514)/21)
  v2+=.85*cos(8*t+py*.23)*bell((y-551)/23)*c
  insidewt=wt2
  wt2=blend(wt2,neck,.68*c*c*sm((y-524)/43))
  if j==0:v2=99.25+1.78*r
  if j==1:v2+=r*.92
  v2-=.9*bell((y-527)/16)*c
  x2=bx*(1.014+.021*sm(j/10)+.112*bell((c-.41)/.25)*sm(j/5))
  if j>12 and abs(k)==10:l.append(u[-1])
  else:l.append(pt((x2,py+(.5+.6*c)*sm((7-j)/7),v2),wt2))
  if j<=13:
   if j==0 or abs(k)==10:g.append(u[-1]);d.append(l[-1])
   else:
    g.append(pt((bx*.87,py+.42,corner-2.7*c-1.8*bell((y-550)/19)*c-.4),wt))
    d.append(pt((bx*.83,py+1.35*sm((8-j)/8),corner+.57+(2.1+1.3*sm(j/4))*c),insidewt))
 up.append(u);low.append(l)
 if g:gums.append(g);floor.append(d)
grid(up,'face',False,quality=1.8);grid(low,'chin',False,quality=1.35)
grid(gums,'palette',False);grid(floor,'tonguebed',False)
rimU=up[0][::-1]+[r[0] for r in up[1:14]]+gums[-1][1:]+[r[-1] for r in up[12:0:-1]]
rimL=low[0][::-1]+[r[0] for r in low[1:14]]+floor[-1][1:]+[r[-1] for r in low[12:0:-1]]
# Only rear wall connects the two gum sheets: lip edges already share vertices.
mid=[]
for f in [.16,.36,.54,.73,.91]:
 mid.append([pt(mix(P[a],P[b],f)+Y*(9*sin(f*pi)*sin(i*pi/20)),blend(W[a],W[b],f)) if a!=b else a for i,(a,b) in enumerate(zip(gums[-1],floor[-1]))])
grid([gums[-1]]+mid+[floor[-1]],'throat',False)
faceend=low[-1][10:20]+up[-1][20:0:-1]+low[-1][:10]
grid([faceend,br[0]],'torso')
def fork(base,front,axis,nseg=4):
 # A ring with 6*nseg edges breaks into three contours.
 # first segment at left margin of the palm, first half is the facing surface.
 webs=[]
 for i in range(2):
  k=nseg*(i+1);a,b=base[k],base[-k]
  webs.append([pt(mix(P[a],P[b],s/3)+front*3,blend(W[a],W[b],s/3)) for s in (1,2)])
 out=[]
 for i in range(3):
  q=base[nseg*i:nseg*(i+1)+1]
  if i<2:q=q+webs[i]
  q+= [base[-k] for k in range(nseg*(i+1)-(i==2),nseg*i-1+(i==0),-1)]
  if i:q+=webs[i-1][::-1]
  out.append(q)
 return out
def centered_fork(bases,side):
 # first point on ventral or top surface of digit
 out=[]
 for i,q in enumerate(bases):
  n=len(q)
  a=np.argmax([(P[j]-cen(q))@side for j in q])
  out.append(q[a:]+q[:a])
 return out
def alignbase(q,r):
 # Phase the junction to minimise shear around the webbing.
 assert len(q)==len(r)
 idx=min(range(len(q)),key=lambda k:float(sum((P[j]-P[r[(i-k)%len(q)]])@(P[j]-P[r[(i-k)%len(q)]]) for i,j in enumerate(q))))
 return q[idx:]+q[:idx]
def make_arm():
 mantel=bone('Shoulder.L',chest,(105,652,167),(142,652,152))
 arm=bone('UpperArm.L',mantel,(105,652,167),(146,654,291))
 fore=bone('Forearm.L',arm,(146,654,291),(202,610,413))
 hand=bone('Palm.L',fore,(202,610,413),(216,580,480))
 # arm rings begin at the armpit and wrap out around the deltoid
 rootloop=socket(br,*windows[0],10)
 ar=[]
 for j,(x,y,z,w,d,sl,tilt) in enumerate([
  (101,652,168,33,54,-53,0),
  (112,652,181,36,55,-42,0),
  (120,651,197,38,54,-25,0),
  (125,649,215,38,51,-16,1),
  (128,645,231,38,47,-10,6),
  (130,644,246,36,44,-7,7),
  (134,645,260,32,39,-6,5),
  (139,648,274,27,34,-6,3),
  (144,652,285,25,31,-6,5),
  (147,655,294,25,30,-9,6),
  (150,655,304,29,32,-12,9),
  (154,652,315,35,39,-13,11),
  (159,648,329,37,41,-15,13),
  (165,643,343,37,40,-15,14),
  (172,637,356,35,37,-15,13),
  (180,630,371,30,33,-13,12),
  (189,623,386,25,29,-11,10),
  (195,617,397,23,26,-9,9),
  (199,613,407,22,25,-8,7),
  (203,609,417,23,26,-6,7)]):
  def f(t):
   s,c=sin(t),cos(t)
   bump=1+.077*sin(3*t+.6*j)*bell((j-6)/2)+.045*sin(4*t+j*.37)*bell((j-14)/3)
   rel=bell((j-5.8)/2.6)
   raised=bell((j-13.7)/2.22)
   bump+=.078*cos(4*t+.36*j)*raised+.065*cos(3.5*t)*rel+.049*sin(6*t+3)*rel
   return A(x+w*s*bump-6*sm((j-12)/6),y-d*c*bump-4*rel*max(c,0),z+sl*s-tilt*c)
  def wt(t):
   return ramp(j,[(0,blend(mantel,chest,.26)),(1,blend(mantel,arm,.33)),(2.7,arm),(6,arm),(9,blend(arm,fore,.53)),(11.8,fore),(16.5,fore),(18.5,blend(fore,hand,.5)),(20,hand)])
  ar.append([pt(f(t),wt(t)) for t in np.arange(18)*pi/9])
 global armrows
 armrows=ar
 # more fleshy volume outside the shoulder
 for i in range(len(rootloop)):
  rr=rootloop[i]
  W[rr]=blend(W[rr],mantel,.26+.26*sm((202-P[rr][2])/35))
 ziploop(rootloop,ar[0],'arm')
 grid(ar[:10],'arm');grid(ar[9:],'arm')
 roundoff(rootloop+ar[0],2,.57,.2)
 # palm faces in and slightly forward. Rotate seam behind the thumb.
 U=A(.625,-.7806,0);D=A(-.7806,-.625,0)
 palm=[]
 for j,(x,y,z,w,d,arch) in enumerate([
 (206,604,425,31,25,-6),(208,600,433,36,26,-5),(210,596,443,40,27,-3),
 (212,591,451,43,25,-1),(213,586,459,44,21,1),(214,582,467,43,16,2)]):
  def f(t):
   s,c=sin(t),cos(t)
   u=mix(s,math.asin(max(-1,min(1,s)))*2/pi,sm((j-2)/3)*.86)
   c2=math.copysign(abs(c)**(.72 if j>3 else 1.),c)
   return A(x-6,y,z)+U*w*u+D*(d*c2+4.1*s*s+5*bell((s+.6)/.45)*max(c,0))+V*(arch*s-4*s*s+2*c)
  palm.append(ring(24,f,hand))
 # palm t0 is directed in, corresponding to previous t=-51
 ziploop(ar[-1][-3:]+ar[-1][:-3],palm[0],'hand')
 grid(palm,'hand',skip=lambda i,j:18<=i<=23 and j<4,quality=1.18)
 roundoff(ar[-1]+palm[0],1,.39,.12)
 thumb=socket(palm,18,24,0,4,2)
 # thumb root ring order follows column from inner to outer then back via bottom
 tend=A(-.78,-.61,.15)
 def thumbfunc():
  t0=(182,584,442);tc=(170,570,450);tip=(152,550,466)
  a=bone('Thumb.01.L',hand,t0,tc);b=bone('Thumb.02.L',a,tc,tip)
  c=bone('Thumb.03.L',b,tip,(136,540,486))
  seq=[(178,577,443,16),(171,572,447,14),(165,566,451,13.4),(160,560,454,12),
       (155,555,458,11),(151,551,461,11.2),(148,548,465,10.8),(145,546,469,9.2),(143,545,472,6.3)]
  rr=[]
  for i,(x,y,z,r) in enumerate(seq):
   u=unit(A(.7,-.72,0))
   tangent=unit(A(-.78,-.61,.34+.55*sm(i/7)))
   v=unit(np.cross(tangent,u));u=np.cross(v,tangent)
   rr.append(ring(10,lambda t:A(x,y,z)+r*(v*cos(t)+u*sin(t)),ramp(i,[(0,blend(hand,a,.60)),(1,a),(3,b),(4,b),(7,c)])))
  def best(seq):
   ops=[]
   for q in [seq,seq[::-1]]:
    for k in range(len(q)):
     r=q[k:]+q[:k]
     val=sum(np.linalg.norm(P[j]-P[rr[0][round(i*.5)%10]]) for i,j in enumerate(r))
     ops.append((val,r))
   return min(ops)[1]
  ziploop(best(thumb),rr[0],'hand')
  grid(rr+[[pt((142,545,473),c)]*10],'thumb',quality=1.28)
  roundoff(thumb+rr[0],3,.50,.21)
  loft([((147,549,464),4),((145,547,466),6.8),((141,545,469),6.6),((138,543,475),5.7),((137,542,481),4),((137,542,486),2),((138,542,488),0)],c,'talon',9,axis=Y,quality=1.16)
 thumbfunc()
 base=palm[-1][-6:]+palm[-1][:-6]
 bases=centered_fork(fork(base,V,U),D)
 for i,(name,path) in enumerate([
  ('Index',[(188,604,473,13.6),(185,604,480,12.4),(182,605,485,11.7),(178,606,490,13.1),(174,606,495,11.7),(170,605,500,10.6),(166,604,505,11.8),(163,602,510,10.2),(161,599,515,8.2),(160,598,517,6)]),
  ('Long',[(209,581,476,14.4),(210,579,485,13.1),(210,576,494,12),(210,573,501,13.7),(207,569,508,12.3),(205,565,515,11.2),(202,562,522,12.4),(199,559,528,11.5),(196,557,532,9.1),(195,556,535,6)]),
  ('Outer',[(226,560,473,12.9),(228,557,480,12),(230,556,487,10.8),(231,553,493,12.2),(231,550,500,10.7),(231,547,506,9.9),(230,545,512,11.2),(229,543,518,10),(227,542,522,8.1),(226,542,524,6)])]):
  r=bases[i]
  a=bone(name+'.01.L',hand,cen(r)-V*2,path[3][:3]);b=bone(name+'.02.L',a,path[3][:3],path[6][:3]);c=bone(name+'.03.L',b,path[6][:3],path[9][:3])
  rows=[]
  n=len(r)
  for j,(x,y,z,radius) in enumerate(path):
   tan=unit(A(path[min(j+1,9)][:3])-A(path[max(0,j-1)][:3]))
   ax=unit(np.cross(tan,D));v=np.cross(ax,tan)
   rows.append(ring(n,lambda t:A(x,y,z)+radius*(cos(t)*v+sin(t)*ax*.92),ramp(j,[(0,blend(hand,a,.57)),(1.15,a),(3,blend(a,b,.5)),(4,b),(5,b),(6,blend(b,c,.5)),(7,c)])))
  grid([alignbase(r,rows[0])]+rows+[[pt(A(path[-1][:3])+V*1.8,c)]*n],'finger',quality=1.24,vs=[0,.1,.20,.29,.38,.47,.57,.66,.76,.86,.93,1])
  roundoff(rows[0]+rows[1],2,.46,.17)
  for k in [2,3,6,7,8,9]:
   c0=cen(rows[k])
   for i0 in rows[k]:P[i0]=mix(c0,P[i0],{2:1.015,3:1.045,6:1.055,7:1.03,8:1.06,9:.91}[k])
  roundoff(rows[7]+rows[8]+rows[9],2,.28,.0)
  end=A(path[-1][:3]);inward=A(-1.,-.35,.0)
  l=[(end+V*(-8)-D*1.8,4),(end-V*4-D,6.4),(end-V,6.6),(end+V*5+inward*2,5.8),(end+V*9.9+inward*6.3,4.8),(end+V*13+inward*11.6,3.6),(end+V*14+inward*15.6,0)]
  if i==2:l=[(end+(p-end)*A(.63,1,1.22),r*.93) for p,r in l]
  loft(l,c,'talon',10,axis=Y,quality=1.22)
 roundoff(sum(bases,[])+palm[-2],2,.48,.17)
mirrored(make_arm)
def make_leg():
 thigh=bone('Thigh.L',hip,(57,661,368),(93,606,476))
 shin=bone('Shin.L',thigh,(93,606,476),(81,723,541))
 hock=bone('Hock.L',shin,(81,723,541),(102,690,644))
 foot=bone('Foot.L',hock,(102,690,644),(112,615,655))
 rootloop=socket(br,*windows[1],25)
 rr=[]
 for j,(x,y,z,w,d,sl,tilt) in enumerate([
 (64,656,375,32,50,-37,3),(68,647,386,36,49,-28,4),
 (71,637,399,39,50,-17,7),(74,630,409,43,48,-10,8),
 (79,621,422,39,44,-5,10),(85,613,437,35,39,-4,11),
 (89,607,450,29,34,-2,10),(91,604,462,26,31,-1,7),
 (92,603,474,25,30,0,0),(92,611,484,26,29,0,-10),
 (91,622,492,30,25,1,-18),(89,635,499,34,21,2,-26),
 (87,651,505,36,19,1,-29),(85,667,511,35,17,0,-30),
 (83,682,518,30,14,-1,-26),(82,697,525,25,15,-2,-22),
 (82,710,532,25,19,-2,-19),(82,716,542,24.5,26,-3,-10),
 (84,714,555,22,26,-4,-2),(87,708,568,21,25,-4,5),
 (90,702,581,22,24,-4,7),(93,696,594,23,25,-4,9),
 (96,690,607,23,25,-4,10),(99,683,620,24,28,-2,12),
 (102,677,632,26,33,-2,14)]):
  def f(t):
   s,c=sin(t),cos(t)
   pump=1+.06*cos(3*t+.38*j)*bell((j-4)/3)+.055*sin(3*t-.28*j)*bell((j-12)/3)
   pump+=.079*cos(4*t-.45*j)*bell((j-3)/2.3)+.052*cos(5*t+.21*j)*bell((j-12)/3)
   return A(x+w*s*pump,y-d*c*pump,z+sl*s-tilt*c*pump)
  wt=ramp(j,[(0,blend(hip,thigh,.53)),(2.6,thigh),(6.6,thigh),(8.45,blend(thigh,shin,.49)),(10.6,shin),(14.7,shin),(17,blend(shin,hock,.48)),(19.25,hock),(22.25,hock),(24,blend(hock,foot,.52))])
  rr.append(ring(20,f,wt))
 global legrows
 legrows=rr
 for i in rootloop:W[i]=blend(W[i],thigh,.18)
 ziploop(rootloop,rr[0],'leg')
 grid(rr[:9],'leg');grid(rr[8:18],'leg');grid(rr[17:],'leg')
 roundoff(rootloop+rr[0]+rr[1],4,.47,.19)
 for i in rootloop:
  x,y,z=P[i];q=sm((z-390)/27)
  P[i]+=q*A(-8,0,-4)
 for j,row in enumerate(rr[:6]):
  for k,i in enumerate(row):
   t=k*2*pi/len(row);s=max(0,-sin(t))
   P[i]+=A([1.6,2.5,2.5,1.4,.6,0][j],0,[5,11,13,11,6,0][j])*(s**1.4)
 roundoff(rootloop+sum(rr[:3],[]),2,.46,.12)
 footrows=[]
 for j,(x,y,z,w,d,h) in enumerate([(103,678,639,28,35,16),(104,677,646,31,36,16),(105,677,651,33,38,17.3),(106,675,655,34,39,17.3),(107,666,656,36,32,18),(109,655,655,39,23,19),(111,644,654,44,14,20),(113,634,654,48,7,21),(114,625,655,50,1,20)]):
  def f(t):
   c,s=cos(t),sin(t)
   breadth=mix(s,math.asin(max(-1,min(1,s)))*2/pi,sm((j-4)/4)*.88)
   c0=math.copysign(abs(c)**.74,c)
   v=z-h*c0-3*bell(s/.22)*max(c,0)*sm((8-j)/4)
   if j>3:v=min(674,v+max(-c,0)*3*sm((j-3)/2))
   v+=max(0.,c)*sm((j-3)/3)*1.1*cos(s*3*pi)
   v-=max(0.,c)*sm((j-3)/4)*(3.5+2.6*cos(s*3*pi))
   return A(x+w*breadth,y-d*c+(1.5*s+4*s*s)*sm(j/7),min(v,674))
  footrows.append(ring(24,f,blend(foot,hock,[.28,.14,.04,0,0,0,0,0,0][j])))
 ziploop(rr[-1],footrows[0],'leg')
 grid(footrows,'foot',quality=1.13)
 roundoff(footrows[1]+footrows[2]+footrows[3],2,.43,.08)
 base=footrows[-1][-6:]+footrows[-1][:-6]
 bases=centered_fork(fork(base,-Y,X),-V)
 for i,q in enumerate(bases):
  x0=[80,114,148][i];dx=[0,6,13][i];length=[35,41,31][i]
  a=bone('Toe.%02d.L'%(i+1),foot,(x0,625,655),(x0+dx,619-length,657))
  w=[15.6,16.9,15.2][i];rows=[]
  for j,(t,r,h) in enumerate([(0,.97,20),(.24,.94,18),(.45,.93,16.6),(.66,.98,18.3),(.86,.91,16),(1,.80,14),(1.105,.56,9)]):
   pos=A(x0+dx*t,619-length*t+1*abs(i-1),657)
   rows.append(ring(len(q),lambda ang:A(pos[0]+w*r*sin(ang),pos[1]+dx*.35*sin(ang),min(674.,pos[2]-h*cos(ang))),blend(foot,a,[.44,.83,1,1,1,1,1][j])))
  grid([alignbase(q,rows[0])]+rows+[[pt(pos-Y*1.2,a)]*len(q)],'toe',quality=1.28)
  roundoff(rows[0],1,.41,.19)
  end=pos+Y*7
  seq=[]
  for dz,dy,r in [(-3,9,6),(-3,3,8.9),(-2,-3,9.5),(0,-9,8.7),(4,-14,7.1),(10,-19,4.6),(14,-21,2.8),(16,-22,0)]:
   seq.append((end+A(dx*-.063*dy,dy,dz),r,r*.96))
  loft(seq,a,'talon',10,axis=X,quality=1.14)
 roundoff(sum(bases,[]),2,.34,.12)
mirrored(make_leg)
roundoff(sum([br[j] for j in range(27,33)],[]),4,.53,.12)
# Paired orbits, sockets, anchoring folds and swept brow.
def make_face():
 for i,(p,axis) in enumerate([((30.3,525.4,82.38),(.64,-.764,-.085)),((40.9,541.45,80.42),(.72,-.69,-.083))]):
  p=A(p);axis=unit(A(axis));u=unit(np.cross(V,axis));v=np.cross(axis,u)
  suf=('.Inner' if not i else '.Outer')+'.L'
  eyebone=bone('Eye'+suf,head,p,p+axis*5)
  lid=bone('Lid'+suf,head,p,p-v*5)
  # shadow well 
  oval(p-axis*1.85,(u,v,axis),(9.6,7.6,5.25),head,'eyeRim',12,6)
  # directional iris, texture coordinates run towards the pupil
  rows=[]
  for z,r in [(-3.9,0),(-2.,4.7),(.7,5.55),(2.8,4.95),(4.25,3.98),(5.1,2.9),(5.57,1.36),(5.64,0)]:
   center=p+axis*z
   rows.append(ring(14,lambda t:center+r*.91*(u*cos(t)+v*.94*sin(t)),eyebone) if r else [pt(center,eyebone)]*14)
  grid(rows,'eye',sz=(42,32),vs=[0,.14,.28,.41,.55,.72,.87,1])
  # rolled eyelid on upper hemisphere (rotatable around the transverse axis)
  rows=[]
  for a in [-.18,.12,.49,.95,1.4,1.78]:
   rr=[]
   for k in range(11):
    t=(k+.37)*pi/10.74
    loc=p+6.8*(cos(t)*u+sin(t)*(-v*sin(a)+axis*cos(a)) )
    rr.append(pt(loc,lid))
   rows.append(rr)
  # lid parked under brow, closed crescent with inner return
  for row in rows:
   for q in row:
    pp=P[q]-p
    P[q]=p+u*(pp@u)+v*((pp@v)*.60-(pp@axis)*.8)+axis*((pp@axis)*.60+(pp@v)*.8)
  shell=[]
  for row in rows:
   shell.append([pt(mix(p,P[q],.91),lid) for q in row])

  grid(rows,'brow',False,quality=.8);grid(shell,'brow',False,quality=.45)
  for idx in [0,-1]:
   grid([rows[idx],shell[idx]],'brow',False)
   grid([[r[idx] for r in rows],[r[idx] for r in shell]],'brow',False)
  # lower eye rim
  seq=[]
  for j in range(9):
   t=(j-1)*pi/6
   seq.append((p+(u*6.9*cos(t)+v*5.4*sin(t))+axis*3.45,1.89 if j not in (0,8) else 0))
  loft(seq,head,'brow',5,axis=axis)
 def furrow(t,j):return (1+.13*cos(3*t+j*.24),1+.112*sin(4*t+j*.35),0)
 loft([((9,501,83),0),((14,506,81.3),5,4.8),((20,513,76.8),7.6,6.6),((27,519,73.8),9.4,7.1),((32,526,70.4),9.6,6.95),((35,534,69.6),11,7.8),((40,542,69.2),11.8,7.3),((43,551,69.9),10.8,8),((45,558,70),9.3,7.9),((44,565,68.4),7.1,6.8),((40,575,65),0)],head,'brow',11,fn=furrow,quality=1.44)
 loft([((25,503,95),0),((33,510,94),5,5),((37,518,94.5),6.9,5.7),((40,527,92),7.9,5.7),((45,536,90),8,6.2),((49,546,89),9,7.4),((54,558,89),8.3,6.4),((59,568,92),6.5,5),((60,573,92),4.2,3.2),((57,581,91),0)],head,'face',9,fn=furrow,quality=1.21)
 # rounded jaw adductor and pleated corner membrane
 loft([((28,499,108),0),((34,513,107.5),5.2,5.7),((37.5,526,107),6.9,7.7),((42,538,106),8.7,8.7),((45,548,105),9,8),((46.4,556,105),7.8,6.5),((45,561,104),5.6,4.5),((41,570,101),0)],lambda p,j:ramp(j,[(0,jaw),(4,jaw),(7,blend(jaw,head,.23))]),'chin',10,fn=furrow,quality=1.24)
 rows=[]
 for j in range(6):
  w=blend(head,jaw,j/5);rr=[]
  for k in range(10):
   t=k*2*pi/10
   rr.append(pt((38.5+4.2*sin(t)+4.6*cos(t)-2.2*sin(pi*j/5),550+15*cos(t)+7*sin(pi*j/5),91.8+1.6*j),w))
  rows.append(rr)
 grid([[pt(cen(rows[0]),head)]*10]+rows+[[pt(cen(rows[-1]),jaw)]*10],'gum',quality=.8)
 # nostril and its rim angled out from the end of the snout
 normal=unit(A(.61,-.68,-.42));u=unit(np.cross(normal,X));v=np.cross(u,normal)
 n=A(10.4,477,91.2)
 oval(n,(u,v,normal),(4.35,3.45,2.45),head,'brow',9,5)
 oval(n+normal*1.83,(u,v,normal),(2.58,1.42,1.09),head,'eyeRim',8,4)
 # cheek horn with radial fluting
 def flute(t,j):
  fac=1+.183*cos(6*t+j*.62)+.107*cos(3*t-j*.71)+.071*sin(5*t-.74*j)
  return (fac,fac,1.3*sin(5*t+j*.9))
 loft([((36,556,74),8),((41,566,72),14.9),((44,573,71),15.1),((46,580,68),14.4),((48,591,64),12.5),((50,603,61),11.5),((53,615,57),10.7),((56,626,56),9.6),((59,636,53),8.3),((62,644,49),6.7),((63,651,44),5.5),((63,656,38),3.9),((62,660,35.2),0)],head,'horn',14,fn=flute,quality=1.25)
 # staggered fangs from both jaw lines
 for i,(x,y,z,h,r,lower) in enumerate([
 (7.5,473.8,97.6,7,1.75,False),(15,477,99,9,2.38,False),(20.4,481,101,9.9,2.5,True),
 (25.6,486,99,12.6,3.25,True),(28.7,491,101,8.8,2.7,False),(32,497,100,10,2.8,True),
 (35,502,99,7.4,2.35,False),(38,508,98,8.8,2.37,True),(41,517,98,6.6,2,False),(43,528,96,6.2,2,False)]):
  ax=unit(A(.19+.6*sm(i/6),-.86+.76*sm(i/6),0))
  anchor=A(x,y,z)+ax*.08
  if lower:anchor+=V*4.5+ax*.81
  if i==2:anchor+=A(-1.05,1.24,.17)
  if not lower:anchor-=V*1.6
  h*=[.77,.7,.63,.93,.65,.69,.55,.93,.62,.63][i]
  r*=[.87,.95,.89,1.02,.84,.89,.95,1,.91,.8][i]
  sign=-1 if lower else 1
  tip=anchor+V*sign*h+Y*(1.5+1.7*sin(i*4.3))
  seq=[(anchor-V*sign*2.9-ax*(3.65 if i==2 else 2.21),r*.72),(anchor,r),(anchor+V*(sign*h*.42)+ax*.72,r*.89),(anchor+V*(sign*h*.82)+ax*.63+Y*(.85+1.1*sin(i*4.3)),r*.47),(tip,0)]
  for j,(p0,dia) in enumerate(seq):
   seq[j]=(p0+(X*.8+Y*.66)*sin(i*1.5+.1)*(j/4)**2,dia)
  loft(seq,jaw if lower else head,'tooth',7,quality=1.48)
 # inner line of teeth for roar
 for j in range(6):
  y=515+j*7;z=98-max(0,j-2)*1.3;x=29+j*2.3
  for sign in [-1,1]:
   loc=A(x-(sign==-1)*4,y+(sign==-1)*3,z-sign*5)
   loft([(loc,2.78),(loc+V*sign*4,2.4),(loc+V*sign*7+Y*1.7,1.64),(loc+V*sign*(9+1.7*cos(j*4))+Y*3,0)],head if sign>0 else jaw,'tooth',6,quality=.9)
mirrored(make_face)
tongue=bone('Tongue',jaw,(0,549,106),(0,504,107))
loft([((0,565,105),0),((0,552,104),24,5.3),((0,542,104),25,5.6),((0,530,104),25,4.8),((0,513,104),22,4.1),((0,497,104),13,3.1),((0,491,104),0)],tongue,'tongue',12,quality=1.1)
# Nine keeled dorsal scutes. Mark a long, narrow upper ridge, and
# two flared, trailing corners with a scallop cut out of the underside.
for index,(start,end,width,tipy,tipv,thick) in enumerate([(4.3,6.8,42,714,51,18),(6.9,10.55,56,782,85,24.4),(10.4,14.0,37,817,156,21),(14.45,18.3,32.5,808,240,19),(18.4,22.28,30.5,801,300,17.9),(22.7,27.2,28,821,350,17.7),(27.6,32.2,25,854,398,15.2),(33.65,36.7,19.4,893,445,11.5),(37.55,40.24,14,925,488,9.2)]):
 def ridge(j):
  k=int(j);l=j-k;return mix(P[br[k][len(br[k])//2]],P[br[k+1][len(br[k+1])//2]],l)
 p=ridge(start);q=ridge(end)
 tipv+= [11,4,3,4,3,3,4,7,11][index]
 if index==0:p=p+V*8;q=q+V*6
 crest=A(0,tipy,tipv)
 thick*=.765 if index!=1 else .81
 width*=1.08
 middle=mix(p,q,.46)
 axis=unit(crest-middle)
 across=unit(np.cross(X,axis))
 scale=width/40
 rows=[]
 stations=[(-.37,.71),(-.04,.99),(.27,1.),(.54,.836),(.76,.61),(.91,.36),(.975,.17)]
 for j,(f,g) in enumerate(stations):
  rr=[]
  center=mix(middle,crest,f)
  for k in range(16):
   t=k*pi/8;s=sin(t);c=cos(t);absx=abs(s)
   # trailing lobes share one plane perpendicular to extrusion
   cx=width*g*s*(.91-.167*c)
   offset=thick*g*(-c+(1.74 if index==1 else 1.97)*absx**1.23-.19)
   offset+=scale*g*(1.31*cos(t*6+.31*j)+.61*sin(t*3-.34*j))
   offset-=scale*7.4*sin(pi*max(f,0))**1.3
   offset+=scale*1.73*g*cos(t*8+.18*j)
   if c<0:offset-=scale*4.1*max(0,-c)**5*g
   if j<2:offset=mix(thick*g*(-c+.60*absx),offset,.25 if j==0 else .55)
   pos=center+across*offset+X*cx+axis*scale*1.4*g*cos(t*6+.42*j)
   w=bodyw(mix(start,end,.50-.175*c+max(f,0)*.085),pi)
   rr.append(pt(pos,w))
  rows.append(rr)
 rows.append([pt(crest,bodyw(mix(start,end,.60),pi))]*16)
 grid([[pt(cen(rows[0])-axis*9.3,bodyw(mix(start,end,.4),pi))]*16]+rows,'spike',vs=[0,.09,.25,.43,.59,.74,.855,.95,1],quality=1.03)
def onlimb(rr,j,t):
 k=min(len(rr)-2,max(0,int(j)))
 n=len(rr[0]);r=(t*n/360)%n;i=int(r)
 def interp(row):return mix(P[row[i]],P[row[(i+1)%n]],r-i)
 return mix(interp(rr[k]),interp(rr[k+1]),j-k)
def limbwt(rr,j,t):
 k=min(len(rr)-2,max(0,int(j)))
 x=round(t*len(rr[0])/360)%len(rr[0])
 return blend(W[rr[k][x]],W[rr[k+1][x]],sat(j-k))
def limbn(rr,j,t):
 a=onlimb(rr,j,t+6)-onlimb(rr,j,t-6)
 b=onlimb(rr,j+.32,t)-onlimb(rr,j-.32,t)
 return unit(np.cross(a,b))
# Shingled, bowed leaves of keratin. Each tip stands clear of the next rank.
def leaf(rr,j,t,j2,t2,width,lift,rank=0,tag='scute'):
 n=8;rows=[];zig=rand(-2,2);ratio=rand(.90,1.03);slant=rand(-1.4,1.4)
 for k,(f,scale,h,r) in enumerate([(0,0,-4,0),(.21,.72,1,2.4),(.47,1,.87,3.8),(.68,.86,1,3),(.88,.54,1.05,1.75),(1,0,1.1,0)]):
  at=mix(j,j2,f);an=mix(t,t2,f)+sin(f*pi)*zig
  root=onlimb(rr,at,an);normal=limbn(rr,at,an)
  tangent=unit(onlimb(rr,mix(j,j2,f+.05),mix(t,t2,f+.05))-onlimb(rr,mix(j,j2,f-.05),mix(t,t2,f-.05)))
  a=unit(np.cross(tangent,normal));normal=unit(np.cross(a,tangent))
  root+=normal*(h if h<=0 else (h*lift if k!=1 else lift*.19))+a*(slant*sm(f))
  if rr is armrows and j>8:
   root-=normal*sm(f)*3.6
  if rr is legrows and j<14:root-=normal*sm(f)*2.1
  if rr is armrows and j>14:root+=(V*(25+slant*6.5)+X*6-Y*6)*sm(f)
  if rr is armrows and j>9:root+=(-Y*5+V*4-X*2)*sm(f)
  if rr is legrows and j<6:root+=(-Y*4-X*4)*sm(f)
  if rr is legrows and j>16:
   root+=(-normal*5+V*(3+slant*5.8)-Y*6)*sm(f)
   if t>64 and j>20:root+=V*sm(f)*11-Y*sm(f)*9
  if rr is legrows and 12<=j<13:root+=V*sm(f)*3
  if rr is armrows and j<.5:
   top=A(84,648-38*cos(radians(an)),116+9*abs(cos(radians(an))))
   root=mix(root,top,sm(1-f)*.79)
  if rr is armrows and j<5:
   root+=X*(-9*bell((root[2]-145)/25))
   if j<.5:
    root+=V*(-2.8*sm(1-f)+4.2*sm(f))
    root+=Y*(cos(radians(t))*3.4*sm(f))
  if rr is armrows and j>9:
   # Wrap the anterior and posterior leaves around the forearm.
   root+=X*(2-8*sm((65-t)/32))*sm(f)+Y*(-3-6*sm((66-t)/26))*sm(f)
  if rr is legrows and 5.7>j:
   root+=X*(-6.4*sm((71-t)/55))*sm(f)+V*sm(f)*5
  if rr is legrows and j>=17:
   root+=Y*(-4)*sm(f)
  root+=normal*sm(f)*1.22
  if rr is armrows and j>8:root+=Y*(4-9*sm(f))
  if rr is armrows and j<5:
   root-=V*sm(f)*7.3
   root+=X*(sm(f)*(1.6)+.085*(90-abs(90-t))*bell((at-1.06)/.86))
   if j<.5:root+=Y*(3.7*cos(radians(t)))
  w=limbwt(rr,at,an)
  if rr is armrows and j<5:
   w=blend('Shoulder.L','UpperArm.L',sm((root[2]-158)/67)*.81)
  if not scale:
   rows.append([pt(root,w)]*n);continue
  def shape(u):
   x=sin(u);z=cos(u)
   relief=z*r*(1+.23*cos(4*u+slant))*ratio-abs(x)**2*width*.29
   return root+a*x*scale*width+normal*relief-tangent*(width*.25*abs(x)**2)
  rows.append(ring(n,shape,w))
 # Keep the cross-sections ordered at the steep bend over the shoulder.
 start=P[rows[0][0]];tip=P[rows[-1][0]];axis=unit(tip-start)
 for q,k in zip(rows[1:-1],[.19,.44,.69,.89]):
  center=mix(start,tip,k)
  for i in q:
   P[i]-=axis*((P[i]-center)@axis)*.94
 if rr is armrows and j<.5:
  a=cen(rows[1]);b=cen(rows[2])
  for r1,r2 in zip(rows[1],rows[2]):P[r1]=a+.74*(P[r2]-b)
 grid(rows,tag,quality=.94,vs=[0,.18,.45,.78,.94,1])
def plumage():
 ar,lr=armrows,legrows
 for r,(j,end,lo,hi,num,width,lift) in enumerate([(1.84,4.71,20,162,7,17.5,10),(0.66,3.47,18,162,8,16.8,12.6),(-.18,2.45,12,168,8,17,13.8)]):
  for i,a in enumerate(np.linspace(lo,hi,num)):
   leaf(ar,j+rand(-.16,.16),a,end+rand(-.3,.26),a+(a-90)*.15+rand(-5,5),width*rand(.81,1.08),lift)
 for r,(j,end,lo,hi,num,width,lift) in enumerate([(14.55,20,31,133,5,14,10),(13.2,18.12,26,136,5,14.5,10),(11.88,16.23,26,142,5,15.4,10.3),(10.7,14.4,29,142,5,15.3,11),(9.74,12.88,39,130,4,14.2,12)]):
  for i,a in enumerate(np.linspace(lo,hi,num)):
   leaf(ar,j+rand(-.21,.21),a,end+rand(-.38,.4),a-14+rand(-8,7),width*rand(.84,1.07),lift)
 for r,(j,end,lo,hi,num,width,lift) in enumerate([(3.6,7.55,24,130,5,12.8,7),(2.7,6.24,38,137,5,13.3,7),(.96,4.8,56,142,4,14,6.4)]):
  for a in np.linspace(lo,hi,num):leaf(lr,j,a,end+rand(-.24,.24),a-14+rand(-4,4),width,lift)
 for j,end,lo,hi,num,width,lift in [(8.63,12.45,18,81,4,11.6,7),(7.43,10.9,12,69,4,10,7),(20.66,23.83,6,120,5,11.9,9.5),(17.15,21.5,0,114,6,11.8,10.2)]:
  for a in np.linspace(lo,hi,num):leaf(lr,j,a,end+rand(-.22,.22),a-14+rand(-3,3),width,lift)
 leaf(lr,6.7,0,9.6,-2,17.8,6,tag='knee')
 for a in (61,83,105):leaf(lr,12.28,a,15.68,a-9,9.9,5.7)
mirrored(plumage)
# A bloom of five gilled bracket mushrooms, on the creature's left only.
for i,(x,y,z,r,rot) in enumerate([(116,606,144,15,-.11),(148,649,139,15,.09),(156,625,153,13,.13),(142,600,167,14,.08),(169,645,170,14.2,.17)]):
 center=A(x,y,z);axis=unit(A(rot,(y-636)*.004,-1))
 u=unit(np.cross(Y,axis));v=np.cross(axis,u)
 w=blend('Shoulder.L','UpperArm.L',sm((z-155)/65)*.8)
 rows=[]
 for j,(f,h) in enumerate([(0,-1.32),(.24,-1.32),(.24,-.68),(.38,-.45),(.91,-.13),(1,-.051),(.98,.054),(.81,.30),(.57,.485),(.28,.57),(0,.59)]):
  c=center+r*axis*h
  if j<4:c+=A(-22,-(y-650)*.34,2.3)*sm((3-j)/3)
  if f:
   rows.append(ring(12,lambda t:c+f*r*((1+.035*cos(3*t))*u*cos(t)+.96*v*sin(t))+axis*(.6*sin(t*3+i)*f),w))
  else:rows.append([pt(c,w)]*12)
 grid(rows,'mushroom',quality=1.17,vs=[0,.04,.19,.28,.46,.51,.55,.68,.81,.91,1])
# Stringy sheets of swamp moss. Curved blade tapers, ridges and separate lengths.
def creeper(points,width,wt,seed=0,slim=False):
 rows=[]
 for j,p in enumerate(points):
  p=A(p);a=j/(len(points)-1);alpha=seed+.41*sin(j*.9+seed)
  r=width*((1-a)**.62)*(.83+.27*sin(seed+j*2.41))
  n=4 if slim else 5
  tangent=unit(points[min(j+1,len(points)-1)]-points[max(0,j-1)])
  if j==0:u=unit(np.cross(Y if abs(tangent@Y)<.86 else V,tangent))
  v=unit(np.cross(tangent,u))
  u=np.cross(v,tangent)
  u,v=u*cos(.3*sin(alpha))+v*sin(.3*sin(alpha)),v*cos(.3*sin(alpha))-u*sin(.3*sin(alpha))
  if j in (0,len(points)-1):rows.append([pt(p,wt(a))]*n)
  else:rows.append(ring(n,lambda t:p+r*(cos(t)*u+.68*sin(t)*v),wt(a)))
 grid(rows,'moss',quality=.64)
mossrng=random.Random(322)
def tuft(at,tan,norm,wide,length,wt):
 u=unit(np.cross(tan,norm));v=unit(np.cross(tan,u))
 q=at
 f=[(q,0),(q+tan*.23*length+norm*wide*.69,wide,wide*.68,u,v),(q+tan*.58*length+norm*wide,wide*.75,wide*.54,u,v),(q+tan*length+norm*wide*.85,0)]
 loft(f,wt,'moss',5,quality=.79)
def growth():
 for h,sign in enumerate([-1,1]):
  t='UpperArm.L'
  # two supports on each deltoid
  top=A(88,650+sign*42,131);out=A(98,650+sign*59,203)
  g=bone(('Moss.Chest' if sign==-1 else 'Moss.Back')+'.L',t,out,out+V*76)
  for i in range(8):
   side=rand(-11,11)
   a=top+A(side-44,sign*rand(-30,-18),rand(-21,-7))
   b=out+A(side,sign*rand(-2,6),rand(-12,15))
   end=rand(235,308) if i%3 else rand(224,258)
   if i==5:end=318
   pts=[a,a+A(16,sign*10,0),mix(a,b,.39)+Y*(sign*12)-V*17,mix(a,b,.62)+Y*(sign*13)-V*14,mix(a,b,.77)+Y*(sign*6)+X*rand(-6,5),b]
   for j in range(1,5):
    p=mix(b,A(b[0]+rand(-4,4),b[1]+rand(-2,2),end),j/4);pts.append(p+A(rand(-1.6,1.6),rand(-2,2),0))
   def wt(f):return ramp(f,[(0,blend(chest,'Shoulder.L',.29)),(.31,'Shoulder.L'),(.56,t),(.78,g)])
   creeper(pts,rand(3.2,6.2),wt,rand(-.7,.7))
   # sprouts point out, then droop in the direction of the main blade
   ran=mossrng.uniform
   for j in ([2,3,4,5] if i%3==0 else [3,4]):
    h2=ran(.09,.39);q=mix(pts[j],pts[j+1],h2)
    tangent=unit(pts[j+1]-pts[j]+A(ran(-8,8),sign*ran(-2,2),3))
    tuft(q,tangent,Y*sign,ran(3.8,6.4),ran(16,31),blend(wt(j/9),wt((j+1)/9),h2))
  for i in range(5):
   a=rand(17,67) if sign==-1 else rand(111,158)
   p=mix(onlimb(armrows,3,a),cen(armrows[3]),.26)
   b=onlimb(armrows,4.6,a)+limbn(armrows,4.6,a)*9
   pts=[p,mix(p,b,.68),b,b+A(0,0,12),b+A(-4,-2,25),b+A(-6,-1,rand(34,66))]
   creeper(pts,rand(3,6),lambda f:blend(t,g,sm((f-.4)*2)*.57),rand(-2,1),True)
  # fringe cascading around elbow
  fore='Forearm.L'
  edge=48 if sign==-1 else 145
  p=onlimb(armrows,11,edge)
  g=bone(('Moss.Wrist' if sign==-1 else 'Moss.Elbow')+'.L',fore,p,p+V*59)
  for i in range(6):
   a=edge+rand(-36,-19) if sign==-1 else edge+rand(-17,9)
   top=mix(onlimb(armrows,9,a),cen(armrows[9]),.36)
   b=onlimb(armrows,11.7,a)+limbn(armrows,11.7,a)*rand(11,15)+Y*sign*6
   if sign<0:b+=A(-4,-7,0)
   pts=[top,mix(top,b,.31)+Y*sign*6,mix(top,b,.68)+X*4,b]
   for j in range(1,5):pts.append(b+A(j*rand(.7,1.7),rand(-3,2),j*rand(12.5,16.2)))
   pts[-1][2]=b[2]+rand(67,101)
   def wtrail(a):return ramp(a,[(0,blend(t,fore,.53)),(.32,fore),(.75,g)])
   creeper(pts,rand(3.2,6.1),wtrail,rand(-1,1))
   j=(i%3)+1
   tuft(mix(pts[j],pts[j+1],.22),unit(pts[j+1]-pts[j]+X*ran(-6,6)),Y*sign,ran(3.9,5.8),ran(16,25),blend(wtrail(j/7),wtrail((j+1)/7),.22))
mirrored(growth)
# Reflow the inverted V at the hip and redistribute skin weights at the sockets.
for j in range(27,34):
 for i,k in enumerate(br[j][:len(br[j])//2]):
  x,y,z=P[k];a=i*40/len(br[j])
  d=bell((a-7.6)/4.9)*bell((j-29.4)/2.1)
  P[k]+=A(-5.3*min(1,x/30),.3,-16)*d
  if j>=30:P[k][0]-=5*d*min(1,x/30)
for a,b in mirrorid.items():
 if P[a][0]>0 and P[a][1]<825:
  P[b]=P[a]*A(-1,1,1)
  W[b]={(k[:-2]+'.R' if k.endswith('.L') else k):v for k,v in W[a].items()}
groin=[i for i,p in enumerate(P) if abs(p[0])<56 and 641<p[1]<774 and 380<p[2]<437 and any(n.startswith(('Tail','Pelvis','Thigh')) for n in W[i])]
roundoff(groin,18,.56,.068)

# Soften the ventral neck join and the continuous heel pad.
roundoff(faceend[0:9]+faceend[32:]+sum([row[:9]+row[-8:] for row in br[:4]],[])+low[-2][3:18],3,.51,.1)
for i,p in enumerate(P):
 x,y,z=p;ax=abs(x)
 if ax>73 and z<281:
  p[0]*=1.-.041*bell((z-143)/39)*sm((ax-73)/54)
 if z>500 and ax>47 and y<775:
  if z>625 and y>649:
   p[1]+=5*bell((z-655)/15)*sm((y-678)/27)
  elif z<566:
   p[1]+=7*bell((z-542)/20)*sm((y-696)/35)
 if ax<61 and z<132 and y<602:
  p[2]+=2.8*sm((603-y)/35)*sm((ax+26)/56)
 if ax<53 and y>768 and z>412:
  p[2]+=4*sm((y-768)/45)*sm((924-y)/39)

# Align eyelid and eyeball pivots to the final tilt of the snout.
for n,(par,h,t) in B.items():
 if n.startswith(('Eye.','Lid.')):
  B[n][1]=h+V*2.8
  B[n][2]=t+V*2.8

def trims():
 for j,a in enumerate((28,56,88,113)):
  leaf(legrows,15.75+.17*j,a,19.46-j*.21,a+12,10.4 if j!=3 else 8.5,7.6)
 for i,a in enumerate([-12,18]):
  leaf(legrows,18.5,a,22.13,a+8,10,7)
 for i,a in enumerate((21,16,15)):
  leaf(armrows,10.54+i*1.6,a,14.23+1.81*i,a-3,12.4,7.9)
mirrored(trims)

# Roll the far end of the tail through the plane of curvature.
roundoff(sum(br[38:],[]),2,.29,.05)
# round the horizontal bend so the end flows continuously into the taper
for j,row in enumerate(br[38:],38):
 c0=cen(row)
 for i in row:
  P[i][0]=(P[i][0]-c0[0])*(1.04+.055*bell((j-44)/3))-58*(max(0,(j-37)/13))**2.75
  P[i][2]+=2.9*bell((j-43)/3)


# Narrow anklebones, slope down the top of each toe, soften the side of the palm.
for i,p in enumerate(P):
 x,y,z=p;ax=abs(x)
 if z>524 and y<754 and ax>36:
  p[0]-=np.sign(x)*3.0*sm((z-524)/130)
  p[2]-=min(2.65,2.65*sm((z-600)/35))*sm((664-z)/16)*sm((y-581)/31)
 if z>419 and 128<ax and y<614:
  if any('Thumb.' in n for n in W[i]):
   p[1]-=11.1*sm((180-ax)/39)*sm((z-419)/30)
for n,(par,h,t) in B.items():
 if n.startswith(('Toe.','Foot.','Hock.')):
  for i,pt0 in enumerate((h,t),1):
   x,y,z=pt0
   B[n][i]=pt0-X*np.sign(x)*3*sm((z-524)/130)
 if n.startswith('Thumb.'):
  for i,pt0 in enumerate((h,t),1):
   x,y,z=pt0
   B[n][i]=pt0-Y*11.1*sm((180-abs(x))/39)*sm((z-419)/30)
# Moss at the raised shoulder collar and down the inner edge of the elbow.
def fronds():
 for sign in [-1,1]:
  upper='UpperArm.L';drape=('Moss.Chest' if sign<0 else 'Moss.Back')+'.L'
  for j in range(4):
   q=A(79+j*6,650+sign*(41+rand(-4,4)),127+rand(-7,9))
   root=mix(q,A(54,650+sign*24,167),.72)
   tip=A(102+j*5,650+sign*66,165+rand(2,39))
   pts=[root,q,mix(q,tip,.27)+A(2,sign*4,2*sin(j*4.23)),mix(q,tip,.68)+Y*(sign*5.4)+X*(3.82*sin(j*4)),tip,tip+V*(14+rand(-1,19))]
   wfun=lambda f:ramp(f,[(0,chest),(.26,'Shoulder.L'),(.88,upper),(1,drape)])
   for n0 in (2,3):
    point=mix(pts[n0],pts[n0+1],.11)
    leafdir=unit(pts[n0+1]-pts[n0]+A(8.7*cos(11*j+n0),sign*2,4))
    tuft(point,leafdir,Y*sign,3.2+cos(j*n0*13),13+4.2*sin(j+3*n0),blend(wfun(n0/5),wfun((n0+1)/5),.11))
   creeper(pts,rand(3.3,5.8),wfun,rand(-2,2),True)
  for j in range(3):
   ang=(12+11*j) if sign<0 else (148+11*j)
   center=onlimb(armrows,10.1,ang)
   norm=limbn(armrows,10.1,ang)
   fp=mix(center,cen(armrows[10]),.37)
   q=center+norm*14
   bent=q+A(8+rand(-6,4),sign*14,22)
   pts=[fp,q,bent,mix(bent,q,.23)+A(4,0,31),bent+A(4,0,rand(42,77))]
   creeper(pts,rand(5.4,7.1),lambda f:blend(upper,'Forearm.L',sm(f*2)*.23+.77),rand(-2,1),True)
mirrored(fronds)
