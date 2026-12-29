from forms import *
from anatomy import wart
F=.385; O=5.7
def facep(x,d,h):return stack(F*x,d,h*F+O)
profile=curve([[30,6,-36,-25],[32,25,-50,-14],[40,51,-63,3],[55,74,-74,14],[73,89,-80,22],[91,99,-84,26],[114,107,-85,28],[133,110,-84,30],[149,112,-83,30],[164,114,-84,31],[180,115,-86,31],[198,117,-90,29],[213,124,-93,27],[225,130,-94,23],[243,138,-98,16],[263,141,-98,7],[279,138,-96,-2],[293,129,-93,-11],[308,115,-89,-21],[320,90,-83,-30],[329,53,-75,-41],[333,19,-65,-52]])
def features(x,y):
 a=abs(x);d=0
 # Socket rim, bruised cheeks, maxilla and jowls
 d+=gs(a,y,52,147,32,15)*4.2+gs(a,y,82,145,21,26)*.25
 d-=gs(a,y,86,166,25,19)*6.1+gs(a,y,91,187,22,22)*3.8
 d-=gs(a,y,96,262,39,47)*8.2+gs(a,y,35,203,32,22)*5.1
 d-=gs(a,y,62,209,45,28)*4.3+gs(a,y,0,214,65,10)*2.6
 d+=G((a-46-.72*(y-169))/6.5)*G((y-193)/30)*2.95
 d-=G((a-57-.71*(y-169))/9)*G((y-196)/32)*2.5
 d-=gs(a,y,0,169,24,41)*3.9
 d+=gs(a,y,0,203,3,13)*1.45
 d-=gs(a,y,53,120,48,21)*4
 # forehead
 d-=gs(a,y,0,113,16,21)*2.9
 for h in (80,93,101):d+=G((y-h+3*sin(a/18)+.0013*a*a)/2.7)*G(a/62)*1.2
 d+=G((a-7+.18*(y-112))/2.7)*G((y-111)/16)*1.3
 # chin fat, corner pouches
 d+=G((y-222-.0035*a*a)/3.6)*G(a/90)*1.9
 d-=gs(a,y,4,276,65,43)*3.3+gs(a,y,83,239,21,22)*4.1
 d+=G((a-110+.1*(y-250))/8)*G((y-252)/34)*2.2
 return d
def front(x,h):
 rx,fr,bk=np.moveaxis(profile(h),-1,0)
 q=np.minimum(abs(x)/rx,1)
 return (fr+bk)/2-(bk-fr)/2*sqrt(1-q*q)+features(x,h)
def base():
 h=A([30,32,36,42,50,60,70,77,82,88,94,100,107,116,127,135,142,147,154,160,165,171,180,190,201,210,217,222,227,234,242,253,264,276,288,298,308,317,323,329,333])[:,None]
 a=A([0,5,10,15,20,24,28,32,36,40,45,50,56,63,69,76,84,93,104,118,133,149,165,180])*pi/180
 t=np.r_[-a[:0:-1],a[:-1]][None,:]
 rx,fr,bk=np.moveaxis(profile(h),-1,0)
 x=rx*sin(t);d=(fr+bk)/2-(bk-fr)/2*cos(t)+features(x,h)*sm(cos(t)*3)
 add('Head | skull and muzzle',facep(x,d,h),'face','Head',density=[2.28,2.2],cap=True)
 for x,h,r in [(-47,77,3.38),(-59,86,1.3),(45,73,1.88),(-45,184,1.1),(102,233,1.6)]:
  wart(facep(x,front(x,h),h),r,'Head')
def eyes(s):
 # hooded, pale, set-in eyes and lower lids
 def fp(x,d,h):return facep(x*s,d,h)
 c=fp(52,-74.9,144.6)
 bone='Eye'+ids(s)
 ball('Globe'+ids(s),c,(7.63,7.75,6.3),'eye',bone,16,10,density=3.3,info=s)
 x=A([23,29,36,44,52,60,68,75,81,87])
 a=(x-53)/30
 bottom=144.3+7.4*(1-a*a)+.65*a
 top=145.2-6*(1-a*a)-2*a
 for bot in [True,False]:
  out=[]
  for v,k in [(0,0),(.13,1.4),(.34,1.75),(.64,.9),(.9,.15),(1,-.4)]:
   y=bottom+v*13 if bot else top-v*8
   d=front(x,y)
   globe=-74.9-7.75*sqrt(np.maximum(0,1-((x-52)*F/7.63)**2-((y-144.6)*F/6.3)**2))
   dep=mix(np.minimum(d,globe)-.52,d+.9,v**4)-k*G(a)
   out.append(fp(x,dep,y))
  add(('Lower' if bot else 'Upper')+' lid'+ids(s),out,'lid','Head',wrap=False,rev=bot!=(s>0),density=2.9,info=bot)
 # monumental furrowed brow, swept up at outer corner
 rows=[[2,116,-86,7,4],[7,118,-87,13,6.3],[15,120,-87,18,8.5],[23,123,-86,20,10],[33,124,-85.7,18,10.2],[42,123,-84.8,17,9.4],[51,122,-83,16,9.5],[60,121,-81,16.7,9],[70,122,-78,17.7,8.6],[78,124,-74,17,8],[85,128,-70.6,15.1,6.7],[91,134,-65,12,5.3],[94,137,-61,7,3.9],[95,137,-58,3,2.4]]
 x,h,d,r,w=[a[:,None] for a in A(rows).T]
 t=sample(pi*2,13)[None,:]-pi
 out=fp(x+sin(t)*(x-45)*.065,d-w*cos(t),h+sin(t)*r+2.85)
 add('Furrowed brow'+ids(s),out,'brow','Head',rev=s>0,cap=True,density=2.55)
 if s==1:wart(fp(32,-90.7,105),2.72,'Head')
def nose():
 rows=[[119,12,-88,-79],[128,18,-88.3,-77],[137,20,-89,-76],[143,22,-91.2,-78],[148,25,-94.2,-78],[153,32,-96.4,-79],[157,37,-97.7,-80],[162,40,-98.45,-81],[166,41,-98.8,-81],[170,40,-98.4,-81],[174,38,-97.3,-81],[177,35,-96.3,-82],[181,19,-94.5,-83],[185,11,-92.1,-85],[187,6,-90,-86]]
 h,r,fr,bk=[x[:,None] for x in A(rows).T]
 t=sample(pi*2,28)[None,:]-pi
 x=sin(t)*r;ax=abs(x);y=h+sm((h-167)/12)*(.4-4*G((ax-23)/6))
 d=(fr+bk)/2-(bk-fr)/2*cos(t)
 d+=(-2.55*gs(ax,h,33,165,9,10)+4.6*gs(ax,h,25,174,7,5)+2.25*gs(ax,h,20,155,4,10))*sm(cos(t)*4)
 add('Nose | broken bridge',facep(x,d,y),'nose','Head',cap=True,density=2.88)
 for s in [-1,1]:
  ball('Naris',facep(25*s,-92.95,174.7),(3.7,1.8,1.43),'dark','Head',10,4,orient=[[.92,.18*s,-.34*s],[-.19*s,.98,0],[.33*s,.06,.94]],density=1.15)
def lips():
 x=np.linspace(-99,99,27)[None,:]
 arc=(x/99)**2
 mid=221.5+29*arc-.8*cos(x/16)+.6*sin(x/6)
 out=[]
 for k,b in [(-3,-1),(0,1.3),(2,2.5),(5,4.5),(10,5.6),(16,5.4),(20,3.6),(23,1.85),(26,.2),(30,-1.2)]:
  h=mid+k*(1-.39*arc)
  d=front(x,h)-b*(1-.42*arc)*sm((102-abs(x))/22)
  out.append(facep(x,d,h)[0])
 add('Pouting lip',out,'lip','Head',wrap=False,density=2.75)
 path=facep(x,front(x,mid)-1.1,mid)[0]
 tube('Mouth line',path,.46*sm((106-abs(x[0]))/33)+.045,'dark','Head',6,density=1.7)
 for s in [-1,1]:
  # tusks from base to tip, one chipped
  row=A([[245,71,-95,14,5.7],[238,72,-96,15.6,6.0],[229,74,-97,14.7,5.8],[218,76,-98.4,12.7,4.9],[209,77.4,-100,10.3,4.1],[203,77.4,-101.2,8.7,3.5],[199,77,-102,7.5,3.15],[197,76.8,-102.2,7.1,3]])
  if s<0:row=np.vstack((row,[[191,76,-102.8,5.2,2.3],[186,74.5,-103,3.4,1.55],[184,73.4,-103,.9,.64]]))
  h,x,d,r,w=[a[:,None] for a in row.T]
  a=sample(2*pi,12)[None,:]-pi
  y=h+sin(a)*.1
  if s>0:y[-1]+=A([1,-2,2,0,-2,3,0,-3,1,-1,1,0]);y[-2]+=1
  add('Chipped ivory' if s>0 else 'Ivory',facep(s*(x+r*sin(a)),d-w*cos(a),y),'tusk','Head',cap=True,rev=s>0,density=1.98,info=s)
def ears(s):
 border=A([[97,149],[107,138],[118,134],[131,129],[144,124],[150,125],[155,130],[156,137],[154,145],[157,151],[154,158],[151,153],[148,161],[151,171],[154,177],[153,184],[150,182],[150,188],[146,193],[141,188],[141,196],[137,203],[130,209],[122,210],[116,206],[111,198],[109,190],[105,177],[101,166]])
 # concentric shell from inner bowl over helix to rear
 p=[]
 for k,d in [(.17,-30),(.5,-34),(.61,-39),(.73,-45),(.85,-47),(.95,-45),(1.,-41),(.95,-37),(.72,-30),(.25,-25)]:
  x,h=(A([124,166])+(border-[124,166])*k).T
  z=d-9+.33*(x-127)-.037*(h-160)+gs(x,h,114,172,10,11)*(-8)+3*sin((h-160)*.13)*k
  p.append(facep(x*s,z,h))
 add('Notched ear'+ids(s),p,'ear','Head',rev=s>0,cap=True,density=2.35,info=s)
 path=A([[113,-47,154],[115,-43,161],[119,-42,169],[119,-44,174],[118,-45,180],[115,-45,184]])
 tube('Antihelix',facep(s*path[:,0],path[:,1]-9,path[:,2]),[1,2.6,3.7,3.5,3,1.1],'ear','Head',8,info=s,density=1.9)
def beard():
 # lifted central beard with pointed tied end
 rows=A([[256,0,-98,11,3.4],[267,0,-98,33,7.5],[280,0,-99,49,10],[297,0,-99,55,13.4],[317,0,-98,53,14.5],[336,0,-95,47,14],[354,0,-92.6,39,11.5],[371,0,-92.1,34,10.2],[387,0,-93.4,23,8],[402,0,-94,19,7.1],[415,0,-95,21,7.7],[432,-1,-97,26,9],[448,-2,-98,24,8],[462,-3,-99,16,6.5],[474,-2,-99,7.7,3.25],[483,1,-98,1.3,1]])
 def locks(p,t,h):
  f=cos(8*t+h*F*.14+sin(h*.058))*cos(t*2+.3)
  p[...,1]-=f*1.08
  return p
 rows[:,0]=rows[:,0]*F+O;rows[:,1]*=F;rows[:,3]*=F
 loft('Forked goatee',rows,26,'beard','Beard',deform=locks,density=2.32)
 for s in [-1,1]:
  for i in range(3):
   r=A([[(264,10,-100),(279,19,-105),(301,23,-109),(324,20,-109),(344,13,-106),(362,6,-102),(373,1,-100)],
        [(269,23,-99),(285,34,-105),(304,39,-106),(320,34,-106),(339,29,-103),(355,18,-101),(371,11,-98)],
        [(278,38,-95),(294,51,-98),(310,56,-98),(326,53,-97),(341,44,-96),(355,42,-94),(364,45,-93)]][i])
   tube('Silver lock',facep(r[:,1]*s,r[:,2],r[:,0]),A([1,3,3.3,3.7,2.9,1.7,.26])*[1,.85,.85][i],'beard','Beard',6,density=2.1)
  path=facep(A([13,20,26,25,20,21])*s,A([-99,-101,-101,-102,-102,-101]),A([410,419,433,445,456,467]))
  tube('Whisker',path,[1.45,2.1,2.4,2,1,.2],'beard','Beard',6,density=2)
 for i in range(4):
  t=sample(2*pi,13)
  path=facep(sin(t)*(23+cos(i*1.67)), -94.4-8.6*cos(t),391+6.45*i+sin(t+i*2.3)*2.9)
  tube('Twine',path,1.51,'cord','Beard',5,axis=(0,0,1),loop=True,density=1.6)
def build():
 start=len(parts)
 base()
 for s in (-1,1):eyes(s);ears(s)
 nose();lips();beard()
 for a in parts[start:]:
  a.p[:,1]-=8
  if not np.shares_memory(a.xyz,a.p):a.xyz[:,:,1]-=8
