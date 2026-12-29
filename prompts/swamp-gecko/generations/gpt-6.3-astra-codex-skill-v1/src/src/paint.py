import os,sys
from PIL import Image
import numpy as np
from numpy import sin,cos,sqrt,exp,arctan2,abs,pi
from scipy.ndimage import gaussian_filter,distance_transform_edt
from scipy.spatial import cKDTree
from detail import granulate
os.chdir('/path/to/gecko')
rng=np.random.default_rng(831)
def hexv(v):return np.array(list(bytes.fromhex(v)),np.float32)
def ramp(v,a=0,b=1):
 t=np.clip((v-a)/(b-a),0,1)
 return t*t*(3.-2*t)
def rim(v,r,w=.012):return ramp(v,r+w,r-w)
def rgb(a):return hexv(a) if isinstance(a,str) else a
def mix(a,b,w):
 a=rgb(a);b=rgb(b)
 return a+(b-a)*np.asarray(w)[...,None]
def dotfield(pos,brushes,flip=True):
 q=pos.copy()
 if flip:q[:,0]=abs(q[:,0])
 out=np.full(len(q),99,dtype='f')
 for a,b,c,r in brushes:
  d=((q[:,0]-a)**2+(q[:,1]-b)**2+(q[:,2]-c)**2)
  out=np.minimum(out,d/r**2)
 return sqrt(out)
def ripple(k,D):
 x,y,z,nx,ny,nz,a,b,c,d=D.T
 p=D[:,:3];X=abs(x)
 noise=.40*sin(x*16+y*8)*cos(y*13-z*15)+.26*cos(y*21+x*37+z*30)+.19*sin(x*61+z*51+y*42)+.11*sin(y*91-z*83)
 freckles=granulate(p,8,63)
 # colour and material response in sRGB
 rough=.51;occ=.40
 normal=.68
 if k in ['head','body','hood','nose']:
  pale=ramp(z,.52,1.50)
  C=mix('0c666c','20b480',pale)
  C=mix(C,'86d556',ramp(.55*nz+.45*pale,.505,1)*.89)
  C=mix(C,'079979',.33*ramp(noise,-.8,.95))
  if k=='body':
   # Belly, side stripe and haunches
   aa=abs(a)
   shoulder=np.where(y>.32,2.,1.)
   limb=ramp(aa/shoulder,.02,.99)
   # a boundary vertex can carry a trunk station, fade the local coordinate in near the armpit
   root=ramp(X,.82,1.045)
   b=np.where((aa>.0001)&(aa<shoulder-.0001)&(X<1.1),aa/shoulder,b)
   s=np.where(aa<.01,b,10.)
   tail=ramp(s,14,18)
   axial=s+.295*noise+.51*cos(5.6*x+1.39*z)+.5*cos(7*y+z)
   bottom=.53-.23*ramp(y,1.08,1.44)-.08*ramp(y,1.31,1.95)+.042*cos(y*4+x*5)+.013*noise
   crest=ramp(nz,-.41,.26)
   C=mix(C,'74d355',ramp(nz,.22,1.)*.47)
   C=mix(C,'006065',ramp(nz,.24,-.46)*.55)
   # dark scalloped saddles
   curve=y+.22*sin(4.67*x+1.39)*cos(z*3.1)+.016*noise+.079*cos(7.1*x+.9*y)
   band=np.minimum(abs(curve-.252)/.203,abs(curve-.89)/.152)
   stripes=rim(band,1,.095)*ramp(z+.16*cos(y*5+4*x)+.023*noise,.73,.91)
   base=mix('075c61','0a8566',ramp(nz,.12,.98))
   C=mix(C,base,stripes*.94*(1-limb))
   C=mix(C,'bee568',ramp(band,1,1.07)*rim(band,1.31,.18)*crest*.39*(1-limb))
   # Rounded patches around an undulating dorsal stripe
   blobs=dotfield(p,[(.51,.27,1.35,.185),(.687,.582,1.198,.134),(.48,.95,1.112,.155),(.737,.091,1.087,.115),(.205,.816,1.274,.11),(1.11,.612,.677,.127),(.98,.694,.783,.102),(1.03,-.271,.667,.112)])
   C=mix(C,'14746b',rim(blobs+.044*noise,1,.046)*.82)
   # Alternating tail rings readable from the chase camera
   r=b+noise*.098+.263*cos(3*arctan2(c,d)+.71*b)
   dist=np.minimum.reduce([abs(r-16.7)/1.08,abs(r-20.54)/1.22,abs(r-24.2)/1.0,abs(r-27.34)/.85])
   C=mix(C,'68da63',ramp(z,.302,.82)*tail*.5)
   C=mix(C,mix('0d4f67','04605f',ramp(nz,-.4,.85)),rim(dist,1,.065)*tail)
   C=mix(C,'bce559',ramp(dist,1,1.06)*rim(dist,1.24,.078)*tail*.85)
   C=mix(C,'ffd567',ramp(r,28.13,28.28)*tail)
   C=mix(C,mix('ed5218','ff981e',ramp(nz,-.54,.55)),ramp(r,28.4,28.63)*tail)
   C=mix(C,'ffda6e',ramp(r,30.2,33.)*tail)
   # underside, with a warm rim
   h=z-bottom
   underside=rim(h,.0,.011)*(1-limb)*ramp(b,28,26)
   C=mix(C,'f1c446',rim(h,.04,.016)*(1-limb)*ramp(b,28,26))
   C=mix(C,mix('ffc45a','fff2aa',ramp(h,.04,-.23)),underside)
   # green legs and fingers dipped in tangerine
   legcol=mix('117e77','5cce79',ramp(z,.16,.84))
   legcol=mix(legcol,'73d865',ramp(nz,.4,.98)*.45)
   C=mix(C,legcol,limb*ramp(b,.61,3.92)*.87)
   C=mix(C,'ffe277',limb*ramp(b+.17*noise,9.94,11.96))
   C=mix(C,'ff9231',limb*ramp(b+.14*noise,11.12,13.30))
   C=mix(C,'f35b26',limb*ramp(b,13.31,16.65)*.91)
   C=mix(C,'ffac39',limb*ramp(b,16.1,17.42))
   C=mix(C,'ffe687',limb*ramp(b,15.65,17.36)*ramp(nz,-.4,-.73))
   C=mix(C,'ffdf79',limb*ramp(b,16.82,17.69)*ramp(nz,.5,.97)*.85)
   # Side ocelli
   M=np.array([(.840,.063,.896,.069),(.891,.257,.849,.122),(.858,.516,.917,.081),(.843,.358,1.03,.055),(.856,.205,.693,.044),(.762,.62,1.053,.041),(.789,-.071,.943,.051),(.835,.351,.641,.033),(.801,.051,.693,.034),(.726,.741,1.046,.061),(.525,1.301,.672,.040)])
   C=mix(C,'0d7763',rim(dotfield(p,M),1.29,.079))
   spots=dotfield(p,M)
   C=mix(C,mix('ffab2a','ffd855',ramp(nz,-.45,.35)),rim(spots+noise*.048,1,.064))
   C=mix(C,'ffef92',rim(spots,.53,.13)*.74)
   loc=np.load('build/body_bumps.npy')
   Dorsal=dotfield(p,loc[:13,:4],False);Spots=dotfield(p,loc[13:,:4])
   C=mix(C,'a5df4e',rim(Dorsal,.89,.108))
   C=mix(C,'fce05c',rim(Dorsal,.586,.128))
   C=mix(C,'d4ec76',rim(Spots,.718,.104)*.84)
   extra=dotfield(p,[(1.086,.44,.595,.081),(1.225,.487,.491,.053),(1.188,.639,.588,.053),(1.126,-.276,.553,.064),(1.182,-.369,.465,.042),(.524,1.31,.677,.061),(.436,1.531,.691,.061),(.50,1.774,.591,.092),(.519,1.997,.607,.056),(.604,2.109,.599,.039),(.329,2.31,.856,.073),(.574,2.421,.777,.056),(.659,2.554,.646,.046),(.779,2.728,.717,.032)])
   C=mix(C,'ffdc5a',rim(extra,.835,.114))
   C=mix(C,'f8f9a4',ramp(freckles,.807,.867)*.64*ramp(z,.44,.75))
   rough=.53-.08*ramp(z,.2,.77)-.11*limb*ramp(b,11,16)
   occ=.39;normal=.69*ramp(z,.102,.246)
  if k=='head':
   theta=arctan2(d,c);at=abs(theta)
   # use the modeled lip loops
   border=8.-ramp(at,1.115,1.77)*2.57+.08*noise
   val=a-border
   C=mix(C,'74da66',ramp(z,1.01,1.41)*ramp(-y,1.54,1.99)*.89)
   C=mix(C,'e0e959',ramp(val,4.4,.52)*.50)
   C=mix(C,'ffd256',rim(val,.61,.195))
   C=mix(C,mix('ffcb63','fff0a8',ramp(val,.5,-2.81)),rim(val,.0,.16))
   C=mix(C,'6f3e33',rim(abs(val),.91,.3)*ramp(at,1.26,1.12))
   C=mix(C,'281c29',rim(abs(val),.60,.19)*ramp(at,1.24,1.15))
   # green head markings and warm cheek blush
   stripe=sin((theta-.13*sin(z*5))*8+cos(z*13)*.235)
   C=mix(C,'118778',ramp(at,1.449,1.778)*ramp(z,.928,1.2)*ramp(stripe+noise*.16,.25,.51)*.87)
   C=mix(C,'138578',ramp(z,1.5,1.84)*ramp(-y,1.36,.49)*.41)
   face=dotfield(p,[(1.143,-1.352,1.212,.245),(.954,-1.688,1.168,.145)])
   C=mix(C,'f69142',rim(face,1.16,.41)*ramp(val,1.,3.68)*.94)
   C=mix(C,'ff7940',rim(face,.73,.28)*ramp(val,1.,3.41)*.74)
   M=[(1.191,-1.075,1.202,.083),(1.142,-.798,1.165,.106),(1.136,-.707,1.283,.053),(1.092,-.564,1.116,.054),(1.163,-.971,1.081,.037)]
   dots=dotfield(p,M)
   C=mix(C,'ffa531',rim(dots,1.04,.073));C=mix(C,'ffde5d',rim(dots,.787,.085))
   freckle=dotfield(p,[(1.164,-1.288,1.234,.048),(1.131,-1.408,1.186,.046),(1.161,-1.364,1.292,.037),(.969,-1.638,1.192,.037),(.888,-1.74,1.148,.026),(.339,-1.905,1.338,.025),(.169,-1.970,1.281,.022),(.072,-1.946,1.361,.026)])
   C=mix(C,'fff299',rim(freckle,1,.166))
   C=mix(C,'d4f474',rim(dotfield(p,np.load('build/head_bumps.npy')[:,:4]),.931,.112)*.97)
   C=mix(C,'eeff99',ramp(freckles,.802,.899)*ramp(z,.999,1.355)*.60)
   occ=.40;normal=.52*ramp(z,.96,1.17)
  if k=='hood':
   C=mix('107365','6ed254',ramp(z,1.21,1.952))
   C=mix(C,'009779',ramp(a,2.5,7)*.43)
   C=mix(C,'c6f065',ramp(a,5.36,7.4)*ramp(c,-.55,.75))
   upper=ramp(c,-.72,-.295)
   C=mix(C,'147066',ramp(a,7.24,8.18)*upper)
   C=mix(C,'122e37',ramp(a,7.88,8.46)*upper)
   C=mix(C,'5cce7f',ramp(-c,.44,.79)*ramp(a,3.10,5.60)*.82)
   C=mix(C,'d4e268',ramp(-c,.51,.88)*ramp(a,5.52,7.87)*.61)
   C=mix(C,'cbf47b',ramp(freckles,.74,.86)*ramp(a,7.22,5.11)*.83)
   rough=.45;occ=.31;normal=.59
  if k=='nose':
   C=mix('56b472','a8da5f',ramp(a,0,2))
   C=mix(C,'1a6858',ramp(a,2.2,3.18))
   C=mix(C,'152c2c',ramp(a,2.66,3.46))
   occ=0;normal=0
  C+=noise[:,None]*3.21
  C+=((granulate(p,16,21)-.1)*4.73)[:,None]
 elif k=='eye':
  n=sqrt(a*a+b*b+c*c);a,b,c=a/n,b/n,c/n
  # iris axes around a forward-facing rather than outward gaze
  u=(a*.935+c*.355)*d;v=b+.009*c
  radius=sqrt(u*u+v*v)
  alpha=arctan2(v,u)
  fringe=(sin(37*alpha+.61*cos(63*alpha)+1.47*radius)+.44*sin(73*alpha+v*5.5)+.54*sin(16*alpha+radius*9.2))
  C=mix('ffdd58','b05013',ramp(v,-.528,.34))
  C=mix(C,'ff8a21',ramp(radius,.64,.78)*.72)
  C=mix(C,'ffec78',ramp(v,-.006,-.615)*.65)
  C+=fringe[:,None]*[8,11,8]
  C=mix(C,'5d281c',ramp(radius,.762,.812))
  C=mix(C,'18222a',ramp(radius,.794,.837))
  C=mix(C,'15292c',ramp(c,.49,.27))
  # fat egg-shaped pupil with a fine copper limbal ring
  pupil=sqrt((u/.562)**2+((v-.032)/.641)**2)
  C=mix(C,'663017',rim(pupil,1.042,.024)*ramp(c,.32,.68))
  C=mix(C,'ffbd3a',rim(pupil,1.024,.013)*ramp(c,.35,.68))
  ir=mix('111021','07151f',ramp(v,-.56,.03))
  ir=mix(ir,'294553',ramp(v,.015,.408)*.57)
  ir=mix(ir,'00454e',ramp(v,-.316,-.619)*.52)
  C=mix(C,ir,rim(pupil,1.0,.012)*ramp(c,.27,.49))
  C=mix(C,'81f6e5',rim(abs(pupil-.845),.035,.019)*ramp(v,-.391,-.573)*ramp(c,.3,.86)*.46)
  for px,py,w,h,cc in [(-.238,.31,.156,.146,'fffef3'),(.081,.464,.051,.052,'fffcdb'),(.295,-.23,.036,.035,'b7efdc')]:
   rad=sqrt(((u-px)/w)**2+((v-py)/h)**2)
   C=mix(C,cc,rim(rad,1.,.012/w)*ramp(c,.4,.63))
  rough=.244+.054*ramp(v,-.4,.2)
  occ=0;normal=0
 elif k=='mouth':
  C=mix('32182b','551f24',ramp(b,.1,-1));rough=.62;occ=0;normal=0
 elif k=='pad':
  r=sqrt(b*b+c*c);t=arctan2(b,c)
  C=mix('124330','53b528',ramp(r,.17,1.))
  C=mix(C,'96d33a',ramp(a,1.79,2.86))
  C=mix(C,'ffdf54',ramp(a,2.83,3.61)*.48)
  vein=abs(sin(t*5+.07*sin(r*9.22)))
  C=mix(C,'cdec4a',rim(vein*r,.053,.023)*ramp(a,4,3)*.95)
  C=mix(C,'125840',ramp(a,4.08,5.68))
  C=mix(C,'bbf053',ramp(freckles,.65,.752)*.66)
  occ=.28;normal=0;rough=.42
 elif k=='petals':
  C=mix('9e0144','ff2474',ramp(a,.0,.55))
  C=mix(C,'ff819a',ramp(a,.336,.883)*ramp(c,-.9,.89))
  C=mix(C,'ffd9b1',ramp(a,.68,1.))
  C=mix(C,'fff3cf',ramp(abs(b),.76,.99)*.72)
  C=mix(C,'f22a74',rim(abs(b),.087,.05)*.56*ramp(a,.926,.368))
  rough=.47;occ=.0;normal=0
 elif k=='gold':
  C=mix('f17315','ffc116',ramp(a,.3,2.74))
  C=mix(C,'fffa90',ramp(a,3.2,4.52))
  normal=0;occ=.0
 else:raise ValueError(k)
 return C,normal,occ,rough
def paint():
 lab=np.load('build/labels.npy');modes=np.load('build/modes.npy')
 r=np.load('build/raster.npy')
 mask=lab>=0
 C=np.zeros((*lab.shape,3),dtype=np.float32)
 orm=C.copy();normal=C.copy();normal[:]=[.5,.5,1.]
 N=np.load('build/normals.npy')-.5
 ao=gaussian_filter(np.load('build/occlusion.npy')[:,:,0],1.32)
 for i,k in enumerate(modes):
  rows=r[lab[mask]==i]
  m=lab==i
  print('painting',k,len(rows),flush=True)
  col,inten,occ,rough=ripple(k,rows)
  occ=1.-(1.-ao[m])*occ
  orm[m,0]=occ;orm[m,1]=rough
  C[m]=col*(.91+.09*occ[:,None])
  N0=N[m]
  scale=ramp(N0[:,2],.18,.426)*inten
  N0[:,:2]*=scale[:,None]
  N0[:,2]=np.sqrt(np.maximum(.25-N0[:,0]**2-N0[:,1]**2,0.))
  normal[m]=N0+.5
 pad=distance_transform_edt(~mask,return_distances=False,return_indices=True)
 for name,im in [('Grove',C),('Scales',normal*255),('Surface',orm*255)]:
  dst=np.uint8(np.clip(im[tuple(pad)]+.5,0,255))
  tex=Image.fromarray(dst)
  if name=='Surface':tex=tex.resize((1024,1024),Image.Resampling.BILINEAR)
  tex.save('build/'+name+'.png',compress_level=6)
if __name__=='__main__':paint()
