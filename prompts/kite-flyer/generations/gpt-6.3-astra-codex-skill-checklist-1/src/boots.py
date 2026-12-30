B=Part('09   Trail boots')
hide=Art('hide',776,520,'2b3c3c',[-180,639,180,742]).bg('1a272b',(.32,'304145'),(.53,'2d3d41'),(.78,'364948'),'253438')
hide.path('M-180 670 L-104 662 -70 668 -109 671 -99 682 -120 676 -144 683 -134 678 -180 690Z M180 670 L104 662 70 668 109 671 99 682 120 676 144 683 134 678 180 690Z','192528')
hide.path('M-180 683 L-157 685 -115 691 -91 682 -120 686 -156 680Z M180 683 L157 685 115 691 91 682 120 686 156 680Z','151f22')
hide.path('M-60 646 L60 646 49 673 36 692 27 710 13 717 -13 717 -27 710 -36 692 -49 673Z','172327')
hide.path('M-38 641 L38 641 34 671 25 692 16 712 -16 712 -25 692 -34 671Z','2c4041')
for s in [-1,1]:
 hide.c.save();hide.c.scale(s,1)
 hide.line('M180 692 C126 691 115 706 110 731','142122',3)
 hide.line('M180 695 C126 695 116 709 116 732','435252',.78)
 hide.line('M180 689 C123 685 107 714 104 730','1c292c',.88)
 hide.line('M64 651 L61 669 45 683 33 698 26 716','132023',2)
 hide.line('M65 651 L64 669 49 683 36 698 28 715','465453',.65)
 hide.path('M56 711 L99 699 85 702 76 706 42 710Z M56 677 L71 686 86 685 66 690 54 695Z','1a2727')
 hide.line([177,670,177,682],'182425',1.21)
 hide.c.restore()
hide.path('M-62 741 C-41 703 41 703 62 741Z','314447','132025',1.5)
hide.path('M-27 725 C-28 719 7 717 18 721 L13 724 4 725Z','536465')
hide.line('M-55 732 C-34 702 31 701 55 732','1a2929',.88)
strap=Art('ankle',320,140,'293d3e').bg('182426',(.1,'385054'),(.22,'304448'),(.77,'253738'),'172426')
strap.line([0,.15,1,.15],'47605e',.021)
strap.line([0,.88,1,.88],'121921',.031)
rubber=Art('tread',826,192,'383638',[-180,0,180,1]).bg('111417',(.15,'1e1d20'),(.22,'534d4a'),(.28,'413e40'),(.74,'343336'),'1a191b')
for i in [-168,-145,-114,-69,-52,-30,-10,10,30,52,69,114,145,168]:
 rubber.path([i-2,1,i-1,.66,i,.63,i+1,.69,i+2,1],'18171a')
 rubber.line([i+2,.73,i+3,1],'555052',.48)
lace=Art('lace',164,92,'ef751f',[0,0,1,1]).bg('522319','df5d11','ff943a',line=(0,0,1,0))
@both
def boot(s,sf):
 foot='foot'+sf;shin='shin'+sf;toe='toe'+sf
 def rot(x,y,h):
  return V((s*(95+x*.906-y*.375),x*.375+y*.906,h))
 prof=[(644,18,-24,22,.84),(648,19,-24,23,.77),(657,18.5,-25,24,.78),(667,18.9,-26,24,.84),(676,18.4,-27,25,.81),(683,19,-29,25.6,.77),(688,19.4,-32,25.9,.79),(694,19.7,-36,27,.8),(702,20.4,-42,29,.77),(708,21.3,-51,30,.75),(713,22.1,-62,31.1,.72),(717,22.8,-73,31.8,.71),(723,23.1,-78,32,.64),(730,23.8,-79,32,.65),(737,23,-78,31,.72)]
 def bootw(p):
  z=p.z
  if z<707:return seq(z,[(647,shin),(660,blend(shin,foot,.21)),(683,blend(shin,foot,.61)),(704,foot)])
  return blend(foot,toe,smooth((-p.y-34)/23)*smooth((z-708)/12))
 def section(z,rx,f,b,powr,a):
  d=(f+b)*.5-(b-f)*.5*sp(cos(a),powr)
  r=rx*sp(sin(a),powr)*(1-.12*smooth((d+42)/39))
  return rot(r,d,z-max(0,cos(a))**.8*1.15-smooth((z-710)/13)*smooth((d+26)/35)*8)
 n=20
 def roundboot(pf,tex,thick,cap,warp=None):
  arr=[]
  for j,row in enumerate(pf):
   vec=[]
   for i in range(n):
    a=(i/n-.5)*pi*2
    q=section(*row,a)
    vec.append(warp(q,a,j) if warp else q)
   arr.append(vec)
  return closedgrid(B,arr,lambda p,i,j:bootw(p),tex,thick,lambda i,j:(i/n,(pf[j][0]-pf[0][0])/(pf[-1][0]-pf[0][0])),flip=s<0,caps=cap)
 main=roundboot(prof,'hide',.54,('1b2827',False))
 roundboot([(648,21.5,-25,25,.79),(650,22.5,-26,26,.76),(664,22.4,-26,26,.78),(668,20,-24,24,.79)],'ankle',.56,('243535','172122'))
 # reinforced tongue
 tongue=[]
 for z,rx,y in [(640,9,-25),(642,12,-26),(651,12.5,-28),(664,12.8,-28),(678,13,-29),(689,13.8,-34),(699,14.25,-41),(707,14.8,-53),(711,14,-61)]:
  row=[]
  for u in [-1,-.71,0,.71,1]:
   pt=rot(u*rx,y+3.5*u*u,z+1.55*u*u)
   row.append(B.v(pt,bootw(pt),.46))
  tongue.append(row)
 B.patch(tongue,'2c3d41',flip=s<0)
 for j in [-1,0]:
  ids=[r[j] for r in tongue];lower=[B.v(B.pts[i]+V((0,4,0)),B.W[i]) for i in ids]
  B.patch([ids,lower],'111e1e',flip=(j<0)^(s<0))
 B.patch([tongue[0],[B.v(B.pts[i]+V((0,5,0)),B.W[i]) for i in tongue[0]]],'1a2423',flip=s>0)
 # high welt with a notched instep and a distinct squared heel
 contour=[(0,-79,749.6),(11,-78.4,750.1),(19,-74.5,751.35),(23.1,-66,752),(24.9,-55,752),(24.6,-42,752),(23.8,-34,751.8),(22,-26,749.6),(20.8,-20,747.1),(19.65,-11,745.1),(19.5,-7,745.1),(19.7,-6.2,751),(20,-4.6,752),(21.7,12,752),(20.9,25,752),(17,31,752),(8.7,33,752),(0,33.5,752)]
 shape=[(-x,y,z) for x,y,z in contour[:0:-1]]+contour[:-1]
 sole=[]
 for j in range(4):
  row=[]
  for k,(x,y,h) in enumerate(shape):
   top=736.1-7.7*smooth((y+41)/34)-2*smooth((-y-62)/17)
   z=[top,top+2.5,h-1.2,h][j]
   p=rot(x*[.943,1,1,.975][j],y-(y+26)*[.026,0,0,.012][j],z)
   row.append(B.v(p,bootw(p),.6))
  sole.append(row)
 B.patch(sole,'tread',lambda i,j:(i/len(shape),[0,.27,.85,1][j]),True,s<0)
 B.face(sole[0],'1b2022',flip=s<0)
 for i in range(17,34):
  j=i+1;k=(34-j)%34;l=34-i
  ix=list(dict.fromkeys([i,j%34,k,l]))
  B.face([sole[-1][k] for k in ix],'222123',flip=s>0)
 # double-crossed orange laces
 lt=[(653,-29,9.6),(664,-30.5,10.2),(675,-31.4,10.4),(686,-34.8,10.8),(696,-40.9,11.7),(704,-49.3,12),(709,-59,12)]
 for i,(z,y,wd) in enumerate(lt[:-1]):
  for sign in [-1,1]:
   zz,yy,ww=lt[i+1]
   pts=[rot(wd*sign,y+2.5,z+1.4+sign*.62*sin(1.15*i)),rot((wd-ww)*sign*.5,.5*(y+yy)-1.6-sign*.82,(z+zz)*.5+.75*sin(i*1.9+sign*2.6)),rot(-ww*sign,yy+2.5,zz+1.4-sign*.62*sin(1.15*(i+1)))]
   tube(B,pts,1.66,lambda p,i,j:bootw(p),'lace',5,.25,axis=(0,-1,0),caps=(True,True))
   tube(B,[rot(wd*sign,y+2.7,z+1.4+sign*.62*sin(i*1.15)),rot(wd*sign,y+4.6,z+1.4+sign*.62*sin(i*1.15))],2.25,lambda p,i,j:bootw(p),'935335',6,0,caps=('c16724',False))
 for d in [-1,1]:
  tube(B,[rot(0,-31.8,653),rot(d*5,-31,652.4),rot(d*13,-28,650+d*.64)], [2.3,2.15,1.74],shin,'e77222',6,.37)
  tube(B,[rot(0,-30,653),rot(d*4.4,-34,658+d),rot(d*9.2,-35,663.2+d*1.4)],[1.89,1.86,1.47],shin,'ee661b',5,.28)
 sphere(B,rot(0,-32,653),(3.57,2.34,3.57),shin,'fb8625',8,4,.33)
