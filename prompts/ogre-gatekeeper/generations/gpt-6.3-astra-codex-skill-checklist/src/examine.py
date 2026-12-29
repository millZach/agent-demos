import json,struct,numpy as np,os
from collections import Counter
f=open('final/ogre.glb','rb')
header=f.read(12)
size,m=struct.unpack('<ii',f.read(8));j=json.loads(f.read(size))
size,m=struct.unpack('<ii',f.read(8));buf=f.read(size)
def acc(i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];n=a['count'];ch={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[a['type']]
    fmt={5120:'b',5121:'B',5122:'h',5123:'H',5125:'I',5126:'f'}[a['componentType']]
    return np.ndarray((n,ch),dtype=fmt,buffer=buf,offset=v.get('byteOffset',0)+a.get('byteOffset',0))
ps=[p for mesh in j['meshes'] for p in mesh['primitives']]
print('material',j['materials'])
print('meshes',len(j['meshes']),'primitives',len(ps),'triangles',sum(len(acc(p['indices']))//3 for p in ps))
print('skin joints',len(j['skins'][0]['joints']),'ngroups',len(j['nodes']))
for p in ps:
    a=p['attributes']
    print('attributes',a)
    v,w=acc(a['POSITION']),acc(a['WEIGHTS_0'])
    print('vert count',len(v),'weights',w.sum(1).min(),w.sum(1).max(),w.min(),w.max(),'bounds',v.min(0),v.max(0))
    t=acc(p['indices']).reshape(-1,3)
    areas=np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)
    print('zero areas',sum(areas<1e-11),'nonfinite',sum(np.count_nonzero(~np.isfinite(acc(i))) for i in a.values()))
for i in j['images']:
    print(i,'bytes',j['bufferViews'][i['bufferView']]['byteLength'])
for a in j['animations']:
    t=[acc(s['input']) for s in a['samplers']]
    print(a['name'],len(a['channels']),'tracks',Counter((float(u.min()),float(u.max()),len(u)) for u in t))
    print('first-last error',max(np.max(np.abs(acc(s['output'])[0]-acc(s['output'])[-1])) for s in a['samplers']))
print('extensions',j.get('extensionsUsed'))

