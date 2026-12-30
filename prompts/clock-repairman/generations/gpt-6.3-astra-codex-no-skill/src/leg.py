def hip(s):return V((s*37,-13,350))
def knee(s):return V((s*65,-17.7,506))
def ankle(s):return V((s*86,1.2,686))
def toe(s):return V((s*99,-49,730))
def legs(s,p):
 z=p.z
 left=lr(s)
 if z<429:
  return blend('hips','thigh'+left,clamp((z-326)/73)*(.38+.62*clamp(abs(p.x)/24))+.62*clamp((z-375)/53)*(1-clamp(abs(p.x)/24)))
 if z<620:
  return blend('thigh'+left,'shin'+left,(z-474)/65)
 return blend('shin'+left,'foot'+left,(z-660)/44)
def shoes(s,p):
 if p.z<683:return blend('shin'+lr(s),'foot'+lr(s),(p.z-647)/36)
 return blend('foot'+lr(s),'toe'+lr(s),(-p.y-37)/25)
Part('10   Workwear   •   Trousers','hips')
# oriented strip from front rise around the hip to the rear seam
tops=[(292,57,-18,45),(305,61,-17,46),(319,67,-16.5,48),(332,71,-15,51),(348,75,-13.5,54),(362,77.4,-13,54),(373,78.8,-13,53.6)]
lowers=[(386,41,-12,39,52),(405,44,-12,38.7,51),(432,50,-12,36.5,49),(461,55,-12,33.5,45),(476,59,-11.5,34.4,42),(489,61,-11,33.3,40.5),(502,64,-11,31,39.5),(512,66,-9,32.1,39.7),(520,67.9,-9,32.4,39.6),(527,69,-7,32.2,37.7),(535,70,-5.7,30.8,36.9),(545,71,-5,33.7,37.6),(570,72,-1,37.7,37.8),(585,73,0,36.3,37.1),(603,77,1,32.4,36),(628,81,1,28.6,33.8),(636,82,1.5,28.7,34.4),(647,82.5,2.3,31.2,36.4),(657,82,2.3,32.4,35.7),(663,83,2.6,30,34),(670,83.1,2.6,26.3,31),(673,83.4,2.8,24.7,29.6),(673.3,83.4,2.8,21.6,26.7)]
shared={}
def pantleg(s):
 a=[]
 def ringVertex(q,common):
  x,y,z=q
  key=tuple(round(v,5) for v in q)
  if common and key in shared:return shared[key]
  vid=obj.vert(V(q),legs(s,V(q)) if not common else 'hips')
  if common:shared[key]=vid
  return vid
 for j,(z,w,y,d) in enumerate(tops):
  r={}
  for i in range(3,18):
   angle=(i-3)*pi/14
   x=w*sin(angle)**.88
   b=-d*math.copysign(abs(cos(angle))**.88,cos(angle))
   f=clamp((z-342)/31)**2
   az=i*tau/20
   if i not in [3,17]:x=mix(x,w*(1-cos(az))*.5,f*.9)
   b=mix(b,-d*sin(az),f*.95)
   r[i]=ringVertex((s*x,y+b,z),i in [3,17])
  a.append(r)
 # bridge under seat
 r=a[-1]
 for i in (-2,-1,0,1,2):
  r[i%20]=ringVertex((0,-13-14.64*i,373+9.2*cos(i*pi/6)),True)
 for j,(z,x,y,w,d) in enumerate(lowers):
  r={}
  amp=interp([(386,.3),(435,0),(457,.18),(494,.4),(520,1),(545,.55),(587,.2),(621,.24),(649,.9),(671,.6)],z)[0]
  for i in range(20):
   t=i*tau/20
   dz=amp*(3.6*cos(2*t-.052*z)+2.4*sin(3*t+.07*z)+1.4*cos(t*4))
   dd=amp*(1.47*cos(3*t+.04*z)+.9*sin(4*t+.12*z))
   r[i]=ringVertex((s*(x-(w+dd)*cos(t)+max(0,cos(t))**3*interp([(386,3.3),(405,4.1),(432,3.3),(461,0)],z)[0]),y-(d+dd)*sin(t),z+dz),False)
  a.append(r)
 for j,(ra,rb) in enumerate(zip(a,a[1:])):
  inds=list(range(3,17)) if j<len(tops)-1 else list(range(20))
  for i in inds:
   i1=(i+1)%20
   ids=[ra[i],ra[i1],rb[i1],rb[i]]
   uv=[(u/20,clamp(((742-obj.v[idx].z/S)-290)/390)) for idx,u in zip(ids,[i,i+1,i+1,i])]
   obj.face(ids,'trouser',uv)
 obj.face([a[-1][i] for i in range(20)],'pants3',smooth=False)
 return list(a[0].values())
topA=pantleg(1);topB=pantleg(-1);obj.face(topA+topB[1:-1][::-1],'pants3',smooth=False)
def seampt(k,row,extra=.25):
 p=mix(obj.v[topA[0]],obj.v[topA[1]],0)
 z,w,y,d=tops[row];f=clamp((z-342)/31)**2
 return V((k,y-d*mix(1,sin(3*pi/10),f*.95)-extra,z))
tube([seampt(0,i) for i in range(2,7)],.56,'pants3',5)
tube([seampt(11,i,-.1) for i in range(2,5)]+[seampt(10,5,1.38),seampt(6,5,1.25)+Z*1,seampt(2,5,0)+Z*1.8],.63,'pants3',5)
Part('11   Workwear   •   Knee reinforcements','hips')
for s in [-1,1]:
 def kneepad(x,dz,k):
  z=506+dz
  cx,cy,rx,ry=interp(lowers,z)
  return V((s*(cx+x+.64),cy-ry*sqrt(max(0,1-(x/rx)**2))-k,z))
 wt=lambda p:legs(s,p)
 plane=[];coords=[]
 for j in range(11):
  y=[-1,-.944,-.80,-.56,-.26,0,.26,.56,.80,.944,1][j];row=[];co=[]
  for i in range(7):
   x=[-1,-.89,-.64,0,.64,.89,1][i]
   # rounded corners
   dx,dz=x*19.4,y*33.8
   if abs(x)>.8 and abs(y)>.85:
    dx=math.copysign(18 if abs(x)==1 or abs(y)==1 else 15,x)
    dz=math.copysign(32 if abs(x)==1 or abs(y)==1 else 29,y)
    if abs(x*y)==1.:dx,dz=14.4*x,33.4*y
    elif abs(x)==1:dx,dz=18.35*x,math.copysign(30.9,y)
    elif abs(y)==1:dx,dz=math.copysign(11.9,x),y*33.8
   row.append(kneepad(dx,dz,4.4+1.42*(1-x*x)+.51*(1-y*y)))
   co.append((dx,dz))
  plane.append(row);coords.append(co)
 # Shift the corner sample onto the quarter circle
 for j in [0,10]:
  for i in [0,6]:
   dx=math.copysign(16.5,i-3);dz=math.copysign(32.45,j-5)
   coords[j][i]=(dx,dz);plane[j][i]=kneepad(dx,dz,4.53)
 a=grid(plane,'guard',wt,uv=lambda j,i,p:(i/6 if i in [0,6] else (.5+coords[j][i][0]/38.8),(.5+coords[j][i][1]/67.6)),wrap=False)
 border=[(0,i) for i in range(7)]+[(j,6) for j in range(1,11)]+[(10,i) for i in range(5,-1,-1)]+[(j,0) for j in range(9,0,-1)]
 old=[a[j][i] for j,i in border]
 for ex,ey,k0,shade in [(1.064,1.034,3.44,'patch'),(1.106,1.064,1.55,'edge'),(1.106,1.064,-5.7,'pants3')]:
  rr=[obj.vert(kneepad(coords[j][i][0]*ex,coords[j][i][1]*ey,k0),wt) for j,i in border]
  for i in range(len(old)):obj.face([old[i-1],old[i],rr[i],rr[i-1]],shade)
  old=rr
 obj.face(rr,'pants3',smooth=False)
# ankle boots, rubber heels, brass toe caps and lacing
for s in [-1,1]:
 Part('12   Cobbler   •   Boot'+lr(s),lambda p,s=s:shoes(s,p))
 u=unit((s*.967,.254,0));v=unit((-.254*s,.967,0))
 def pt(x,y,z):return V((s*86,2,z))+u*x+v*y
 # height, front, heel, width, exponent
 uppers=[(650,-23,22,20,.83),(667,-26,24,22.4,.84),(678,-27,25.1,22.6,.86),(687,-31,25.5,22.5,.85),(695,-40,27.5,23.2,.85),(702,-53,28.4,24.7,.81),(707,-67,29.6,25.5,.81),(710,-77,29.3,26.2,.8),(716,-84.8,28.6,27,.77),(723,-87,28.3,27.5,.75),(730,-87,28,27.6,.76)]
 def shoePt(t,f,b,w,e):
  ax=math.copysign(abs(sin(t))**e,sin(t));ay=math.copysign(abs(cos(t))**e,cos(t))
  k=1-.108*(1-ay)*.5-.122*exp(-((ay+.15)/.46)**2)
  return w*ax*k,mix(f,b,.5-.5*ay)
 n=24;rows=[]
 for z,f,b,w,e in uppers:
  row=[]
  for i in range(n):
   x,y=shoePt((i/n-.5)*tau,f,b,w,e)
   row.append(pt(x,y,z))
  rows.append(row)
 grid(rows,'leather',uv=lambda j,i,p:(i/n,j/10),caps='boot')
 # sole and welt with shaped midfoot instep
 rows=[]
 for z,f,b,w in [(726,-86,27.4,27.6),(727,-89,29.5,29.3),(729.5,-89.5,30,29.7),(739.6,-90,30,29.85),(742,-88.5,28.6,28.5)]:
  row=[]
  for i in range(n):
   x,y=shoePt(i*tau/n,f,b,w,.74)
   row.append(pt(x,y,z-clamp((z-729)/6)*clamp((y+39)/26)*7.3))
  rows.append(row)
 grid(rows,['ink','welt','sole','ink'],caps='sole')
 block(pt(0,6.7,735),u,v,Z,22.1,22,6.7,7.6,1.6,['ink','sole','ink'])
 rows=[]
 for z,f,b,w,e in uppers[6:]:
  row=[]
  for i in range(13):
   limit=math.acos(min(1,((53+(f+b)/2)/((b-f)/2))**(1/e)))
   x,y=shoePt(limit*(i/6-1),f,b,w,e)
   row.append(pt(x*1.025,y-1.55,z-1.2 if z<721 else min(z,727)))
  rows.append(row)
 panel(rows,'toecap','bronze',v*1.97,'bronze',uv=lambda j,i,p:(i/12,j/4))
 tube([rows[j][0] for j in range(4,-1,-1)]+rows[0][1:-1]+[rows[j][-1] for j in range(5)],.79,'ink',5)
 # laces rise in crossing pairs above the vamp
 def vamp(x,z,gap=0):
  f,b,w,e=interp(uppers,z)
  return pt(x,f+(abs(x)/w)**2.5*13-gap,z)
 for side in [-1,1]:
  tube([vamp(side*14.5,z,0) for z in [669,679,687,695,702,705]],.8,'ink',5)
 for j,(z,h) in enumerate([(673,7),(680,6.4),(686.3,6.4),(692.5,5.2),(697,4.2)]):
  for q in [-1,1]:
   tube([vamp(-q*10,z),vamp(-q*5,z+h*.26,1.7),vamp(0,z+h*.5,2.4+q),vamp(q*6,z+h*.82,1.66),vamp(q*10,z+h,0)],1.2,'welt',5)
 tube([vamp(x,702,max(0,2.2-abs(x/5))) for x in [-11,-4,4,11]],1.25,'welt',6)
