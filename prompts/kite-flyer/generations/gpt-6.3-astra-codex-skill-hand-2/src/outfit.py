from core import *
orange='da6a31';brown='813316'
shoulder=A([77,2,151]);elbow=A([104,9.5,220]);wrist=A([151,-4,309]);hip=A([33,1,329]);knee=A([62,-1,485]);ankle=A([94,6,706])
def upper(p):
 z=p[2];return wby(z,(187,'Chest'),(231,('Chest','Spine',.7)),(251,'Spine'),(285,'Hips'))
def jackw(p):
 if p[2]>197 or abs(p[0])<40:return upper(p)
 fac=ease((abs(p[0])-38)/46)*(1-ease((p[2]-148)/46))
 return combine('Chest','Clavicle.L' if p[0]>0 else 'Clavicle.R',fac*.79)
def shirt():
 m=body;mk=m.mark()
 rows=[(0,-.2,120.2,24,25.7),(0,-.6,125.2,25,27.7),(0,-2,134,32,30.5),(0,-2.5,152,59.5,38.8),(0,-3.5,178,66,42.5),(0,-4,200,62,42.3),(0,-4,228,55,39),(0,-2,255,50.3,37.8),(0,-1.2,272,50.8,38.8),(0,-.6,276,49.6,37.8),(0,-1,280.2,54.1,39.6),(0,-1,283.8,52.4,39),(0,0,289,49.5,35.6),(0,0,297,49,35)]
 def shape(p,a,j):
  p[2]+=max(0,cos(a))**3*max(0,10-j*2.2) + (1.7*sin(a*4+.5) if j in [9,10,11] else 0);return p
 rings(m,rows,upper,'tee',24,start=-.5,func=shape,vs=[0,.054,.11,.196,.35,.48,.59,.72,.815,.85,.88,.905,.956,1],caps=['27191e','211921'])
 m.hull(mk,.81)
 # crew neck piping
 path=[]
 for i in range(25):
  u=i*2*pi/24;path.append([23.98*sin(u),-.2-25.75*cos(u),120.2+10*max(0,cos(u))**3,.43])
 m.tube(path,'Chest','281a21',5,caps=False)
def jacket():
 m=body;mk=m.mark();o=out.mark()
 # full unbroken back, tailored to the open placket
 pr=[(117,30,29,1,17,8),(120.3,38,31.5,1.1,16.7,9),(126.2,56,35.3,0,15,9.8),(134.1,79,39,-.9,14.5,7),(146,79,43,-1,16,2),(163,72.8,46.6,-1.65,17.25,0),(180.3,67,48.1,-2.5,17.5,0),(203,62.7,47,-2.7,17.85,0),(229,58.7,44.6,-2.5,18.3,0),(250.7,61.8,44.9,-1.5,18.9,.64),(253.9,62.4,45,-1.7,19,.72),(265.7,63,45.5,-1.7,19.35,1.1),(267.4,62.8,45.1,-1.55,19.5,1.35)]
 us=A([0,.038,.099,.163,.224,.285,.343,.394,.446,.501,.563,.63,.694,.758,.821,.882,.944,1.])
 vs=[0,.023,.06,.113,.193,.296,.421,.563,.75,.897,.918,.989,1]
 def panel(z,rx,ry,yc,gap,drop,u,depth=0):
  a0=math.asin(gap/rx)
  a=a0+(pi-a0)*u
  x=sin(a)*(rx-depth);y=yc-cos(a)*(ry-depth)
  if z<125:y+=1.26*max(0,cos(a))
  if z<=146 and u<.285:
   # preshrink the seam allowance as the cloth turns onto the shoulders
   x=mix(x,gap+u*(147 if z>=120 else 119),ease((.227-u)/.143)) if u>.001 else x
   x=min(x,rx*.99)
   y-=1.75*ease((.265-u)/.15)*ease((z-118)/9)
  zz=z+drop*max(0,cos(a)/cos(a0))**3
  zz+=1.6*max(0,-cos(a))**1.5*ease((z-202)/60)
  if z<164:zz-=2.1*max(0,-cos(a))**3
  return A([x,y,zz])
 # mirror UV about the centre seam
 signed=np.r_[us-1,1-us[-2::-1]]
 def pp(row,s,off):
  return panel(*row,1-abs(s),off)*([-1,1,1] if s>0 else [1,1,1])
 # go from front on +X to rear to -X
 faces=[]
 for row in pr:faces.append([m.v(pp(row,s,0),jackw) for s in signed])
 joins(m,faces,'canvas',vs,1-abs(signed),False)
 # cavity return around collar, down both plackets and inside hem
 border=faces[0][:]+[f[-1] for f in faces[1:]]+faces[-1][-2::-1]+[f[0] for f in faces[-2:0:-1]]
 pts=[m.p[i] for i in border]
 def inward(p):
  d=unit([p[0],p[1]+1.4,0]);return d
 bb=[m.v(p-inward(p)*2.35,jackw) for p in pts]
 m.bridge(border,bb,'883415',flip=True)
 for i in [0,-1]:
  row=[m.v(m.p[f[i]]-inward(m.p[f[i]])*2.36,jackw) for f in faces]
  row2=[m.v(m.p[f[i]]-inward(m.p[f[i]])*6.7+np.sign(m.p[f[i]][0])*X*8,jackw) for f in faces]
  m.bridge(row,row2,'74290e',close=False,flip=(i==-1))
 m.hull(mk,.94,'271416')
 # cuffed collar — double wall, dark interior
 mk=m.mark()
 rows=[]
 for z,rx,ry,sz,gap in [(104.4,31,35.7,13.3,16.5),(106,31.1,36.1,13.6,16.7),(115.4,31.5,37.4,13,17.25),(119.1,33.2,39.9,16.6,17.45)]:
  row=[]
  for ss in signed:
   a0=math.asin(gap/rx);a=pi+(pi-a0)*ss
   x=rx*sin(a);y=.6-(min(ry,30)+max(0,ry-30)*max(0,cos(a)/cos(a0))**1.3)*cos(a)
   zz=z+sz*((1+cos(a))/(1+cos(a0)))**1.75
   row.append(m.v([x,y,zz],'Chest'))
  rows.append(row)
 joins(m,rows,'mandarin',[0,.089,.61,1],1-abs(signed),False)
 inn=[[m.v(m.p[i]-inward(m.p[i])*2.45,'Chest') for i in row] for row in [rows[0],rows[-1]]]
 m.bridge(rows[0],inn[0],'e37937',close=False,flip=True)
 m.bridge(inn[0],inn[-1],'823314',close=False,flip=True)
 m.bridge(rows[-1],inn[-1],'7f2e12',close=False)
 for i in [0,-1]:
  m.face([rows[0][i],rows[1][i],rows[2][i],rows[3][i],inn[1][i],inn[0][i]],'883617',flip=(i==-1))
 m.hull(mk,.63)
 # lapel welts
 mk=m.mark();o=out.mark()
 m.tube([(*m.p[f[0]],.37) for f in faces[2:]],upper,'391a12',6)
 m.tube([(*m.p[f[0]],.37) for f in rows],'Chest','3b1911',5)
 m.mirror(mk)
 # tension crease on the rear panel, explicitly following curvature
 pa=[]
 
 for s0,w0 in [(0,.035),(.24,6.3),(.57,10.4),(.86,13.5),(1,.05)]:
  z=212+39*s0;x=-24+39*s0
  rx=np.interp(z,[203,229,251],[62.7,58.7,61.8]);ry=np.interp(z,[203,229,251],[47,44.6,44.9])
  y=np.interp(z,[203,229,251],[-2.7,-2.5,-1.5])+ry*sqrt(1-(x/rx)**2)
  pa.append([x,y,z,w0])
 m.stroke(pa,upper,'8b3213',Y,2,.81)
def sleeve():
 m=body;mk=m.mark();o=out.mark()
 # rolled at elbow
 def sw(p):
  z=p[2];a=(p-shoulder)@unit(elbow-shoulder)
  return wby(a,(-19,'Clavicle.L'),(3,('Clavicle.L','UpperArm.L',.7)),(25,'UpperArm.L'),(55,'UpperArm.L'),(73,('UpperArm.L','Forearm.L',.45)),(88,'Forearm.L'))
 # stations of gathered sleeve
 rows=[(64,1.8,141.4,16.8,23.2,20),(70.7,2,147.7,17.7,27.2,22),(76.3,3,159,21.37,29.4,25),(84,4,169,21.4,29.5,26),(90.4,5.4,175,20.2,27.4,24),(94,6,181.3,21.9,28.5,24),(95.5,7,188.6,21,27.1,20),(99.3,7.4,197.5,24,28.3,23),(100.8,8,202.5,24.8,28.5,24),(102,9,208,23.5,27.6,26),(103.6,9,212.9,21.6,25.4,26),(105,9,218.4,22.4,23.5,26),(106.9,9,222,19,21.3,26)]
 def getrow(a,row,j):
  x,y,z,r,d,al=row
  p=A([x,y,z])+r*sin(a)*A([cos(rad(al)),0,-sin(rad(al))])-d*cos(a)*Y
  if j<3:p[2]-=3.02*(1-j/3)*max(0,sin(a))
  if j<2:p[2]+=1.39*(1-j*.5)*max(0,sin(a))
  if j in [5,6,7,9,10,11]:p[2]+=sin(3*a+j*1.5)*1.57
  return p
 def section(rows,tex,vs,func):
  n=20 if tex=='cuff' else 16;rr=[]
  for j,row in enumerate(rows):rr.append([m.v(func(i*2*pi/n-pi/2,row,j),sw) for i in range(n)])
  joins(m,rr,tex,vs,caps=[orange,brown]);return rr
 rr=section(rows,'sleeve',[0,.039,.192,.325,.421,.493,.548,.666,.759,.83,.884,.941,1],getrow)
 m.hull(mk,.99,'28100c')
 # top-stitched armscye, fitted to both panels
 from mathutils.bvhtree import BVHTree
 tree=BVHTree.FromPolygons(m.p,m.f)
 for sign in [-1,1]:
  seams=[]
  for z,x in [(134.3,78.9),(135,78.75),(137.2,77.7),(140,76.35),(145,74.3),(151,71.95),(157,69.38),(163,66.9),(167.5,65.6),(172.2,64.8),(179,63.7)]:
   hit=tree.ray_cast([x,sign*95,z],[0,-sign,0])
   if hit[0] is not None:
    p=A(hit[0]);seams.append(p)
  for delta,c,width in [(0,'6c200d',.84),(-.93,'f48b46',1.02)]:
   path=[]
   for i,p in enumerate(seams):
    k=i/(len(seams)-1)
    path.append([p[0]+delta,p[1]+sign*.56,p[2],max(.05,width*min(1,4*(1-k)))])
   m.stroke(path,lambda p:combine(jackw(p),sw(p),.39),c,Y*sign,1,.67 if delta else .6)
 m.mirror(mk);out.mirror(o)
 mk=m.mark();o=out.mark()
 # double turned cuff
 rows=[(104.5,8.7,214.4,23.2,24.5,27),(105.5,8.55,215.8,25.9,26.4,27),(108,8,220,26.7,27.1,27),(109.6,7.5,224.8,26,26.2,27),(111.5,7,228.2,26.4,26.7,28),(113,6.65,232.6,26.4,26.4,28),(113.5,6.5,234.8,25.3,25.3,28),(113.6,6.4,235.5,22.6,22.6,28),(112.8,6.5,233.7,18.6,18.6,28)]
 rr=section(rows,'cuff',[0,.058,.25,.476,.658,.79,.89,.952,1],lambda a,row,j:getrow(a,row,0 if False else 4)+Z*sin(3*a+j*.32)*.82)
 m.hull(mk,1.03,'2c1511');m.mirror(mk);out.mirror(o)
def bare():
 m=limbs;mk=m.mark();o=out.mark()
 unitv=unit(wrist-elbow);finger=unit([.398,-.12,.92])
 # build in right-handed Blender axes then transform to design units
 trans=A([1,1,-1])
 hand=hands.build('L',wrist*trans,finger*trans,A([.03,-1,0])*trans,86.8,shape=.32,finger_length=1.015,finger_width=.975)
 p=hand['verts']*trans
 for i,v in enumerate(p):
  w={k+'.L':u[i] for k,u in hand['weights'].items() if u[i]>1e-5}
  m.v(v,w)
 for ids,uvs in zip(hand['faces'],hand['uv']):m.face(ids.tolist(),'palm',[(u,1-v) for u,v in uvs],True)
 for k,(a,b,z) in hand['bones'].items():
  if k[-1].isdigit():
   par='Hand' if k[-1]=='1' else k[:-1]+str(int(k[-1])-1)
   pair(k+'.L',a*trans,b*trans,par+'.L',z*trans)
 pair('Clavicle.L',[9,1,133],shoulder,'Chest')
 pair('UpperArm.L',shoulder,elbow,'Clavicle.L')
 pair('Forearm.L',elbow,wrist,'UpperArm.L')
 pair('Hand.L',wrist,wrist+finger*43,'Forearm.L')
 ax=unit(np.cross(Y,unitv));ay=unit(np.cross(unitv,ax))
 ring=hand['ring'];center=p[ring].mean(0)
 flat=p[ring]-center
 phi=np.arctan2(flat@ax,-flat@ay)
 # skin winds in the same direction right round the combined wrist
 idx=np.argsort((phi+pi/2)%(2*pi));ring=ring[idx];phi=phi[idx]
 rows=[]
 for k,rr,dd,b in [(-8,17.6,17.5,.2),(1,18.6,18.2,.5),(11,18.7,18.6,.92),(21,18.6,18.2,1),(30,18.3,18.1,1),(42,16.1,16.65,1),(54,13.95,14.3,1),(64,12.76,13.05,1)]:
  cen=elbow+unitv*k+(center-(elbow+unitv*((center-elbow)@unitv)))*ease(k/80)
  l=[]
  for i,a in enumerate(phi):
   q=cen+sin(a)*rr*ax-cos(a)*dd*ay
   if k==64:q=mix(q,p[ring[i]]-unitv*(((p[ring[i]]-elbow)@unitv)-64),.4)
   l.append(m.v(q,('UpperArm.L','Forearm.L',b)))
  rows.append(l)
 rows.append(ring.tolist());joins(m,rows,'arm',[0,.065,.145,.26,.397,.575,.727,.865,1],caps=[skin,None])
 m.hull(mk,lambda p:.70+.274*ease((310-p[2])/63),'261316');m.mirror(mk);out.mirror(o)
def tailor():
 shirt();jacket();sleeve();bare();trousers();pockets();boots();beltkit()
cream='eddac2';st='543924';sand='b29a7e'
def pw(p):
 z=p[2];x=abs(p[0]);s='L' if p[0]>=0 else 'R'
 thigh='Thigh.'+s;calf='Shin.'+s
 if z<396:
  amount=ease((z-308)/78)*(.046+.954*ease((x+3)/33))
  return ('Hips',thigh,amount)
 return wby(z,(461,thigh),(471,(thigh,calf,.12)),(485,(thigh,calf,.49)),(502,(thigh,calf,.87)),(520,calf))
def trousers():
 m=body;mk=m.mark()
 # paired legs with welded seat, fly and gusset
 pair('Thigh.L',hip,knee,'Hips');pair('Shin.L',knee,ankle,'Thigh.L')
 pair('Foot.L',ankle,[99,-41,729],'Shin.L');pair('Toe.L',[99,-41,729],[103,-67,729],'Foot.L')
 beltrows=[(294,51,36,1),(302.5,53,37.7,1),(309.5,55.2,39,1.3),(324.4,60.9,41.8,1.8),(345,65,43.4,1.4),(354,66.4,43.1,1.2)]
 legs=[
 (33.8,1,366,33.8,40.9,.75),(35.8,1.3,378,34.5,40,.82),(40.6,1,397,34.7,39.4,.90),
 (46,-1,426,33.3,37.8,.92),(51,-.7,452,32.5,36,.97),(57,-.35,471,32.9,36.8,1),
 (60,-1.4,485,31.7,36.8,1),(65,2.8,502,31.7,38.4,1),(70,3.5,521,30.7,36.1,1),
 (75,5.9,544,36.2,40.75,.95),(77.6,6.5,559,36.6,40,.94),(81.9,8.9,577,29.2,33.7,.98),
 (83.9,9.6,586,30,33.5,.93),(86.9,10.3,599,33.6,39.8,.86),(88,10,607,30.1,38.5,.88),
 (89.9,8.5,616,24.2,32.6,.84),(90.6,8,622,21.8,26,.86),(91.2,7.4,624,18.7,23.1,.78),
 (92,7,636,17.4,21.75,.79),(92.1,7,640.6,16.8,20,.8),(92.4,7,642,15.9,18.9,.8)]
 centers={}
 for s,name in [(1,'legL'),(-1,'legR')]:
  def v(p):
   p=A(p)*[s,1,1]
   if s==-1:p[0]+=4.8*ease((-p[0]-30)/29)*ease((p[2]-291)/29)*ease((386-p[2])/27)
   if abs(p[0])<1e-5:
    key=tuple(np.round(p,4))
    if key not in centers:centers[key]=m.v(p,pw)
    return centers[key]
   return m.v(p,pw)
  rows=[]
  for j,(z,rx,ry,y) in enumerate(beltrows):
   row=[]
   for i in range(13):
    a=pi*i/12;x,dy=circ(a,.91);p=[rx*x,y+dy*ry,z+.65*abs(x)]
    row.append(v(p))
   rows.append(row)
  to_v=lambda z:(z-294)/353
  joins(m,rows,name,[to_v(row[0]) for row in beltrows],np.linspace(.2,.8,13),close=False,flip=s==-1)
  lo=[]
  for j,(x,y,z,r,d,e) in enumerate(legs):
   row=[]
   for i in range(20):
    a=(i-5)*pi/10;u,dy=circ(a,e)
    p=A([x+u*r,y+d*dy,z])
    if j==0 and (i<=4 or i>=16):
     p[0]=0;p[1]=y+np.clip((i if i<=4 else i-20)*(-.243),-.97,.97)*d
     p[2]=z+5*(1-abs(dy))
    if j==0 and (4<i<16):
     q=(i-4)/12
     p[0]=66.5*sin(q*pi)**.9;p[1]=y-41.7*sp(cos(q*pi),.89)
    if j==1 and (i<=4 or i>=16):
     d0=(i if i<=4 else i-20)/4
     p[0]=1.3+10*d0*d0;p[1]=y-37*d0
    if j in [5,6,7,9,10,11,12,13,14,15]:
     p[2]+=sin(a*2+j*.48+s)*2.75
     p[0]+=1.45*sin(a*3+j+s)
    row.append(v(p))
   lo.append(row)
  m.bridge(rows[-1],lo[0][4:17],name,to_v(354),to_v(366),close=False,us=np.linspace(.2,.8,13),flip=s==-1)
  joins(m,lo,name,[to_v(row[2]) for row in legs],flip=s==-1,caps=[None,'ab9579'])
 m.hull(mk,1.03,'30211d')
 # waistband fly, seam back
 m.stroke([(0,-38,305,1),(0,-40.3,325,.82),(0,-42.5,345,.65),(0,-42.3,356,.8),(0,-40.7,364,.42)],pw,'82654d',div=2,bias=.45)
 m.stroke([(9,-37.7,305,.69),(9,-40.6,323,.67),(8.8,-42.1,345,.74),(7.5,-42,348,.83),(0,-41.8,353,.74)],pw,'8c7056',div=2,bias=.47)
 m.stroke([(10,-37.7,305,.95),(10,-40.6,323,.99),(9.8,-42.1,345,.9),(8,-42,349,.8),(0,-41.8,354,.1)],pw,'fff3d4',div=2,bias=.45)
 m.stroke([(0,39.2,305,.74),(0,44,328,.82),(0,45,350,.9),(0,43,363,.55)],pw,'917961',Y,2,.4)
def pocket(m,w,origin,angle,lean,width,h,th,kind='cargo'):
 # local surface at Y=0, satchel facing -Y
 turn=rotate(Y,lean)@rotate(Z,angle)
 def at(x,y,z):return turn@A([x,y,z])+origin
 field=kind=='pouch';facecol='a98c59' if field else cream;lip='6c512c' if field else 'a79277'
 outer='412917' if field else '49301d';edge='855f36' if field else 'a38d71'
 def plate(wd,height,y0,y1,z0,c,flap):
  frame=m.mark();ls=[]
  cut=.065*wd
  poly=[(-wd/2+cut,0),(-wd/4,0),(wd/4,0),(wd/2-cut,0),(wd/2,cut),(wd/2,height-cut*1.75),(wd/2-cut,height-cut*.4),(wd*.39,height),(wd*.11,height*(1.145 if flap else 1)),(0,height*(1.175 if flap else 1)),(-wd*.11,height*(1.145 if flap else 1)),(-wd*.39,height),(-wd/2+cut,height-cut*.4),(-wd/2,height-cut*1.75),(-wd/2,cut)]
  coords=[]
  for delta,shrink in [(y0,.88),(y0-1.6,1),(y1+1.5,1),(y1,.932)]:
   row=[];coords=[]
   for x,z in poly:
    x=x*shrink;z=(z-height/2)*shrink+height/2
    p=at(x,delta-.8*(1-(x*2/wd)**2),z0+z)
    row.append(m.v(p,w));coords.append((x/wd+.5,min(1,z/(height*(1.168 if flap else 1)))))
   ls.append(row)
  joins(m,ls,[lip,edge,facecol],caps=[lip,None])
  m.face(ls[-1],kind,coords)
  m.hull(frame,.9 if flap else .89,"251719")
 plate(width,h,-.2,-th,0,facecol,False)
 plate(width*1.043,.34*h if not field else .37*h,-th+1,-th-4.1,-1.45,facecol,True)
 zz=h*(.337 if field else .318);r=3 if field else 2.42
 xx=0 if field else width*.297
 def stud(y,r,c):
  axis=-turn@Y;p=at(xx,-th+y,zz)
  m.tube([[*p,r],[*(p+axis*.88),r*.88]],w,c,10,across=turn@X)
 stud(-5.3,r+.4,'261c17');stud(-6.06,r*.59,'cbb791' if not field else '856644')
 if not field:stud(-6.9,.77,'fff9e2')
def pockets():
 m=gear;mk=m.mark();o=out.mark()
 from bags import wrap
 wrap(m,'Thigh.L')
 m.mirror(mk);out.mirror(o)
def boots():
 m=body;mk=m.mark();o=out.mark()
 ang=22.6
 def at(p):return rotate(Z,ang)@A(p)+[94+3*ease((p[2]-655)/68),6,0]
 def fw(p):
  return wby(p[2]-.15*p[1],(662,'Shin.L'),(680,('Shin.L','Foot.L',.16)),(694,('Shin.L','Foot.L',.57)),(709,('Foot.L','Toe.L',ease((-p[1]-31)/28))))
 boot=[(0,0,639.8,16.4,19.05),(0,0,650,16.65,20.3),(0,0,668,17.5,24),(0,0,683.4,17,25),(0,0,688.7,17.9,25.8),(0,-1.4,696,18,26.7),(0,-5.8,704,18.55,33.7),(0,-11,710.1,20,40),(0,-16.5,714.2,21.8,46),(0,-20.6,717.7,22.6,50.7),(0,-22.8,722,23.3,53.5),(0,-23.3,730,23.66,54.3),(0,-23.4,737.7,23.9,54.4)]
 def ft(p,a,j):
  p[0]*=1.01-.098*cos(a);p[2]-=max(0,cos(a))**4*max(0,(j-8)*.68)
  return p
 rings(m,boot,fw,'boot',18,.92,func=ft,xf=at,vs=[0,.1,.28,.441,.5,.569,.653,.72,.776,.819,.885,.935,1],start=-.5,caps=['513321','17232a'])
 m.hull(mk,.92,'161317')
 # tread has a raised arch and a separate heel
 mk2=m.mark()
 sole=[(0,-23.75,735.1,24.5,54.8),(0,-23.75,736.6,25.3,55.8),(0,-23.75,739.8,25.9,56.6),(0,-23.75,745.4,25.7,56.3),(0,-23.75,750.3,25.4,56.3),(0,-23.75,751.7,24.8,55.92)]
 def tread(p,a,j):
  p[0]*=1.01-.094*cos(a)
  p[2]-=max(0,cos(a))**7*(3.55-j*.33)
  p[2]-=ease((p[1]+36)/17)*ease((-p[1]-1)/8)*(8.75*ease(j/3))
  return p
 rows=[]
 aa=[-pi,-2.868,-2.542,-2.23,-1.966,-1.828,-1.768,-1.688,-1.569,-1.25,-.935,-.645,-.35,0]
 aa+=list(-A(aa[-2:0:-1]))
 for j,(_,y,z,rx,ry) in enumerate(sole):
  row=[]
  for g in aa:
   u,v=circ(g,.72)
   q=tread(A([u*rx,y+ry*v,z]),g,j)
   q[2]-=ease((q[1]+30)/18)*ease((1-q[1])/3.1)*ease(j/4)*1.8
   row.append(m.v(at(q),fw))
  rows.append(row)
 joins(m,rows,'sole',[0,.107,.238,.51,.88,1],list((A(aa)+pi)/(pi*2))+[1],caps=['241f20','221f22'])
 m.hull(mk2,.92,'130f11')
 mk2=m.mark()
 # ankle band
 rows=[(0,0,646.2,18.4,22.8),(0,0,647.5,20.56,23.8),(0,0,662,20.4,24.35),(0,0,664.9,19.3,24.4)]
 rings(m,rows,'Shin.L',['1d282c','324447','17252a'],14,.77,xf=at,caps=['1e2a2e','141f23']);m.hull(mk2,.54)
 # top of tongue, trim and tongue shadows
 mk2=m.mark()
 rings(m,[(0,-18.6,638.9,8.8,4.9),(0,-18,642,11.3,6.1),(0,-19.4,660,12.4,7),(0,-22.5,680,12,6.2),(0,-25.2,693,11.6,5),(0,-36,705,11.1,5.7),(0,-51,712.5,11,6.1)],fw,['243539','314347','293b3f','253638','2f4247','2d4145'],10,.69,xf=at,caps=['37494d','1e2e32'])
 m.hull(mk2,.44,'151a20')
 # orange lacing
 knots=[(0,-26,652),(0,-26,664),(0,-26.5,675.5),(0,-29.1,686),(0,-35.3,697),(0,-46.1,705),(0,-58,712.5)]
 for j,(_,y,z) in enumerate(knots):
  for s in [-1,1]:
   m.tube([[*at([s*10.21,y+10,z]),2.8],[*at([s*10.21,y-.22,z]),2.46]],fw,'231a14',6)
   if j<6:
    _,y2,z2=knots[j+1];d=1.18 if s==1 else 0
    path=[[s*10.21,y-.55,z+1.28*s],[.2,(y+y2)/2-2.95-d,(z+z2)/2-d*.4],[-s*10.21,y2-.64,z2-1.28*s]]
    m.tube([[*at(p),1.66] for p in path],fw,['ea6115','fa8124','da5812','722b10','833212'],5,across=X*.3+Y,caps=False)
 for s in [-1,1]:
  m.tube([[*at(q),2.01] for q in [(0,-30,652),(6*s,-31,650),(11*s,-29,649),(12*s,-28,652),(7*s,-30,653),(0,-32,653),(6*s,-33,659),(9*s,-33,663)]],fw,['de510e','fa7520','ff9731','bb4a10','903711'],5)
 m.tube([[*at([0,-31,649]),3],[*at([0,-32.6,653]),3.3],[*at([0,-31.4,655]),2.2]],fw,['ad3c0d','f96d19','ff8628','e45c0e','8a2e0f','ac3608'],6)
 m.mirror(mk);out.mirror(o)
def beltkit():
 m=gear;mk=m.mark()
 w='Hips'
 rows=[(0,.5,286.25,52.8,38.9),(0,.5,287.4,54,39.95),(0,.3,289.7,55.3,40.9),(0,.3,302.9,56.6,41.3),(0,.25,304.1,56.25,41.2),(0,.2,305.7,54.9,40.2)]
 rings(m,rows,w,['382217','8d5d43','603c2b','472a1c','342016'],28,.87,caps=['2f2018','2b1d1b'])
 m.hull(mk,.92,'201216')
 # buckle: folded satin steel rail and tongue
 mk=m.mark()
 for j in range(2):
  path=[(-10,-42.7,286.65),(10,-42.7,286.65),(11.6,-42.7,288),(11.6,-42.7,304.2),(10,-42.7,305.6),(-10,-42.7,305.6),(-11.6,-42.7,304.2),(-11.6,-42.7,288),(-10,-42.7,286.65),(10,-42.7,286.65)]
  if j:path=[(-12,-43.4,297),(-8,-44.4,297),(-4,-44,297),(-3,-43,297)]
  m.tube([[*p,1.59 if j else 1.88] for p in path],w,['968785','c3b4a9','9d9694','685c55','584845','75686a'],6,across=-Y,caps=j)
 m.hull(mk,.78,'291711')
 # rivets, holes and keepers
 for s in [-1,1]:
  for x,y in [(5,-41.2),(20,-39.4),(39,-33.1)]:
   m.tube([[x*s,y+2,296,1.36],[x*s,y-.55,296,1.2]],w,'321d16',7)
  for a in [.558,pi-.558,1.067,pi-1.067]:
   mk=m.mark();mid=sin(a)*s
   pale=abs(mid)<.7
   path=[]
   for z,r in [(283.9,-2),(285.3,1.6),(289.2,3.3),(303,3.4),(306.8,2.1),(309.3,-.4),(310.9,-3.7)]:
    x=sp(mid,.87)*(54.1+r+(z-286)*.09);y=.5-sp(cos(a),.87)*(40+r)
    p=A([x,y,z])
    path.append([*p,3.6 if pale else 5.6,1.47])
   m.tube(path,w,['8c6d4c','a2845d','f1d8ad','d6b487','917557','bfa17e','d9bb94','a3936f'] if pale else ['4e2e1e','835e3c','865d3e','856139','614122','634022','926747','694426'],8,across=[cos(a),sin(a)*s,0])
   m.hull(mk,.63,'271916')
 # Twin flap satchel on one suspension
 bone('Satchel.L',(51,0,293),(60,0,354),'Hips')
 w='Satchel.L'
 from bags import wrap
 mk=m.mark()
 rings(m,[(51,0,290,6,11),(55,0,296,6.7,12),(55,-1,314,8,13)],w,['74512b','826139'],10,.59,caps=['957645','52371c'])
 m.hull(mk,.59,'2b1512')
 wrap(m,w,True)
 # kite winder, turned walnut cheeks, cream line and leather hanger
 bone('Winder.R',[-56,1.5,293],[-69,1.5,354],'Hips')
 w='Winder.R'
 mk=m.mark()
 rings(m,[(-52,0,284,5.4,9),(-56,-1,290,7.9,15),(-59.4,-1,302,8,16),(-60,-2,334,7.7,12),(-60,0,344,6,10)],w,['90654a','7d4c2d','61351f','4c2a1a'],10,.66,caps=['a5744d','522d1d'])
 m.hull(mk,.47)
 mk=m.mark()
 m.tube([[-48.1,-7,287,4.2,8.6],[-53.5,-8,289,4.6,8.6],[-59,-8.7,293,4.6,8.6],[-65,-8.7,303,4.6,8.6]],w,['4b2b1a','865030','946042','623c24','623b22','9f7352'],6,across=X)
 m.hull(mk,.72)
 axis=unit([-.918,.342,-.167]);h0=unit(np.cross(axis,Z));v0=unit(np.cross(axis,h0))
 def at(x,y=0,z=0):return [-64.85,-11.4,333.5]+axis*x+h0*y+v0*z
 def cyl(rows,col,caps,wood=False,n=24,start=0):
  mk=m.mark();rs=[]
  for d,rad in rows:
   rs.append([m.v(at(d,sin(a+start)*rad,-cos(a+start)*rad),w) for a in np.arange(n)*pi*2/n])
  joins(m,rs,col)
  for line,sgn in zip([rs[0],rs[-1]],[True,False]):
   if wood:m.face(line,'grain',[(.5+sin(a+start)*.498,.5-cos(a+start)*.498) for a in np.arange(n)*pi*2/n],sgn)
   else:m.cap(line,caps,sgn)
  m.hull(mk,1.03,'211114')
 for i in [0,27.8]:
  cyl([(i-3.6,32.7),(i-2.23,34.1),(i+2.25,34.18),(i+3.65,33)],['552e1b','a9653d','67391f'],st,True)
  cyl([(i-4.81,5.1),(i+4.81,4.8)],'825239','a26a4a',False,10)
 cyl([(3.5,26),(24.3,26)],'line','ceb8a0',n=24,start=1.45)
 # front winding grip pinned to outside disc
 mk=m.mark()
 m.tube([[*at(31.5,0,0),4.7],[*at(33,-14,0),4.2],[*at(33,-27,0),4.1]],w,['61361f','925538','7c4527','582f1f','5f361d','925438'],6)
 m.tube([[*at(g,-30.7,0),r] for g,r in [(15,4.1),(16.3,5.6),(33,5.86),(35,4.6)]],w,['914e30','c78b57','a45e37','834b2c','603622','653621','8f593b','8c5233'],8)
 m.hull(mk,.77,'251616')
 m.tube([[*at(15.4,-30.7,0),2.09],[*at(14.52,-30.7,0),1.87]],w,'41251e',8)
 m.tube([[*at(14.42,-30.7,0),1.07],[*at(14,-30.7,0),.92]],w,'b9774a',7)
