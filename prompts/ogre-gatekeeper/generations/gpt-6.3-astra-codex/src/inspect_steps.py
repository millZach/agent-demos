from testmotion import *
import sys
# polar representation of mantle vs thigh
def checkside(s):
 for f in range(0,32,2):
  vs=do(f)
  # study limb coordinates relative to Pelvis
  pp=r.motion(f/32)[1]
  v=r.world((r.world(vs)-pp[:3,3])@pp[:3,:3]);v[:,0]*=s
  a=next(a for a in parts if a.mat=='leg' and a.bone.endswith(r.ids(s)))
  p=v[a.sl][:-2].reshape(a.xyz.shape)
  kilt=next(a for a in parts if a.mat=='kilt')
  k=v[kilt.sl].reshape(kilt.xyz.shape)
  q=k[2]
  c=next(a for a in parts if (a.bone==('Keys' if s==1 else 'Lantern')) and a.name==('Key barrel' if s==1 else 'Horn lantern'))
  print(f,'hip/knee',p[0].mean(0).astype(int),p[8].mean(0).astype(int),'leg front',[(int(y[:,1].min()),int(y[:,0].max()),int(y[y[:,1].argmin(),2])) for y in p[1:6]],'cloth',q[q[:,0].argmax()].astype(int),'props',v[c.sl].mean(0).astype(int))
checkside(1)
