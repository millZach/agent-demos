import numpy as np
from geo import *
def optimize(parts):
 # test only the ink hull. Keep full density over every movable joint and its neighbours.
 p,f,uv,flag=flatten(parts)
 q,K,t,w=parts['Ink'];n=len(K)
 counts=np.array([len(face)-2 for face in K]);tris=sum(counts)
 begin=sum([len(face)-2 for g,(Q,F,T,W) in list(parts.items())[:list(parts).index('Ink')] for face in F]);ends=begin+tris
 faces=np.repeat(np.arange(n),counts);flat=np.zeros(len(f)+1,'bool')
 wire=ctypes.CDLL('./work/see.so').see
 ptr=lambda a:ctypes.c_void_p(a.ctypes.data)
 def render(yaw,el,R,H,width,center):
  yaw,el=map(radians,[yaw,el]);x=A([cos(yaw),sin(yaw),0]);d=A([-sin(yaw),cos(yaw),0]);v=cos(el)*Z-sin(el)*d;d=cos(el)*d+sin(el)*Z
  pos=np.ascontiguousarray((p-center)@A([x,v,d]).T*(R/width)+[R*.5,H*.5,0],'f')
  depth=np.full((H,R),1.e7,'f');idx=np.full((H,R),-1,'i');wire(R,H,ptr(pos),len(f),ptr(f),ptr(idx),ptr(depth))
  flat[idx]=True
 for k in range(40):
  v=np.arcsin(2*(k+.5)/40-1)*180/pi
  render(137.508*k,v,732,1110,502,[0,0,381])
 for k in range(48):
  v=np.arcsin(2*(k+.5)/48-1)*180/pi
  render(137.508*k+5,v,520,520,131,[0,0,62])
 seen=np.zeros(n,'bool');seen[faces[flat[begin:ends]]]=True
 def keep(i):
  if seen[i]:return True
  center=P[K[i]].mean(0)
  x,y,z=center
  if z<95:return False
  if z>634:return False
  if z<135:return True
  if z<246:return True
  if abs(x)>118:return True
  if z<305:return True
  if z<370 and abs(x)>55:return False
  return True
 P=A(q)
 show=np.array([keep(i) for i in range(n)])
 print('Total shell triangles',counts.sum(),'visible',counts[seen].sum(),'kept',counts[show].sum())
 # one row guard band at edges of potentially mobile patches
 verts=np.zeros(len(q),'bool')
 for i in np.where(show)[0]:verts[K[i]]=True
 for i in np.where(~show)[0]:
  if np.count_nonzero(verts[K[i]])>=3:show[i]=True
 take=np.nonzero(show)[0]
 needed=np.zeros(len(q),'bool')
 for i in take:needed[K[i]]=True
 shift=np.cumsum(needed)-1
 parts['Ink']=[[q[i] for i in np.where(needed)[0]], [shift[K[i]].tolist() for i in take],[t[i] for i in take],[w[i] for i in np.where(needed)[0]]]
 print('Final count',len(f)-counts[~show].sum())
if __name__=='__main__':
 p=pickle.load(open('work/geo.bin','rb'));optimize(p)
