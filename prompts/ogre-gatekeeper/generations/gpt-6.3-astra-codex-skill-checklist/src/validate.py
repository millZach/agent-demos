from inspect_bind import *
from collections import Counter
import hashlib
edges=defaultdict(list)
for f,_,gi in F:
    for a,b in zip(f,f[1:]+f[:1]):edges[min(a,b),max(a,b)].append((a<b,G[gi]['mat']))
print('Topology',Counter(len(x) for x in edges.values()))
print('open on',Counter(e[0][1] for e in edges.values() if len(e)==1))
print('flips',sum(len(x)==2 and x[0][0]==x[1][0] for x in edges.values()))
assert all(len(x)==2 and x[0][0]!=x[1][0] or len(x)==1 and x[0][1]=='cloth' for x in edges.values())
d=np.load('art/checkb.npy');b=np.load('art/checkg.npy');rg=np.load('art/restg.npy')
ix=cKDTree(V[used]);diff,j=ix.query(rg)
print('frame arrays',d.shape,b.shape,'max bind',diff.max(),'max anim',abs(b-d[:,j]).max())
dd=np.linalg.norm(b-d[:,j],axis=2)
print('position errors in mm',np.percentile(dd*4,[0,50,97,99,100]))
print('max sole dig mm',4*(b[:,:,2].max()-698))
assert dd.max()<.01
print('loop error mm',np.linalg.norm(b[0]-b[-1],axis=1).max()*4)
print('net animated vertices',np.sum(np.linalg.norm(b[0]-b[10],axis=1)>.01))
print('plant deviation / 24 fps')
for s,off in [(1,0),(-1,18)]:
    ids=np.where((rg[:,0]*s>40)&(rg[:,2]>697.9))[0]
    for i in [0,5,11,16]:
        q=b[(off+i)%36,ids]-b[off,ids]-[0,254*i/36,0]
        print(s,i,np.percentile(np.linalg.norm(q,axis=1)*4,[0,50,95,100]))
for f in ('final/ogre.glb','final/ogre.blend'):
    print(f,os.stat(f).st_size,hashlib.sha256(open(f,'rb').read()).hexdigest())
# proximity of hanging pieces relative to skin in each animation frame
body=T[np.isin(mat[fi],['skin','face'])]
for name in ('Lantern','Keys','Mantle','Guard'):
    ids=np.where(tags==name)[0]
    results=[]
    for frame,p in enumerate(d[:-1]):
        x=V.copy();x[used]=p
        ds=signed(x,body,x[ids])
        results.append([min(ds),np.mean(ds<-.5),sum(ds<-2)])
    print(name,'min/median/max depths',np.round(np.percentile(results,[0,50,100],axis=0),2))
