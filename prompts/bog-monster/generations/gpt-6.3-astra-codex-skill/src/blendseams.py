# Bring neighbouring chart edges into registration on the hide and digits.
from collections import defaultdict
def stitch():
 half=tuple('arm leg hand foot finger thumb toe'.split())
 skin=half+('torso','face','chin')
 edges={}; pairs=[]
 for c,f,uv in F:
  name=C[c][0]
  if name not in skin:continue
  x,y,w,h=rect[c]
  if name in half and P[f,0].mean()<0:continue
  for j,b in enumerate(f):
   a=f[j-1]
   edge=(a,b) if a<b else (b,a)
   sample=(uv[j-1],uv[j]) if a<b else (uv[j],uv[j-1])
   prev=edges.get(edge)
   if prev is None:edges[edge]=(c,sample);continue
   if prev[0]==c and prev[1]==sample:continue
   pairs.append((prev,(c,sample)))
 items=defaultdict(list)
 def pix(q):
  c,u=q;x,y,w,h=rect[c]
  return np.array(u)*[w-1,h-1]+[x,y]
 for a,b in pairs:
  loc=np.array([pix(a),pix(b)])
  n=round(max(np.linalg.norm(loc[:,1]-loc[:,0],axis=1))*1.7)
  if n==0:continue
  xy=np.linspace(loc[:,0],loc[:,1],n+1,axis=1)
  for i,c in enumerate([a[0],b[0]]):items[c].append(xy[[i,1-i]])
 for target in (rgb,orm):
  src=target.copy()
  for c,pts in items.items():
   x,y,w,h=rect[c]
   xy=np.concatenate(pts,axis=1)
   colors=np.stack([nd.map_coordinates(ch,xy[:,:,::-1].transpose(2,0,1),order=1,mode='nearest') for ch in src.transpose(2,0,1)],axis=-1).astype('f')
   delta=.5*(colors[1]-colors[0])
   ix,iy=(np.rint(xy[0]).astype(int)-[x,y]).T
   amount=np.zeros((h,w),'f');df=np.zeros((h,w,3),'f')
   np.add.at(df,(iy,ix),delta);np.add.at(amount,(iy,ix),1.)
   d,near=nd.distance_transform_edt(amount==0,return_indices=True)
   bias=nd.gaussian_filter(df,(2.45,2.45,0))/np.maximum(1e-6,nd.gaussian_filter(amount,2.45))[...,None]
   fine=nd.gaussian_filter(df,(.63,.63,0))/np.maximum(1e-6,nd.gaussian_filter(amount,.63))[...,None]
   broad,detail=bias[tuple(near)],fine[tuple(near)]
   correction=scalar(np.exp(-d*d/31))*broad+scalar(np.exp(-d*d/2.1))*(detail-broad)
   out=np.clip(np.rint(src[y:y+h,x:x+w].astype('f')+correction),0,255).astype('uint8')
   target[y-pad:y+h+pad,x-pad:x+w+pad]=np.pad(out,((pad,pad),(pad,pad),(0,0)),mode='edge')
 print('blended',len(items),'charts via',len(pairs),'seams',flush=True)
stitch()
