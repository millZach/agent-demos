import numpy as np,pickle,json
from scipy.spatial import cKDTree
with open('fruit.bin','rb') as fp:d=pickle.load(fp)
ids=d['ids']
axis=d['axis'][ids]
cross=np.cross(axis,d['base'])
line=axis*np.sum(axis*d['base'],axis=1,keepdims=True)
base=d['base']-line
kind=d['kind'];fixed=d['fixed']
def check(f):
    ix=f-343
    v=d['pos'][ix]
    ang=d['rot'][ix][ids,None]
    q=v[ids]+base*np.cos(ang)+line+cross*np.sin(ang)
    bounds=np.full(len(v),500.)
    np.minimum.at(bounds,ids,q[:,2])
    contained=(np.abs(q[:,0])<.145)&(np.abs(q[:,1])<.138)&(q[:,2]<1.172)
    in_bowl=(np.abs(v[:,0])<.278)&(np.abs(v[:,1])<.2)&(bounds>1.19)&(bounds<1.44)
    fly=np.where((bounds>.015)&~fixed&~in_bowl&(kind<2))[0]
    print(f,'min Z',np.round([bounds[kind==k].min() for k in range(6)],4),
        'post penetration',np.unique(ids[contained & (kind[ids]<2)]),'airborne',len(fly),'worst',np.round(np.sort(bounds[(~fixed)&(kind<2)])[-5:],3))
    return fly
for f in [353,390,426,436,444,453,459,475,491,521,600]:check(f)
assert np.allclose(d['pos'][-2],d['pos'][-1])
assert np.allclose(d['rot'][-2],d['rot'][-1])
print('Final heights at rest',np.percentile(d['pos'][-1,:,2],[5,25,50,75,85,99.]))
print('Furthest xy of large pieces',np.abs(d['pos'][-1,:240,:2]).max(axis=0))

