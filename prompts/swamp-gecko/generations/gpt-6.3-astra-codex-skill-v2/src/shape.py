"""Mallow • parametric surface studies and animation cages, Blender Z up, -Y forward."""
import numpy as np
from numpy import sin,cos,pi,sqrt,exp,abs,clip
from scipy.interpolate import CubicSpline
from types import SimpleNamespace as NS
Z=np.array((0.,0.,1.))
X=np.array((1.,0.,0.))
Y=np.array((0.,1.,0.))
def unit(v):
 return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-10)
def xyz(x,y,z):
 return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def sm(a,b,t):
 q=clip((t-a)/(b-a),0.,1.)
 return q*q*(3-2*q)
def g(x): return exp(-x*x)
def spl(data,t):
 return np.moveaxis(CubicSpline(np.arange(len(data)),data,bc_type='natural')(t*(len(data)-1)),-1,0)
def legv(v):return np.interp(v,np.arange(19)/18,np.array([0,1,2,3,4,4.5,5,5.5,6,6.5,7,8,9,9.5,10,11,12,13,14])/14)
def parts(stage):
 parts=[]
 def add(key,n,m,f,bone,group=None,**kw):
  p=NS(key=key,n=n,m=m,f=f,bone=bone,group=group or key,**kw)
  parts.append(p)
  return p
 def oval(key,center,r,bone,group,n=12,m=8,axes=(X,Y,Z),**kw):
  def f(u,v):
   t=(u-.5)*2*pi
   b=(v-.5)*pi
   a,d,h=axes
   return np.array(center)+(cos(b)*sin(t)*r[0])[...,None]*a-(cos(b)*cos(t)*r[1])[...,None]*d+(sin(b)*r[2])[...,None]*h
  return add(key,n,m,f,bone,group,center=center,**kw)
 def pipe(key,data,bone,group,n=8,m=None,ref=Z,**kw):
  data=np.array(data)
  curve=CubicSpline(np.arange(len(data)),data,bc_type='natural')
  def f(u,v):
   a=(u-.5)*2*pi
   c=curve(v*(len(data)-1))
   along=unit(curve(v*(len(data)-1),1)[...,:3])
   side=unit(np.cross(along,ref))
   up=unit(np.cross(side,along))
   return c[...,:3]+(c[...,3]*sin(a))[...,None]*side+(c[...,4]*cos(a))[...,None]*up
  return add(key,n,m or len(data)-1,f,bone,group,data=data,**kw)
 # A continuous belly, rump and club tail. Oval rings orthogonal to the tail in plan.
 body=[(0,-1.37,.87,0,0),(0,-1.23,.84,.435,.405),(0,-1.00,.805,.54,.475),
     (0,-.79,.775,.61,.52),(0,-.6,.733,.686,.565),(0,-.39,.704,.761,.595),
     (0,-.14,.698,.826,.627),(0,.16,.697,.86,.65),(0,.45,.686,.847,.64),
     (0,.72,.665,.787,.61),(0,.976,.631,.712,.558),(0,1.19,.59,.595,.472),
     (0,1.36,.54,.48,.390),(0,1.52,.49,.414,.34),(.015,1.67,.455,.414,.333),
     (.035,1.84,.428,.48,.365),(.068,2.04,.416,.545,.384),(.12,2.26,.416,.567,.392),
     (.191,2.47,.427,.535,.372),(.278,2.67,.434,.464,.332),(.373,2.85,.452,.374,.275),
     (.481,3.014,.485,.284,.221),(.61,3.164,.538,.218,.178),(.753,3.277,.606,.166,.145),
     (.892,3.353,.693,.125,.115),(1.018,3.397,.801,.094,.088),(1.108,3.41,.895,.064,.065),
     (1.144,3.414,.946,0,0)]
 body=[(x,y,z+.071*sm(-1.25,-.5,y)*(1.-.31*sm(1.2,2.,y)),w,h) for x,y,z,w,h in body]
 def trunk(u,v):
  a=(u-.5)*2*pi
  x,y,z,w,h=spl(body,v)
  d=CubicSpline(np.arange(len(body)),body,bc_type='natural')(v*(len(body)-1),1)
  cross=unit(xyz(d[...,1],-d[...,0],0))
  # Subtle fat-tail annuli and shoulder rolls
  ring=1.-.038*sm(13.,15.,v*27)*sm(25.,22.,v*27)*(.5+.5*cos(pi*(v*27-14)))**2
  dx=unit(d[...,:3])
  lean=sm(19.,26.,27*v)[...,None]
  up=unit((1.-lean)*Z+lean*np.cross(cross,dx))
  return xyz(x,y,z)+(cos(a)*h*ring)[...,None]*up+(sin(a)*w*ring)[...,None]*cross
 add('Mantle',24,len(body)-1,trunk,'Belly','body',data=np.array(body))
 # Open oral cavity. The commissure lifts towards each cheek. 
 cy=-1.076
 up_profile=[(0,.079,.09),(.46,.087,.09),(.70,.056,.065),(.85,.021,.028),(.932,.005,.002),(.972,.001,0),(1,0,.018),(1.014,0,.063),(1.012,.002,.131),(.99,.012,.215),(.93,.04,.322),(.842,.095,.427),(.719,.156,.551),(.53,.203,.643),(.298,.236,.696),(0,.25,.717)]
 low_profile=[(0,.096,-.32),(.31,.093,-.306),(.557,.064,-.264),(.736,.044,-.207),(.872,.02,-.143),(.941,0,-.075),(.97,0,-.024),(.963,0,.006),(.919,0,.027),(.81,.009,.013),(.68,.027,.004),(.48,.06,.02),(0,.10,.03)]
 def head(u,v,lower):
  t=(u-.5)*2*pi
  r,offset,h=spl(low_profile if lower else up_profile,v)
  x=1.055*sin(t)*r*(1-.038*cos(t))
  y=cy-.965*r*cos(t)+offset
  base=.895+.11*sm(.89,.19,cos(t))+.044*g((abs(t)-1.27)/.27)
  base-=.026*g((abs(t)-.485)/.26)
  gap=.122*sm(.12,.98,cos(t))**.7+.014
  if lower:
   z=.805+(base-gap-.805)*sm(0,.85,r)+h
   z+=.09*sm(.1,-.8,cos(t))*r-.049*(1-r)
   z+=.05*sm(.88,.3,r)
  else:
   z=.938+(base-.938)*sm(.04,.79,r)+h+.045*sm(.02,-.8,cos(t))*r
   z-=.027*g((abs(x)-.21)/.096)*g((y+1.938)/.08)*sm(.03,.2,h)
   z+=.110*g((abs(x)-.608)/.33)*g((y+1.42)/.4)*sm(.24,.45,h)
   z+=.045*g((abs(x)-.864)/.19)*g((y+1.46)/.20)*sm(.02,.12,h)
   z+=.035*g(x/.14)*sm(0,.1,r)*g((y+1.99)/.14)
  # Deepen the nape into the neck and close the lip seam behind the smile.
  z-=.085*sm(1.33,1.97,abs(t))*sm(.5,.96,r)*sm(.2,.03,h) if not lower else 0
  return xyz(x,y,z)
 add('Crown',48,len(up_profile)-1,lambda u,v:head(u,v,False),'Head','head')
 add('Chin',44,len(low_profile)-1,lambda u,v:head(u,v,True),'Jaw','jaw')
 oval('Throat',(0,-1.225,.908),(.731,.479,.131),'Head','mouth',24,10)
 oval('Tongue',(0,-1.686,.789),(.399,.31,.089),'Tongue','tongue',18,8)
 for s in (1,-1):
  suf='.L' if s>0 else '.R'
  def sideparts(s,suf):
   a=.48*s
   side=np.array([cos(a),sin(a),0]); front=np.array([sin(a),-cos(a),0])
   center=np.array([.606*s,-1.563,1.392])
   radius=.371
   oval('Brow'+suf,center-front*.146+Z*.011,(.467,.393,.478),'Head','brow',16,12,(side,-front,Z),s=s)
   def eye(u,v):
    a=(u-.5)*2*pi
    t=pi*v
    return center+radius*(cos(t)[...,None]*front+sin(t)[...,None]*(sin(a)[...,None]*side+cos(a)[...,None]*Z))
   add('Eye'+suf,28,18,eye,'Eye'+suf,'eye',s=s,center=center,side=side,front=front,r=radius)
   for upper in [True,False]:
    def cap(upper):
     d=1 if upper else -1
     # Rotate the two concentric shells around the eye to blink.
     def lid(u,v):
      a=(u-.5)*pi
      elev=(.71 if upper else .63)+.36*cos(a)+.061*sin(a)*s*d
      b,r=spl([(0.,-.024),(0.,.009),(.046,.030),(.166,.053),(.441,.061),(.768,.045),(1.08,.035),(1.41,.016),(1.62,-.055),(.88,-.092),(.38,-.066),(0.,-.024)],v)
      r=-.015+(r+.015)*(1.-abs(sin(a))**9)
      ph=elev+b
      return center+(radius+r)[...,None]*(sin(a)[...,None]*side+cos(a)[...,None]*(cos(ph)[...,None]*front+(d*sin(ph))[...,None]*Z))
     name=('Lid.upper' if upper else 'Lid.lower')+suf
     add(name,16,11,lid,name,'lid',open=True,upper=upper,s=s,center=center,side=side,front=front)
    cap(upper)
   # Three soft points at the rear of the eye hood, like a crested gecko
   for i,(xx,yy,zz,w) in enumerate([(.607,-1.248,1.803,.098),(.777,-1.237,1.683,.091),(.869,-1.207,1.543,.073)]):
    back=unit(np.array([s*(.32+.19*i),.883,.7-.18*i]))
    anchor=np.array([xx*s,yy,zz])
    path=[[*(anchor+l*w*back),a*w,b*w] for l,a,b in [(-1.44,0,0),(-.64,1.23,1.03),(.2,1.,.92),(1.,.67,.62),(1.62,0,0)]]
    pipe('Crest.'+str(i)+suf,path,'Head','crest',8,s=s,j=i,ref=np.array([1.,0,0]))
   frontnose=unit(np.array([.24*s,-.915,.533]))
   tng=unit(np.cross(Z,frontnose))
   oval('Naris'+suf,(.212*s,-2.014,1.055),(.046,.011,.029),'Head','nose',10,6,(tng,-frontnose,np.cross(frontnose,tng)),s=s)
   # Forearm runs backward to the elbow. The knee leads on the hind leg.
   for frontleg in (True,False):
    def make_leg(fl):
     label=('Fore' if fl else 'Hind')
     if fl:
      points=[[.39,-.673,.729,0,0],[.54,-.639,.702,.17,.176],[.649,-.597,.66,.203,.205],[.768,-.529,.60,.196,.196],[.896,-.449,.521,.174,.179],[.99,-.412,.46,.161,.171],[1.06,-.422,.39,.154,.159],[1.12,-.495,.32,.145,.146],[1.165,-.602,.237,.13,.123],[1.179,-.701,.16,.104,.088],[1.181,-.775,.11,.11,.075],[1.185,-.857,.082,.169,.078],[1.19,-.963,.072,.195,.072],[1.192,-1.047,.076,.15,.046],[1.194,-1.097,.07,0,0]]
     else:
      points=[[.374,1.12,.608,0,0],[.535,1.025,.592,.216,.224],[.68,.937,.552,.267,.259],[.809,.829,.533,.274,.254],[.941,.71,.501,.246,.222],[1.046,.65,.458,.22,.208],[1.152,.66,.368,.174,.176],[1.197,.778,.304,.168,.162],[1.237,.916,.244,.141,.137],[1.316,1.028,.168,.105,.098],[1.428,1.075,.114,.101,.078],[1.535,1.062,.088,.159,.078],[1.637,1.016,.073,.201,.073],[1.717,.975,.077,.155,.051],[1.759,.957,.073,0,0]]
     pts=np.array(points);pts[:,0]*=s
     if fl: pts[:,1]-=.11*sm(4.,11.,np.arange(len(pts)))
     def leg(u,v):
      v=legv(v)
      a=(u-.5)*2*pi
      x,y,z,w,h=spl(pts,v)
      # orient the compression rings along the angle bisector in the plane of the bend
      if fl:
       dirs=[(.9,.34,-.3),(.86,.41,-.34),(.85,.43,-.43),(.854,.44,-.47),(.79,.38,-.55),(.80,.16,-.74),(.68,-.41,-.83),(.55,-.74,-.69),(.3,-.88,-.72),(.15,-1,-.57),(.05,-1,-.26),(.05,-1,-.085),(.05,-1,-.04),(.05,-1,-.01),(.05,-1,0)]
      else:
       dirs=[(.78,-.6,-.12),(.78,-.6,-.15),(.78,-.6,-.18),(.78,-.6,-.2),(.78,-.6,-.3),(.82,-.20,-.52),(.74,.31,-.74),(.36,.86,-.57),(.48,.85,-.58),(.75,.62,-.55),(.96,.20,-.416),(.98,-.205,-.14),(.9,-.44,-.05),(.9,-.46,0),(.9,-.46,0)]
      along=unit(xyz(*spl(dirs,v))*[s,1,1])
      # continuous roll about a fixed plane normal, then ease to the foot plane
      normal=unit(np.array([-.509*s,.074,-.85]) if fl else np.array([-.47*s,-.016,-.875]))
      perp=unit(np.cross(along,-normal))
      across=unit(np.cross(along,Z))
      mix=sm(6.,10.,v*14)[...,None]
      side=unit((1.-mix)*perp+mix*across)
      up=unit(np.cross(side,along))
      return xyz(x,y,z)+(sin(a)*w)[...,None]*side+(cos(a)*h)[...,None]*up
     add(label+suf,12,18,leg,label+suf,'leg',s=s,fl=fl,data=pts)
     base=np.array([1.184*s,-1.063,.073]) if fl else np.array([1.632*s,1.017,.072])
     for j,(ang,l) in enumerate(zip([-.97,-.31,.29,.94],[.315,.422,.448,.35])):
      t=ang+(.05 if fl else 1.119)
      fwd=np.array([sin(t)*s,-cos(t),0.])
      off=(j-1.5)*.073*np.array([cos(t-ang)*s,sin(t-ang),0])
      root=base+off
      tip=root+fwd*l
      data=[]
      for dist,z,w,h in [(0,.07,0,0),(.18,.055,.054,.044),(.378,.05,.048,.04),(.584,.043,.044,.04),(.715,.044,.047,.041),(.835,.043,.076,.042),(.969,.042,.088,.042),(1.089,.043,.07,.037),(1.158,.043,.039,.023),(1.183,.043,0,0)]:
       data.append([*(root+dist*l*fwd)[:2],z,w,h])
      pipe(label+'.toe'+str(j+1)+suf,data,label+'.toe'+str(j+1)+suf,'digit',8,s=s,j=j,fl=fl)
    make_leg(frontleg)
  sideparts(s,suf)
 # A cupped, notched lily leaf, asymmetrically balanced on the head.
 leafcenter=np.array([.115,-.785,1.72])
 leafnormal=unit(np.array([-.123,-.094,1.]))
 leafx=unit(np.cross(Y,leafnormal))
 leafy=np.cross(leafnormal,leafx)
 def leaf(u,v):
  t=(u-.5)*2*pi
  r,h=spl([(0,-.111),(.52,-.068),(.89,-.031),(1,-.016),(1,.009),(.92,.02),(.63,.014),(.30,.004),(0,0.)],v)
  a=t-.58
  cut=1.-.72*g((t-.785)/.16)
  x=r*.593*sin(a)*cut*(1.+.041*cos(5.*t))
  y=-r*.512*cos(a)*cut*(1.+.032*sin(4.*t))
  z=h+(.074+.021*sin(4.*a+1.)+.02*sin(7.*a))*r*r*cut
  return leafcenter+x[...,None]*leafx+y[...,None]*leafy+z[...,None]*leafnormal
 add('Lily pad',32,8,leaf,'Leaf','leaf')
 flowerbase=leafcenter+.108*leafx+.049*leafy+.012*leafnormal
 flowerN=unit(np.array([.19,-.243,1.]))
 A=unit(np.cross(Y,flowerN));B=np.cross(flowerN,A)
 for i in range(10):
  def petal(i):
   inner=i>=6
   a=2*pi*i/(4. if inner else 6.)+(.374 if inner else .11)
   radial=cos(a)*A+sin(a)*B
   tangent=-sin(a)*A+cos(a)*B
   def f(u,v):
    t=(u-.5)*2*pi
    d,w,h,thick=spl([(0,0,0,0),(.068,.077,.026,.025),(.171,.107,.063,.036),(.259,.094,.132,.033),(.316,.059,.202,.022),(.349,0,.246,0)],v)
    if inner:
     d*=.63;w*=.845;h*=1.25
    return flowerbase+1.17*d[...,None]*radial+1.08*(w*sin(t))[...,None]*tangent+1.16*(h+cos(t)*thick+(.019*sin(t)*sin(t))*w/.105)[...,None]*flowerN
   add('Corolla.%02d'%i,8,5,f,'Bloom','petal',inner=inner,j=i)
  petal(i)
 oval('Pollen',flowerbase+flowerN*.169,(.129,.129,.171),'Bloom','pollen',12,8,(A,B,flowerN))
 return parts
