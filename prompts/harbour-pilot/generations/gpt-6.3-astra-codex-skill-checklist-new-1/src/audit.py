import struct,json,numpy as np,sys
with open(sys.argv[1],'rb') as f:
 f.seek(12)
 n,t=struct.unpack('<II',f.read(8))
 j=json.loads(f.read(n))
 length,t=struct.unpack('<II',f.read(8))
 raw=f.read()
 assert len(raw)==length
def get(i):
 a=j['accessors'][i]
 if 'bufferView' not in a:return
 v=j['bufferViews'][a['bufferView']]
 d=np.dtype({5121:'u1',5123:'u2',5125:'u4',5126:'f4'}[a['componentType']])
 shape=a['count'],{'VEC4':4,'VEC3':3,'VEC2':2,'SCALAR':1,'MAT4':16}[a['type']]
 ar=np.ndarray(shape,d,buffer=raw,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',d.itemsize*shape[1]),d.itemsize))
 assert np.isfinite(ar).all()
 return ar
for i in range(len(j['accessors'])):get(i)
tri=vert=0
for m in j['meshes']:
 for p in m['primitives']:
    assert p['material']==0
    a=p['attributes']
    P=get(a['POSITION']);N=get(a['NORMAL']);T=get(a['TANGENT']);I=get(p['indices']).reshape(-1,3);W=get(a['WEIGHTS_0']);J=get(a['JOINTS_0'])
    assert np.max(abs(W.sum(1)-1))<1e-5
    assert J.max()<len(j['skins'][0]['joints'])
    ar=np.linalg.norm(np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]),axis=1)
    print(m['name'],len(P),len(I),'area<1e-12',sum(ar<1e-12),'normal min',np.linalg.norm(N,axis=1).min(),'tangent min',np.linalg.norm(T[:,:3],axis=1).min(),m.get('extras',''))
    tri+=len(I);vert+=len(P)
for a in j['animations']:
    endpoints=[]
    for s in a['samplers']:
        keys=get(s['input']);vals=get(s['output'])
        assert np.diff(keys[:,0]).min()>0
        endpoints.append(np.max(abs(vals[-1]-vals[0])))
    print(a['name'],len(keys),keys[0],keys[-1],'first/last',np.max(endpoints))
print('totals',tri,vert,len(j['skins'][0]['joints']),len(j['materials']),len(j['images']))
