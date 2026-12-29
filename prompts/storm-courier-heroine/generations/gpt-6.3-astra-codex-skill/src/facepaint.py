from core import *
from scipy.ndimage import map_coordinates
ref=V(Image.open('reference.png')).astype('float32')
def sample(x,y):
 return np.stack([map_coordinates(ref[:,:,k],[y,x],order=1,mode='nearest') for k in range(3)],axis=-1)
def facepaint(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0)
 a=abs(x)
 X=1370+a/.245
 Z=(z-20)/.244
 # mapped ink, eyelashes and amber irises from the supplied portrait
 skin=tint('ffd3b5','ffba9b',.24*gauss(a,20,10)*gauss(z,115,4))
 skin=paste(skin,col('da9378'),.52*smooth(26,37,a)+.44*smooth(128,158,z))
 skin=paste(skin,col('e49877'),.81*smooth(104,87,z)+.08*smooth(.14,.5,n[...,2]))
 skin=paste(skin,col('cf7e5a'),.41*smooth(-21,-2,y))
 mask=smooth(1398,1401,X)*smooth(1488,1483,X)*smooth(312,319,Z)*smooth(390,384,Z)
 mask*=smooth(1458,1452,X-(Z-319)*.7)+smooth(330,335,Z)
 mask=clamp(mask)
 gray=sample(X,Z)
 # mirror the eye shape while retaining the same light direction
 A=(x<0)&(((X-1434.6)/17.6)**2+((Z-357)/20.1)**2<1)
 iris=sample(2869.4-X,Z)
 gray=np.where(A[...,None],iris,gray)
 mask*=smooth(1485,1482,X+.41*mx(0,Z-346))
 mask*=smooth(6,25,norm(gray-col("ffd3b5"),axis=-1))
 skin=paste(skin,gray,mask)
 q=(a-6.3)/22.8
 brow=98.2-4.6*sn(clip(q,0,1)*2.45)-1.37*q
 thick=.16+1.14*mx(sn(clip(q,0,1)*pi),0)**.55*(1-.51*q)
 m=smooth(-.008,.014,q)*smooth(1.02,.985,q)
 skin=paste(skin,col('231c1f'),m*line(z,brow,thick,.16))
 skin=paste(skin,col('305355'),m*line(z,brow,mx(thick-.27,0),.14))
 # finish corners
 a1=gauss(X,1484,3.4)*gauss(Z,344,1.9)
 skin=paste(skin,col('170f11'),clamp(a1*3))
 nose=sample(1370+x/.244,Z)
 m=smooth(377,386,Z)*smooth(449,443,Z)*smooth(4,2.9,a)
 mouth=smooth(442,454,Z)*smooth(495,489,Z)*smooth(12.8,10,a)
 skin=paste(skin,nose,(m+mouth)*smooth(5,26,norm(nose-col("ffd3b5"),axis=-1)))
 return paste(tint('ffd3b5','e89b76',smooth(100,150,z)),skin,smooth(0,-13,y))
def earpaint(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0)
 xx=(x-34.5)*.72+(y-.8)*.65;zz=(z-115)/10
 k=((xx+1.22*zz-.63*cs(zz*4.5))/3.48)**2+(zz+.15)**2*1.65
 ear=tint('ffcea9','894531',smooth(.94,.72,k))
 ear=paste(ear,col('e69d7e'),smooth(.71,.53,k))
 a=(xx+1.27-2.28*sn(zz*6+.95))
 ear=paste(ear,col('985740'),.86*gauss(a,.05,.5)*smooth(.48,.32,zz)*smooth(-.54,-.34,zz))
 ear=paste(ear,col('ffc7a1'),.73*smooth(.0,.7,zz))
 return ear
