import rig as r
from draft import *
from atlas import improve,pack
from paint import preview
r.skeleton()
build();improve();pack(2048)
vert,norm,faces,mat,uv=geometry()
j,w=[np.vstack(q) for q in zip(*(r.weights(a) for a in parts))]
start=r.world(vert);nn=r.normal(norm)
def do(f):
 tr=r.motion(f/32)
 v=np.einsum('ij,ijkl->ikl',w,tr[j])
 points=r.world(np.einsum('ikl,il->ik',v[:,:3,:3],start)+v[:,:3,3])
 nr=r.normal(np.einsum('ikl,il->ik',v[:,:3,:3],nn))
 for a in parts:a.p=points[a.sl].copy();a.n=nr[a.sl].copy()
 return points
base=np.array(Image.open('work/Pigment.png'))
def color(a,p,n,uv):
 x,y,w,h,r=a.box
 v=uv*A([w-1,h-1])
 if r:v=v[:,::-1]
 xi,yi=(v+[x,y]).T
 return base[np.round(yi).astype(int),np.round(xi).astype(int)].astype(float)
if __name__=='__main__':
 for f in range(32):
  vs=do(f)
  print(f+1,*(round(697.5-max(max(a.p[:,2]) for a in parts if a.bone.endswith(s) and a.mat in ['toe','foot']),2) for s in ['.L','.R']))
 for yaw in [0,90,-90,180]:
  strip=[]
  for f in range(0,32,4):
   do(f)
   im=img('step',yaw,0,.53,345 if yaw%180==0 else 250,410,(0,0,334),paint=color,shade=.66)
   strip.append(np.array(im))
  Image.fromarray(np.vstack([np.hstack(strip[:4]),np.hstack(strip[4:])])).save('work/walk'+str(yaw)+'.png')
