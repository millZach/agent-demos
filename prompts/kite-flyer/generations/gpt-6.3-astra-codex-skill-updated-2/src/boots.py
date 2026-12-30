from kit import *
from lower import sides
def build():
 leather=Tile('Midnight teal',432,312,'304044',(0,640,160,740))
 leather.grad([(0,'19282b'),(.28,'304043'),(.33,'1b292b'),(.38,'28393c'),(.61,'314245'),(.9,'344447'),(1,'172529')])
 for s in [-1,1]:
  def p(X):return path(X)*[s,1]+[80,0]
  leather.poly('1b262a',p('30 681 50 687 33 690 39 693 23 690'))
  leather.poly('28393b',p('0 685 16 683 29 670 25 701 21 709 12 726 0 727'))
  leather.slash('121b1f',p('0 692 17 698 24 708 29 736'),[1.4,1.2,1,.82])
  leather.slash('45575a',p('0 694 16 700 23 711 28 735'),[0,1.3,.6])
  leather.slash('131d21',p('0 681 8 681 17 678 29 672'),[.4,2.9,.2])
  leather.line('131b20',1.05,p('57 640 58 676 51 696 48 705 56 716 61 732'),True)
  leather.line('405357',.5,p('56 640 57 676 50 696 47 705 54 716 60 731'),True)
  leather.slash('162225',p('0 646 0 684 0 694'),[1,1.7,.3])
  leather.poly('203034',p('63 642 80 642 80 728 62 715 56 708'))
  leather.slash('152126',p('0 731 43 733 78 731'),[0,7,3])
 # curved double-stitched toe with one drawn highlight
 for i in (0,160):
  leather.dot('334447',i,725,22.4,12.2)
  leather.dot('46595b',i,720,11,1.7)
  leather.line('172529',.85,[(i-24,735),(i-19,721),(i-9,715.3),(i,714.3),(i+9,715.3),(i+19,721),(i+24,735)],True)
  leather.line('435255',.6,[(i-22.8,735),(i-18.3,722),(i-9,716.6),(i,715.3),(i+9,716.6),(i+18.3,722),(i+22.8,735)],True)
 sole=Tile('Vulcanised rubber',468,60,'413f40')
 sole.grad([(0,'19191c'),(.095,'5f5959'),(.25,'434141'),(.83,'393739'),(.91,'1b191a'),(1,'241f22')])
 for k in [8,36,63,92,123,142,199,224,247,274,308,351,379,397,431,454]:
  sole.poly('19181a',[(k-3,60),(k,39),(k+3,38),(k+4,60)])
 for s,side in sides:
  m=Mesh('13  •  Trail boot '+side,'Foot.'+side)
  # local x is lateral, y runs from toe to heel
  ang=radians(16)
  X=A(s*cos(ang),sin(ang),0);Y=A(-s*sin(ang),cos(ang),0);Z=A(0,0,1);O=A(s*95,12,0)
  def pt(x,y,z):return O+x*X+y*Y+z*Z
  def wt0(y,z):
   if z<670:return wt('Shin.'+side,'Foot.'+side,smooth(631,684,z))
   return wt('Foot.'+side,'Toe.'+side,smooth(-37,-63,y))
  def v(x,y,z):return m.v(pt(x,y,z),wt0(y,z))
  n=18
  # shaft, vamp and forepart flow together over the instep
  last=[(646,17.6,-22,22,.92),(655,19,-22.5,22,.9),(666,18.6,-23.8,21,.87),(678,18,-25,20,.85),(684,19.2,-27,21,.91),(691,18.4,-30,21,.93),(698,19,-37,21.5,.87),(705,20.6,-47,23,.80),(711,21.6,-59,24,.8),(714,22,-73,24.5,.73),(716,22.6,-82,24.5,.71),(721,23,-86,24.5,.68),(727,23.3,-87,24,.68),(737,23,-87.5,23,.68)]
  g=[];uv=[]
  for j,(z,w,f,b,p) in enumerate(last):
   r=[];ur=[]
   for i in range(n):
    a=i*tau/n;d=cos(a);q=sin(a);x=signpow(q,p)*w;y=lerp(f,b,.5-.5*signpow(d,p))
    if z>698:
     x*=1-.14*smooth(-48,18,y)
    zz=z+smooth(700,731,z)*(-3.5*smooth(-48,6,y)-1.6*smooth(-65,-85,y))
    r.append(v(x,y,zz));ur.append((i/n,(zz-640)/100))
   g.append(r);uv.append(ur)
  m.grid(g,leather,.66,True,s<0,uv=lambda i,j:(i/n,uv[j][i%n][1]),cap=('192528','161d22'))
  # padded cuff
  G=[]
  for j,(z,w,d) in enumerate([(646,17.5,21.5),(646.6,20,23),(649,21,24.5),(663.5,20.5,24.2),(665,19,23)]):
   G.append([v(w*signpow(sin(tau*i/16),.84),-d*signpow(cos(tau*i/16),.84),z+cos(i*pi/8)*1.45) for i in range(16)])
  m.grid(G,lambda i,j:['1a2528','3f5155','2b3b40','101b1e'][j],.61,True,s<0)
  # tailored tongue
  tongue=[(641,-21,9),(643,-23,11),(652,-24.5,11.5),(661,-25,11.6),(672,-25.8,12),(682,-27.8,12),(690,-32,12),(698,-39,12.5),(705,-49,13),(711,-60,13),(714,-67,12)]
  g=[]
  for j,(z,y,w) in enumerate(tongue):
   g.append([v(x*w,y+abs(x)**2*(3.9 if z<=690 else 5.5),z) for x in [-1,-.82,0,.82,1]])
  m.grid(g,lambda i,j:'334347' if j<2 else '192427' if i in (0,3) else '3b3026',.54,False,s<0)
  # ordered stations round outsole from front, through arch to heel
  half=[(0,-89),(14,-88),(20,-85),(23.7,-79),(24.8,-68),(24.2,-44),(21.8,-30),(19.7,-16),(19.5,-11),(20,-6),(21,13),(20,21),(15.2,26),(0,27)]
  q=half+[(-x,y) for x,y in half[-2:0:-1]]
  G=[]
  for j,(off,k) in enumerate([(0,.956),(1,1),(3,1),(12,1),(14,.98)]):
   r=[]
   for x,y in q:
    arch=5.75*smooth(-48,-8,y)*(1-smooth(-12,-5,y));heel=4.2*smooth(-48,-5,y)
    z=735.9+off-heel+smooth(3,14,off)*(-arch+heel*.93)-2.6*smooth(-72,-90,y)
    r.append(v(x*k,(y+31)*k-31,z))
   G.append(r)
  m.grid(G,sole,.67,True,s<0,cap=(None,None),uv=lambda i,j:(i/len(q),[0,.11,.28,.85,1][j]))
  r=G[0]
  for i in range(len(half)-1):
   f0=[r[i],r[i+1],r[-(i+1)],r[-i]]
   m.f(list(dict.fromkeys(f0)),'151b20',flip=s>0)
  r=G[-1]
  for i in range(len(half)-1):
   f0=[r[i],r[i+1],r[-(i+1)],r[-i]]
   m.f(list(dict.fromkeys(f0)),'242124',flip=s<0)
  # cross lacing with real round cord
  def lace(data,width=1.7):
   P=[pt(*a) for a in data]
   tube(m,P,width,'e86c16',5,.47,b=lambda x,y,z:wt0((A(x,y,z)-O)@Y,z),ref=(0,-1,-1))
  pairs=[(654,-26,9.6),(667,-26,10.9),(681,-28.3,10.7),(692,-34.4,11.3),(702,-45.7,11.6),(708,-56,11.2),(713,-66,10.7)]
  for j,(z,y,w) in enumerate(pairs):
   for lr in [-1,1]:
    h=pt(lr*w,y+3.6,z)
    tube(m,[h+Y*2,h-Y*1.7],[2.9,2.7],'634226',6,b=wt0(y,z),ref=Z,cap=(None,'af6625'))
    if j+1<len(pairs):
     z2,y2,w2=pairs[j+1]
     lace([(lr*w,y+2.3,z),(.57*lr*w,lerp(y,y2,.21)-1,z+.23*(z2-z)),(0,lerp(y,y2,.5)-2.65-lr*1.18,(z+z2)*.5-lr*.44),(-lr*w2,y2+2.2,z2)],1.36)
  lace([(-10,-63,713),(-6,-68,713),(6,-68,713),(10,-63,713)],1.48)
  for lr in [-1,1]:
   lace([(0,-28,654),(lr*5,-31,653),(lr*11,-27,651),(lr*13,-26,654),(lr*7,-28,655),(0,-29,655)],1.37)
   lace([(lr*1.8,-30,655),(lr*4,-31,661),(lr*9,-29,666)],1.45)
  lace([(0,-30,651),(0,-31,655),(0,-30,658)],[2.6,3.7,2.72])
