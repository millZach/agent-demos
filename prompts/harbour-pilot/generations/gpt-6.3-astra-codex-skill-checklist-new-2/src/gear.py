# Working metal and leather
def brass(u,v):
 a=TAU*u
 pat=multi(81*u,60*v)
 speck=noise(143*u,121*v)
 value=.75+.171*cos(a*2-.3)+.067*sin(a*3+.4)+.15*ga(v,.18,.09)-.26*ga(v,.9,.08)+.46*ga(u,.145,.042)+.22*ga(u,.775,.044)
 return tint(V(202,153,82),value)+1.97*pat[...,None],pat+.92*speck,109+10*speck,190
gold=chart('Brass • burnished',216,195,brass,144,172,.58)
lightgold=plain('Brass • lip',(200,154,83),110,183,1.1)
patina=plain('Brass • oxide',(100,67,32),142,156,1.14)
dark=plain('Bore',(32,20,12),186)
leather=plain('Saddle leather',(72,46,33),164,0,.96)
strapedge=plain('Scuffed edges',(109,78,54),164,0,1.3)
rein=plain('Cord',(58,37,20),202)
def hide(u,v):
 a=sin(TAU*u*4+1.1*v)+.4*cos(TAU*u*7+1.33)
 f=multi(u*104,v*44)
 wear=noise(u*284,v*72)*4+1.41*f
 lum=1-.29*ga(v,.095,.024)-.29*ga(v,.89,.024)+.22*ga(v,.153,.036)+.2*ga(v,.85,.032)
 return tint(V(81,54,38),lum+.19*a)+wear[...,None]*1.43,wear*1.55
saddle=chart('Havana',548,117,hide,160,bump=1.13)
# hand-set brass storm buttons seated by local surface normal
obj('19  •  Brass buttons',tails)
for s in [-1,1]:
 for edge_x,h0 in [(57,244),(68,311),(81,391)]:
  delta=1.e-3;u0=np.interp(edge_x*s*s,abs(coatpoint(np.linspace(0,.5,300),h0,s)[:,0]),np.linspace(0,.5,300))
  p=coatpoint(u0,h0,s)
  obj("19  •  Brass buttons",tails(*p))
  U=unit(coatpoint(u0+delta,h0,s)-p)
  D=unit(coatpoint(u0,h0+.2,s)-p)
  N=unit(.72*unit(np.cross(U,D))*s+V(0,-.28,0))
  R=unit(np.cross(D,N));Q=np.array([R,D,N])
  a=TAU*np.arange(18)/18
  rows=A([p+vec(rad*cos(a),rad*sin(a),z)@Q for z,rad in [(-1.4,3.1),(.65,8.2),(1.04,9.14),(2.35,9.25),(3.45,8.5),(3.96,7.4),(3.22,6.62),(5.29,5.64),(6.38,2.82),(6.63,.055)]])
  # varying metal across the rolled lip, oxidised channel and crown
  grid(rows[:3],patina)
  def rim(u,v):
   l=.895+.173*cos(TAU*u+.8)+.15*ga(v,.78,.17)+.218*ga(u,.674,.064)-.13*ga(u,.37,.08)
   return tint(V(205,158,86),l)+multi(u*78,v*13)[...,None]*1.73
  grid(rows[2:6],chart('Button rim',155,41,rim,109,174))
  grid(rows[5:7],patina)
  def brbutton(u,v):
   c=tint(V(164,124,64),.79+.194*cos(u*TAU-.49)+.12*v+.295*ga(u,.69,.141)+.16*ga(v,.51,.24)+.38*ga(v,.496,.136)*ga(u,.752,.057))
   return c+multi(u*33,v*18)[...,None]*.85
  grid(rows[6:],chart('Crown',100,52,brbutton,123,161),ends='last')
  for d0 in [-1,1]:ball(p+V(1.34*d0,0,6.52)@Q,[.61,.68,.2],patina,5,2,orient=Q)
# duty belt and rounded square frame buckle
obj('20  •  Belt and buckle',core)
a=np.arange(28)*TAU/28+pi
p=A([vec(rx*sin(a),561.7-ry*cos(a),h+.66*sin(a*3)) for h,rx,ry in [(285.8,54,41),(284,59.2,50.4),(285,61,51.4),(287,61.5,51.4),(303.8,62,51.4),(306,61.4,51.1),(307,59,49),(304,55,43)]])
grid(p,saddle)
for j in (2,5):tube(p[j],.64,strapedge,4,[0,0,1],closed=True)
# rivet holes
for x in [18.7,34.8,42,-16]:
 y=561.7-51.4*sqrt(1-(x/61)**2)
 ball([x,y-.32,295.9],[1.16,.55,1.17],dark,6,2)
def keeper(x,drift):
 points=[]
 for f in (0,.19,.5,.83,1):
  xx=x+drift*f
  y=561.7-51.4*sqrt(1-(xx/61)**2)
  points.append([xx,y-2.2-1.25*sin(pi*f),282.8+26*f])
 tube(points,[3.78,4.1,4.15,4.2,3.6],saddle,6,[1,0,0],ratio=.68)
 for sign in [-1,1]:line(A(points)+[sign*2.9,-1.8,0],strapedge,.39,4)
keeper(-22.5,-3.2);keeper(26.2,4.1)
loop=[]
for x,h,ang in [(9.6,285.5,-pi/2),(9.6,306.3,0),(-5.65,306.3,pi/2),(-5.65,285.5,pi)]:
 for d in np.linspace(ang,ang+pi/2,4):
  loop.append([x+2.54*cos(d),507,h+2.54*sin(d)])
tube(loop,1.93,lightgold,6,[0,1,0],closed=True)
line([(-11.9,505.6,296),(-9.5,504.9,296),(-3.96,505.3,296)],gold,1.09,7)
line([(8.2,505.6,296),(11.9,504.9,296),(15.3,505.3,296)],gold,1,7)
# brass pea whistle on tarred twine
obj('21  •  Bosun whistle','Chest')
bone('Whistle',(1.8,516.8,189),(2.8,505.3,215),'Chest')
for s in [-1,1]:
 cord=A([[s*21,535,142],[s*17,528.2,156.5],[s*12.6,525.6,169],[s*8.4,522.8,180],[s*4+1.8,520.7,190],[2.5,518.4,195]])
 tube(cord,.875,rein,6,[1,0,0])
obj('21  •  Bosun whistle','Whistle')
ring([2.5,518,195],2.14,2.8,XZ,.54,lightgold,12,5)
def lathe(pt,vecd,profile,mat,n=9,cap=True):
 Z=unit(A(vecd));X=unit(np.cross([0,1,0],Z));Y=unit(np.cross(Z,X));a=np.arange(n)*TAU/n
 p=pt+A([vec(r*sin(a),-r*cos(a),o)@np.array([X,Y,Z]) for o,r in profile])
 grid(p,mat,ends=cap)
 return p
wh0=V(2.5,517,197);whd=V(.015,-.375,1)
lathe(wh0,whd,[(0,2.3),(.63,3.56),(2.9,3.86),(5.25,3.54),(7.5,3.),(18.1,2.98)],gold)
lathe(wh0,whd,[(17.3,2.84),(18,3.18),(18.8,3.14)],lightgold)
lathe(wh0,whd,[(18.81,2.16),(18.88,2.16)],dark)
grid([[[.26,511.33,202.6],[4.86,511.33,202.6]],[[.47,510.42,205.1],[4.71,510.42,205.1]]],dark,loop=False)
line([(.09,510.32,205.2),(4.92,510.32,205.2)],lightgold,.38)
# lanyard tether and the pilot's collapsible glass
bone('Glass',(37.5,513,296),(58.1,503,400),'Spine')
obj('22  •  Pilot glass','Glass')
scope0=V(44.1,508.3,313)
scoped=V(.139,-.065,1)
tube([[30,513,299],[38,512,303],[44,511,311],[46,510,323]],4.2,leather,7,ratio=.55)
lathe(scope0,scoped,[(0,6.79),(1.36,7),(3.1,6.2),(5,6.6),(29.6,6.64),(32,8.22),(66,8.44),(69,8.4),(86,8.75),(88,8.4)],gold,12)
lathe(scope0,scoped,[(27,8.6),(28,9.6),(31,9.55),(33,9.1),(66,9.08),(70,9.78),(73,9.3)],saddle,12)
for d,r,m in [(0,7.93,lightgold),(4.2,7.67,patina),(25.25,7.57,lightgold),(27,9.78,strapedge),(31,10.2,leather),(33.6,9.71,strapedge),(67,9.7,strapedge),(70,10.44,leather),(73,9.7,strapedge),(85,9.8,patina),(87.3,9.94,lightgold)]:
 lathe(scope0,scoped,[(d,r-.36),(d+.58,r),(d+1.72,r),(d+2.25,r-.49)],m,10,False)
lathe(scope0,scoped,[(88,7.69),(89.4,7.57)],plain('Lens',(34,45,41),78,112),14)
# lays of three-strand hemp and its leather carrier
bone('Hawser',(-40,516,295),(-50,502,425),'Spine')
obj('23  •  Heaving line','Hawser')
def hawser(u,v):
 t=TAU*(u*3-v*42+.08*sin(v*TAU*3))
 w=t+.13*sin(u*TAU*7+v*TAU*19)
 j=.939+.213*sin(w)-.12*ga(sin(w),-1,.3)+.056*cos(w*6)+.084*noise(u*65,v*340)
 return tint(V(177,137,90),j)+multi(u*26,v*240)[...,None],sin(w)*51+cos(w*6)*5.5+noise(u*62,v*720)*5
hemp=chart('Three-strand hemp',110,1050,hawser,196,bump=1.1)
for i in range(5):
 a=TAU*np.arange(26)/26
 z=367.4-i*4.56-(60.54-i*4.63)*cos(a)
 x=-47.95-(24.4-3.82*i)*sin(a)-.14*(z-365)+1.27*cos(a*2)-i*.45
 y=512.5-5.6*i+.8*sin(a*2.0)+.73*sin(a+.24)-.053*(z-360)+sm(-x,44,73)*10.9+sm(-x,42,56)*sm(z,355,310)*20.7
 y+=sm(-x,44,55)*sm(z,391,362)*i*1.32
 pts=vec(x,y,z)
 tube(pts,4.17+.2*sin(a*4+i),hemp,7,[0,1,0],closed=True)
# Leather bail passes over the upper bights
tube([[-39,531,301],[-39.5,519,295],[-40,503,294],[-41,486.4,301],[-42,487.4,313],[-43,511,319],[-41,524,314]],5.09,saddle,8,[1,0,0],ratio=.39)
ball([-40.35,484.32,302],[1.53,.81,1.54],gold,8,4)

