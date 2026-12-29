from forms import *
# transverse sections: width, ventral and dorsal limits.
trunk=curve([
 [33,8,-12,19],[35,37,-32,54],[39,63,-51,74],[46,92,-61,90],[54,116,-66,104],[71,132,-69,113],
 [92,140,-72,119],[114,140,-75,121],[132,137,-82,122],[152,134,-88,121],
 [177,130,-94,119],[195,128,-96,116],[211,128,-93,110],[219,128,-95,104],
 [238,127,-106,108],[254,126,-115,106],[267,132,-120,111],[290,139,-125,114],
 [301,138,-126,113],[313,133,-125,108],[330,130,-121,105],[344,129,-114,104],
 [363,133,-101,109],[384,135,-97,111],[408,125,-87,102],[435,106,-73,82],[464,73,-59,62],[485,19,-20,33]])
def chest(x,h):
 ax=abs(x)
 cleft=G(x/11)
 mid=190+.33*(ax-57)
 slope=sm((h-111)/64)*sm((222+.18*(ax-55)-h)/24)
 bulge=(G((ax-64)/50)*.46+.54)*sm((119-ax)/34)*slope
 return (15+8*G((mid-h)/18))*bulge*(1-.82*cleft)+4*G((h-162)/33)*G((ax-52)/52)-4.3*G((h-(212+.14*(ax-56)))/5)*G((ax-65)/44)+3*G((h-307)/31)*G((ax-33)/51)-3.2*gs(x,h,0,326,7,5)-2.3*gs(x,h,0,173,4,24)
def backform(x,h):
 ax=abs(x)
 spine=G(x/(7+.03*h))
 crease=G((h-(154+.75*ax))/6)*G((ax-83)/58)
 return 7*G((ax-48)/33)*G((h-127)/68)+6*gs(ax,h,84,177,36,41)-spine*(3+7*G((h-85)/80))-crease*5-2.5*G((h-242+.33*ax)/7)*G((ax-83)/40)
def torpos(t,h):
 t,h=np.broadcast_arrays(t,h)
 rx,front,back=trunk(h).T if h.ndim==1 else np.moveaxis(trunk(h),-1,0)
 c=cos(t);s=sin(t)
 x=rx*s
 d=(front+back)/2-(back-front)/2*c-chest(x,h)*sm(c*2)+backform(x,h)*sm(-c*2)
 # lateral fold in flanks, armpit
 x+=sign(x)*(-3*G((h-254+5*c)/5)-4*G((h-217+4*c)/7)+2.1*G((h-232)/12))*abs(s)**5
 d+=sm((187-h)/92)*(12+6*cos(t))+6*gs(abs(x),h,60,68,20,52)*sm(c*3)*sm((h-40)/21)
 return stack(x,d,h)
def surface(x,h,front=True):
 r,fr,ba=np.moveaxis(trunk(h),-1,0)
 t=np.arcsin(clip(x/r,-.999,.999))
 return torpos(t if front else pi-t,h)[...,1]
def torso():
 h=A([33,34,37,41,46,53,65,79,96,113,128,142,153,163,173,182,190,198,204,209,214,220,229,238,248,254,261,271,283,297,310,320,328,333,340,350,364,399,441,476,485])[:,None]
 t=sample(pi*2,48)[None,:]-pi
 # angle loops to follow under-pectoral fold
 h=h+(.215*(abs(sin(t))*128-60))*G((h-206)/21)*sm(cos(t)*2)
 p=torpos(t,h)
 add('Torso | mantle and belly',p,'skin','Body',cap=True,density=1.02)
 for s in [-1,1]:
  x=s*(82 if s>0 else 69);h=204 if s>0 else 201
  d=surface(x,h)
  ball('Areola',(x,d+1,h),(9.1,2.8,8.7),'areola','Body',12,5,orient=[[.92,.39*s,0],[-.39*s,.92,0],[0,0,1]])
  ball('Papilla',(x+s*.9,d-2,h),(4.4,3.4,4.1),'nipple','Body',9,4)
 for x,h,r in [(-63,182,3.7),(-50,175,1.85),(57,226,2.5),(70,239,2.2),(64,253,3.6),(86,269,4.9),(92,256,1.9),(60,277,1.5),(-91,148,1.7)]:
  wart([x,surface(x,h)+.3,h],r,'Body',1)
def wart(p,r,bone,warm=0):
 ball('Amber nodule',p,(r*1.12,r*.85,r*.94),'wart',bone,n=9 if r>5 else 6,m=5 if r>6 else 3,density=1,info=warm)
# Wrist and shoulder sections. Great arc follows the arm centreline.
armprof=curve([
 [54,102,16,10,21,.21],[65,108,15,28,40,.24],[80,117,13,41,52,.33],[99,131,11,49,64,.41],
 [120,141,9,54,69,.48],[137,153,7,52,65,.52],[157,161,6,49,61,.42],[174,168,6,45,58,.32],
 [197,166,8,49,62,.37],[217,173,13,50,56,.48],[234,187,20,42,45,.53],[247,201,24,42,46,.58],
 [263,210,22,45,47,.53],[279,218,17,47,47,.48],[299,227,10,42,42,.41],[318,233,2,38,37,.31],
 [341,239,-6,35,33,.21],[365,243,-14,32,29,.16],[383,246,-19,35,30,.1],[399,249,-23,40,29,.055],[414,252,-26,41,26,.04],[427,253,-28,38,22,-.015],[436,254,-29,33,17,0],[441,255,-29,22,12,0]])
def armpos(t,h,s,off=0):
 t,h=np.broadcast_arrays(t,h)
 x,d,r,w,tilt=np.moveaxis(armprof(h),-1,0)
 q=sin(t);c=cos(t)
 ax=q*(r+off)
 # deltoid, biceps, elbow cup, adductor of thumb and knuckles
 h2=h-tilt*ax
 xx=x+ax*cos(tilt)+q*(6*G((h-126)/29)*G((c-.24)/.55)-5.2*G((h-171-13*c)/7)*G((c-.23)/.61))
 depth=d-c*(w+off)-10*gs(q,h,-.27,204,.7,40)*sm(c*4)+10*G((h-236)/17)*sm(-c)**5+3*G((h-224)/6)*sm(c*3)+2.5*G((h-167+14*q)/7)*sm(c*2)
 depth+=(-2.6*G((h-427)/7)*cos((xx-246)*.24)-4*G((h-393)/12)*G((q+.62)/.41))*sm(c*2)
 if s==1:
  # Cut back concealed flesh under the hammered plates
  m=sm((213-h)/64)*sm((xx-90)/68)
  xx-=23*m
  depth-=m*(depth-13)*.21
  h2+=m*11
 return stack(xx*s,depth,h2)
def arm(s):
 b='Arm'+ids(s)
 t=sample(pi*2,22)[None,:]-pi
 h=A([54,61,70,81,94,110,124,136,148,159,168,179,191,206,218,226,234,244,256,271,290,320,350,366,381,395,408,419,426,433,438,441])[:,None]
 add('Arm and palm'+ids(s),armpos(t,h,s),'arm',b,rev=s<0,density=1.03,cap=True,soft='hand'+ids(s))
 if s<0:
  for angle,h,r in [(.88,83,7),(1.16,89,6),(1.33,100,9),(.74,99,5),(1.22,113,5),(.55,115,7),(1.1,129,3),(.95,141,4),(.61,141,10.3),(.36,132,4.8),(.54,156,3.6),(1.09,160,5),(1.37,168,3),(1.8,92,5.7),(2.11,99,9),(2.35,106,4.7),(2.51,93,3.1),(1.96,120,3),(2.34,190,7.2),(2.38,208,3.1),(1.2,256,6.2),(.95,253,3.9),(1.37,265,5)]:
   wart(armpos(angle,h,s,-r*.29),r,b)
 else:
  for angle,h,r in [(1.1,260,5.5),(1.26,249,3.8),(.97,238,3.1),(2.1,213,4.3),(2.4,221,2)]:wart(armpos(angle,h,s,-r*.29),r,b)
 for a,h,r in [(.1,378,2.4),(.37,388,1.38),(-.92,397,1.9)]:wart(armpos(s*a,h,s),r,b)
 # digits with knuckle and nail beds
 for i,(x,d,end,dx,r) in enumerate([(223,-25,489,-14,12.1),(244,-30,507,-2,12.9),(266,-29,505,4,11.8),(286,-23,484,6,10.1)]):
  bone=['Index','Middle','Ring','Little'][i]+ids(s)
  rows=[]
  for v,k,away in [(0,.94,1),(.12,1.06,-1),(.26,.99,-1),(.4,.85,0),(.53,1.0,1),(.62,.87,3),(.78,.82,6),(.87,.85,9),(.94,.75,11),(.986,.51,12),(1,.26,12)]:
   rows.append((407+(end-407)*v,x+dx*v**1.1+(.31-.31*sm(v*5))*(253-x),d+away,r*k,r*k*1.26))
  loft(bone,rows,10,'finger',bone,s,ex=.89,soft='hand'+ids(s),info=i)
  ball('Fingernail',[(x+dx*.89)*s,d+9-r*1.019,end-11],[r*.565,2.1,7.7],'nail',bone,8,4,ex=.76)
 bone='Thumb'+ids(s)
 rows=[(382,225,-16,7,10),(388,219,-19,12,14),(396,211,-18,15,16),(405,203,-16,14,16),(415,197,-14,12.9,14),(422,193,-11,12.5,13),(429,188,-6,10,11),(434,186,-4,7,8),(436,185,-3,4,5)]
 loft(bone,rows,12,'finger',bone,s,ex=.92,soft='hand'+ids(s),info=4)
 ball('Thumbnail',[189*s,-22.5,424],[7.5,2.7,8.1],'nail',bone,8,4,orient=[[.84,.3*s,.44*s],[-.27*s,.956,-.13],[-.459*s,-.015,.886]],ex=.8)
legprof=curve([
 [376,68,8,46,51],[408,76,6,50,55],[437,84,4,54,60],[468,92,1,55,64],[490,100,-3,55,62],[508,105,-4,53,57],
 [523,109,-4,51,55],[538,111,0,48,50],[550,112,3,49,53],[567,114,8,50,55],[581,116,12,48,52],[595,117,14,43,46],
 [613,119,13,36,38],[623,120,13,35,37],[636,121,12,38,42],[648,123,9,39,44],[664,125,3,39,44],[676,127,1,32,37]])
def legpos(t,h,s,off=0):
 t,h=np.broadcast_arrays(t,h)
 x,d,r,w=np.moveaxis(legprof(h),-1,0)
 q=sin(t);c=cos(t)
 xx=x+(r+off)*q+3.2*G((h-567-12*q)/26)*q*q*q+3*G((h-638-7*q)/8)*q
 depth=d-(w+off)*c-6*G((h-518)/21)*sm(c)**4+3*G((h-544)/6)*c+3*G((h-627+5*q)/3)*sm(c*2)
 depth-=2.5*G((h-587)/53)*G(q/.21)*sm(c*3)
 return stack(s*xx,depth,h)
def leg(s):
 b='Leg'+ids(s)
 t=sample(pi*2,20)[None,:]-pi
 h=A([376,414,451,472,485,495,506,517,528,536,542,549,556,568,580,591,603,613,620,625,630,637,646,657,676])[:,None]
 add('Haunch and shin'+ids(s),legpos(t,h,s),'leg',b,cap=True,rev=s<0,soft='leg'+ids(s))
 if s==1:
  for a,h,r in [(1.78,560,3.3),(1.47,575,2.1),(.62,544,2.4),(.81,538,1.5)]:wart(legpos(a,h,s),r,b)
 b='Foot'+ids(s)
 # foot along depth axis. Rounded instep, projected heel
 rows=A([[-90,134,677,42,13],[-84,133,676,53,21],[-76,132,674,56,23],[-68,132,672,58,26],[-55,131,669,55,29],[-38,128,664,49,34],[-23,125,659,43,37],[-9,123,657,41,39],[8,123,657,40,40],[24,122,659,40,40],[40,122,665,37,34],[54,122,669,32,29],[60,122,670,24,23],[63,122,671,12,14],[64,122,672,4,6]])
 d,x,z,rx,rz=[k[:,None] for k in rows.T]
 a=sample(2*pi,18)[None,:]-pi
 p=stack(s*(x+rx*powr(sin(a),.85)),d,sat(0)+z-rz*powr(cos(a),.8))
 p[...,2]=np.minimum(p[...,2],697.5)
 p[...,2]-=1.7*cos((abs(p[...,0])-87)*.2)*G((d+67)/23)*sm(cos(a)*3)
 add('Instep'+ids(s),p,'foot',b,cap=True,rev=s>0,soft='leg'+ids(s))
 for i,(x,r,dd) in enumerate([(90,21.1,-120),(126,17.6,-113),(156,14.9,-106),(180,12.2,-97)]):
  rr=[(-.012,.06),(.004,.41),(.052,.69),(.16,.92),(.3,1),(.5,.95),(.61,.92),(.78,.98),(1,.82)]
  f,k=[q[:,None] for q in A(rr).T]
  a=sample(2*pi,10)[None,:]-pi
  rz=r*.59+8.2
  p=stack(s*(x+f*(129-x)*.14+r*k*powr(sin(a),.84)),dd+f*46,697.6-rz-1.4*f-rz*k*powr(cos(a),.78)+2*f*sm(-cos(a)*3))
  p[...,2]=np.minimum(p[...,2],697.4)
  add('Toe '+str(i+1)+ids(s),p,'toe','Toes'+ids(s),cap=True,rev=s>0,soft='leg'+ids(s),info=i)
  # Nail follows the bent surface of the toe rather than a floating disc.
  u=A([-1,-.9,-.62,0,.62,.9,1])[None,:]
  vv=A([.0,.06,.27,.59,.9,1])[:,None]
  xx=.68*u*(1-.18*(2*vv-1)**4)
  yy=.203+.669*vv-.111*u*u
  norm=sqrt(abs(xx)**(2/.84)+abs(yy)**(2/.78))
  dep=np.interp(norm,[0,.32,.69,.92,1,1.15],[0,0,.052,.16,.3,.38])
  b=sm((1-abs(u))/.15)*sm(vv/.071)*sm((1-vv)/.13)
  lift=b*1.85-.64
  p=stack(s*(x+xx*r+.14*(129-x)*dep),dd+dep*46-lift,697.45-rz*(1+yy)-1.4*dep-lift*.53)
  add('Toenail',p,'claw','Toes'+ids(s),wrap=False,rev=s>0,density=2.1)
def build():
 torso()
 for s in [-1,1]:
  arm(s);leg(s)
