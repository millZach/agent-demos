from review import *
from scipy.spatial import cKDTree
from collections import defaultdict
used=np.unique(T)
tags=np.array(model['tags'])
mat=np.array([g['mat'] for g in G]);cat=np.array([g['cat'] for g in G])
fi=np.array([F[k][2] for k in I[:,0]])
def gather(names):
    return np.unique(T[np.isin(mat[fi],names)])
def group(ids):
    return np.unique(T[ids])
def signed(X,tri,pt):
    tr=X[tri]
    center=tr.mean(1)
    g0=cKDTree(center)
    _,indices=g0.query(pt,k=20)
    q=pt[:,None,:]
    a,b,c=tr[indices].transpose(2,0,1,3)
    normal=unit(np.cross(b-a,c-a))
    dists=[]
    for u,v in [(a,b),(b,c),(c,a)]:
        e=v-u
        f=np.clip(((q-u)*e).sum(2)/np.maximum(1.e-8,(e*e).sum(2)),0,1)
        dists.append(np.linalg.norm(q-u-e*f[...,None],axis=-1))
    delta=((q-a)*normal).sum(2)
    ok=np.minimum.reduce([(np.cross(v-u,q-u)*normal).sum(2) for u,v in [(a,b),(b,c),(c,a)]])>=0
    dists.append(np.where(ok,np.abs(delta),1.e6))
    best=np.minimum.reduce(dists)
    return np.min(best,axis=1)*np.sign(delta[np.arange(len(q)),np.argmin(best,axis=1)])
if __name__=='__main__':
    data=np.load('art/checkb.npy')
    verts=np.tile(V,(len(data)+1,1,1));verts[1:,used]=data
    body=T[np.isin(mat[fi],['skin','face'])]
    bases={m:gather([m]) for m in ['sash','keeper','belt','cloth','plate','leather','boss','wart','spot','nail','lock','ear','brow','nose','tusk']}
    bases.update({m:np.where(tags==m)[0] for m in ['Lantern','Keys','Guard']})
    for j in [0,1,7,10,15,19,23,28,33]:
        print('pose',j)
        X=verts[j]
        if j==0:
            for m in ['wart','spot','nail','ear','brow','tusk']:
                far=[]
                for kk in np.where(mat==m)[0]:
                    ii=group(fi==kk)
                    d=signed(X,body,X[ii])
                    if min(d)>.01:far.append([kk,round(float(min(d)),1)])
                print(m,'free',far)
        for m,idx in bases.items():
            if j and m not in ('plate','sash','belt','leather','cloth','boss','Lantern','Keys','Guard'):continue
            d=signed(X,body,X[idx])
            print(m,'min/med/max',np.round(np.percentile(d,[0,50,100]),1),'penetration >2',np.sum(d<-2),'of',len(d), 'loc',X[idx[np.argmin(d)]].round() if min(d)<-2 else '')
        c=T[mat[fi]=='cloth']
        for name in ['Keys','Lantern']:
            idx=bases[name];d=signed(X,c,X[idx])
            print(name,'to skirt',np.percentile(d,[0,5,50,90,100]).round(1))

