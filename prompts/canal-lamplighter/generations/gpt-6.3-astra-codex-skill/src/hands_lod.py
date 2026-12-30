# Subdivide the finger circumference and high curvature regions of the CC0 cage.
# Keep existing joint rows, fingertip layout, and a 20-sided wrist.
def adaptive(H):
 v=H['verts'];nf=len(hands.D['faces'])
 f=H['faces'][:nf*4].reshape(nf,4,4);uv=H['uv'][:nf*4].reshape(nf,4,4,2)
 rev=f[0,0,0]>=895
 if rev:f=f[:,:,::-1];uv=uv[:,:,::-1]
 a,b,c,d=np.moveaxis(f,2,0)
 curvature=np.linalg.norm(v[b]-(v[a]+v[np.roll(a,-1,1)])/2,axis=2)
 # prioritize actual changes in silhouette. Never split the seam ring.
 threshold=float(os.getenv('DETAIL','0.16'))
 choose=curvature>threshold
 ring=hands.D['ring']
 choose &= ~(np.isin(a,ring)&np.isin(np.roll(a,-1,axis=1),ring))
 print('curves',np.percentile(curvature,[5,25,50,70,80,90,95]),'rows',np.bincount(choose.sum(axis=1)))
 P,Q=[],[]
 def add(i,j):
  P.append(i[::-1] if rev else i);Q.append(j[::-1] if rev else j)
 for i,cuts in enumerate(choose):
  j=np.nonzero(cuts)[0].tolist()
  ix=[(k,l) for k in range(4) for l in range(2 if cuts[k] else 1)]
  def region(R):
   add([int(f[i,k,t]) for k,t in R],[uv[i,k,t] for k,t in R])
  if not j:region(ix)
  elif len(j)==1:
   k=j[0];region([(k,0),(k,1),((k+3)%4,0)]);region([(k,1),((k+1)%4,0),((k+2)%4,0),((k+3)%4,0)])
  elif len(j)==2 and j[1]-j[0]==2:
   for k in j:region([(k,1),((k+1)%4,0),((k+2)%4,0),((k+2)%4,1)])
  else:
   for k in range(4):
    V0=[(k,0)]
    if cuts[k]:V0.append((k,1))
    V0.append((k,2))
    if cuts[(k-1)%4]:V0.append((k,3))
    if len(V0)>2:region(V0)
    else:
     # uncut corner flanked by two uncut edges
     pass
    if not cuts[k]:region([(k,0),((k+1)%4,0),(k,2)])
 # stitch arm to every other point (original vertices in first ring)
 rows=H['faces'][nf*4:].reshape(-1,40,4);ruv=H['uv'][nf*4:].reshape(-1,40,4,2)
 if rev:rows=rows[:,:,::-1];ruv=ruv[:,:,::-1]
 first=int(rows[0,0,0]>=895)
 narm=0
 for R,T in zip(rows,ruv):
  for j in range(first,40,2):
   nxt=(j+1)%40;q=[R[j,0],R[nxt,1],R[nxt,2],R[j,3]]
   tt=np.array([T[j,0],T[nxt,1],T[nxt,2],T[j,3]])
   if np.ptp(tt[:,0])>.5:tt[tt[:,0]<.5,0]=0;tt[tt[:,0]>.5,0]=0
   add(q,tt);narm+=1
 used=np.unique([k for row in P for k in row]);lookup={k:i for i,k in enumerate(used)}
 H['verts']=v[used];H['weights']={n:v[used] for n,v in H['weights'].items()}
 H['faces']=[[lookup[k] for k in r] for r in P];H['uv']=Q;H['arm_faces']=narm
 return H

