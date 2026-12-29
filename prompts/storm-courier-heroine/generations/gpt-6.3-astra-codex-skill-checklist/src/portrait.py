from studio import *
skin='ffd3b5';warm='db9373'; blush='faad90'; coffee='311b16'
H='Head'
# Measured side contour incl. small projecting nose, lips, pointed chin
profile=A([
 (47,7,-1,9,18),(52,22,-16,9,35),(60,30,-24,9,44),(72,35,-29,9,49),
 (87,37,-30,10,51),(97,37,-29.5,11,51),(102,36.5,-28,11,50),
 (107,36,-27.5,11,49),(112,35.3,-28,11,48),(116,34.5,-29.3,11,46),
 (120,33.5,-31,11,44),(123.5,32,-32,11,41),(126,31,-31.7,11,38),
 (130,29.2,-31,10,33),(133,27.8,-30.6,9,27),(135,26.5,-30.3,8,24),
 (137,25,-29,7,21),(141,21,-27.8,5,17),(145,15.6,-26.3,0,11),
 (149,9.3,-25.7,-7,4),(152,4.8,-25.1,-15,-6),(153.3,2.3,-24,-21,-19)])
def facept(row,t):
 z,rx,fore,y,back=row
 x=sin(t)*rx;c=cos(t)
 if c>0:
  d=fore+(y-fore)*(1-c)**1.22
  d-=np.interp(z,[110,115,120,123.5,126,130,133,135,137,141],[0,1,3.2,5.4,3.4,0,1.3,1,1.5,0],left=0,right=0)*max(0.,1-abs(x)/5.5)**1.7
  d-=1.1*np.exp(-((abs(x)-16)/9)**2-((z-109)/5)**2)
 else:d=y-c*(back-y)
 return A([x,d,z])
angles=np.r_[np.linspace(-pi,-pi/2,5)[:-1],np.linspace(-pi/2,pi/2,25)[:-1],np.linspace(pi/2,pi,5)]
faceverts=A([[facept(row,t)for t in angles] for row in profile])
def fy(x,z):
 j=min(len(profile)-2,max(0,np.searchsorted(profile[:,0],z)-1))
 a=ramp(profile[j,0],profile[j+1,0],z)
 q=mix(faceverts[j,16:29],faceverts[j+1,16:29],a)
 return np.interp(abs(x),q[:,0],q[:,1])
def eyelids(s):
 # iris, pupil, glints and lash designed on the illustration's portrait grid
 t=Paint(340,216,skin,(1394,309,1495,387))
 t.oval('fdf7f2',1439,355,36,25)
 t.gradient([(310,skin),(326,skin),(341,skin),(387,skin)])
 x,y=t.grid()
 t.poly('92533d',*crv([(1401,341),(1416,326),(1431,320),(1452,322)],6),*crv([(1452,322),(1432,321),(1417,328),(1401,341)],6))
 # whites
 upper=[(1403,360),(1410,348),(1426,335),(1442,330),(1458,333),(1474,345)]
 lower=[(1474,345),(1467,365),(1455,375),(1438,379),(1417,377),(1409,371),(1403,360)]
 t.poly('fffaf5',*crv(upper,10),*crv(lower,10))
 t.poly('c5bcba',*crv(upper,10), (1471,359),*crv([(1471,359),(1458,349),(1437,346),(1419,351),(1406,364)],8))
 # honey coloured iris
 t.oval('24130f',1435,355,18.4,24.7)
 t.oval('632e0d',1435,355,16.3,22.9)
 t.oval('8d410b',1435,360,15.6,18)
 t.oval('c1700e',1435,364,14.6,13.7)
 t.poly('f5a72b',(1421,363),(1429,358),(1433,365),(1440,364),(1446,359),(1449,365),(1446,372),(1437,378),(1430,377),(1424,372))
 t.oval('ffcb4f',1435,370,8.5,6.6)
 t.oval('20120c',1435,354.5,5.2,9.2)
 t.oval('fffcf4',1435-s*8,344,4.42,4.86)
 t.oval('ffde70',1435+s*9,367,1.85,2.3)
 # outer eyeliner
 black='160f12'
 t.poly(black,*crv([(1400,356),(1414,338),(1432,328),(1450,326),(1462,329),(1477,340),(1489,342)],8),
  *crv([(1489,342),(1481,346),(1474,356),(1463,368)],8),
  *crv([(1463,368),(1469,354),(1469,345),(1455,335),(1437,333),(1419,341),(1402,361)],8),(1407,350))
 t.poly(black,(1458,330),(1469,330),(1478,327),(1467,335))
 t.poly(black,(1449,329),(1461,322),(1456,330))
 t.line('885342',.8,(1421,377),(1439,379),(1455,375),(1466,365))
 for X1,Y1 in [(1446,378),(1456,374),(1462,370)]:t.poly(black,(X1-1,Y1),(X1+1,Y1-1),(X1+3,Y1+3))
 return t
def addface():
 setgroup('01   Portrait')
 tex=Paint(680,850,skin,(-40,54,40,154))
 tex.gradient([(65,'b5674c'),(80,'f6b699'),(96,skin),(121,'ffd3b5'),(148,skin),(154,'fbc6a8')])
 x,z=tex.grid();tex.tint('ff866d',.11*np.exp(-((abs(x)-22)/9)**2-((z-118)/4.1)**2)*np.clip((z-115)/2,0,1))
 for s in (-1,1):
  def path(p):return crv([(s*(x-1369)/4.15,153+(y-543)/4.15) for x,y in p],7)
  tex.poly('744231',*path([(1400,341),(1415,326),(1433,320),(1456,322)]),*path([(1456,322),(1434,321),(1415,328),(1400,341)]))
  tex.poly('192128',*path([(1395,322),(1409,308),(1432,300),(1454,299),(1470,304)]),*path([(1470,304),(1450,302),(1425,307),(1408,314),(1395,322)]))
  tex.poly('304f4f',*path([(1399,318),(1417,306),(1435,301),(1450,300)]),*path([(1450,300),(1430,304),(1415,309),(1399,318)]))
 tex.poly('d89072',*crv([(0,121.2),(-.35,119),(.1,115.2),(1.5,116.5),(1.85,118.6)],6))
 tex.poly('3d1b13',(-.73,127.1),(-1.56,125.3),(-1.2,123.5),(-.78,122.9))
 tex.poly('d59476',*crv([(-1.8,138.6),(0,139.45),(2,138.6)],6))
 tex.oval('fff4dd',.1,136.65,.7,.21)
 rows=faceverts[:,:-1]
 uv=[[tex.UV(x,z if t<pi/2 and t>-pi/2 else 80)for (x,y,z),t in zip(row,angles)]for row in faceverts]
 # planar map on entire face, solid behind ears
 uv=[[tex.UV(x,max(z,55) if abs(t)<=pi/2 else max(z,55))for (x,y,z),t in zip(row,angles)]for row in faceverts]
 grid(rows,tex,H,uv,edge=.73,edgecolor='291b1a')

 for s,side in [(1,'.L'),(-1,'.R')]:
  eye=eyelids(s)
  us=[1396,1404,1410,1416,1425,1435,1444,1453,1461,1469,1476,1483,1494]
  vs=[322.2,330,339,348,359,370,379,384.5]
  def project(u,v,close=0):
   x=(u-1369)/4.15
   z=153+(v-543)/4.15
   z=mix(z,110.15-1.55*((x-16)/9)**2+.011*(v-355),close)
   return A([s*x,fy(x,z)-.48-.75*max(0,1-((x-16)/10)**2)*(1-close),z])
  rows=[[project(u,v)for u in us]for v in vs];uv=[[eye.UV(u,v)for u in us]for v in vs]
  def keys(p,i):
   u,v=us[i%len(us)],vs[i//len(us)]
   return {'Blink'+side:project(u,v,1),**{'Look'+nm:project(u+s*dx*min(1,ramp(1404,1418,u),ramp(1471,1453,u)),v+dy*min(1,ramp(335,347,v),ramp(379,367,v)))for nm,dx,dy in [('Left',5,0),('Right',-5,0),('Up',0,-4),('Down',0,4)]}}
  grid(rows,eye,H,uv,closed=False,caps=False,edge=0,flip=s<0,key=keys)
  # upper lash line remains on blink
  def lash(x,a,k): 
   z=mix(np.interp(x,[8,11,14,17,20,23,25,28],[107.5,104.8,102.9,102,101.9,102.9,104.2,104.6]),110.2-.019*(x-16)**2,k)+a*max(.073,min(1,(x-8)*.6,(28-x)*.8))
   return A([s*x,fy(x,z)-mix(1.35,.88,k),z])
  xs=[8,11,14,17,20,23,25,28]
  grid([[lash(x,a,0)for x in xs]for a in [-.28,.42]],'1c1011',H,closed=False,caps=False,edge=0,flip=s<0,key=lambda p,i:{'Blink'+side:lash(xs[i%8],[-.56,.45][i//8],1)})
 # lip morph on faceted surface
 mouth=Paint(120,88,'271316');mouth.oval('cc6461',.5,.98,.57,.34);mouth.poly('fff3e7',(0,0),(1,0),(.94,.16),(.58,.21),(.36,.21),(.07,.17))
 mouth.line('1b1114',4,(0,.0),(1,.0))
 mouth.line('33191a',4,(0,.99),(1,.99))
 def lip(x,t,open=0):
  r=(x/8.7);h=sqrt(max(.004,1-r*r))
  z=135.15-1.74*r*r+(t-.5)*(.15+.63*abs(r)**.57)+open*h*(-1.1+5*t)
  return A([x,fy(x,z)-.62,z])
 xs=np.linspace(-8.7,8.7,17)
 grid([[lip(x,t)for x in xs]for t in range(2)],mouth,H,closed=False,caps=False,edge=0,uv=[[[i/16,t]for i in range(17)]for t in [.0,1]],key=lambda p,i:{'MouthOpen':lip(p[0],i//17,1)})
 # corner accents
 for s in [1,-1]:
  line([lip(x*s,.4) for x in [7.55,8.2,8.65]],.27,'271412',H,5)
  # pinna folded rim
  outline=[(29,113),(32,108),(36.6,106.6),(39,110),(38.4,115),(35,120.5),(31,124),(28,124),(27.5,120)]
  rings=[]
  for k,d in [(.18,20),(.85,18.4),(1,14),(.83,11.7),(.6,12.3),(.32,15)]:
   rings.append([[s*(36+k*(x-33)),d-3+1.03*k*(x-33),115.5+k*(z-115.5)]for x,z in outline])
  ear=Paint(36,110,skin);ear.gradient([(0,warm),(.35,skin),(.71,skin),(.79,'673827'),(.81,warm),(.98,'a6553c')])
  grid(rings,ear,H,uv=[[[i/9,j/5]for i in range(10)]for j in range(6)],flip=s<0,edge=.57,edgecolor='472321')
  line([(s*33,10,120),(s*37,11,116),(s*35,10.5,112)],.73,'f9ba98',H,6,edge=.21,sub=2)
 # neck
 neck=Paint(154,100,skin)
 neck.poly('d28a6a',(0,0),(1,0),(1,.49),(.75,.41),(.5,.647),(.25,.41),(0,.49))
 lathe([(127,17,18,4),(144,15.7,17,3),(154,15.6,16,3),(165,16,16,3),(179,17,17,3)],neck,lambda p,i:wf(p[2],(136,H),(153,'Neck'),(173,'Chest')),n=14,edge=.41)
