import struct,json,sys,numpy as np
from PIL import Image
import io
f=open('final/pilot.glb','rb').read()
assert f[:4]==b'glTF' and struct.unpack('<I',f[8:12])[0]==len(f)
n=struct.unpack('<I',f[12:16])[0]
j=json.loads(f[20:20+n])
binary=f[n+28:]
def get(i):
    v=j['bufferViews'][i]
    return memoryview(binary)[v.get('byteOffset',0):][:v['byteLength']]
def acc(i):
    a=j['accessors'][i]
    b=get(a['bufferView'])
    dtype={5126:'f',5123:'H',5121:'B',5125:'I'}[a['componentType']]
    return np.frombuffer(b,dtype=dtype,offset=a.get('byteOffset',0)).reshape((a['count'],-1))
print('file',len(f))
print('skins',[(s.get('name'),len(s['joints'])) for s in j['skins']])
print('materials',j['materials'])
for im in j['images']:
    dat=get(im['bufferView'])
    print(im.get('name'),len(dat),Image.open(io.BytesIO(dat)).size,im['mimeType'])
print('animations',[(a['name'],len(a['channels'])) for a in j['animations']])
for anim in j['animations']:
    err=0;maxT=0
    for s in anim['samplers']:
        y=acc(s['output']);x=acc(s['input'])
        err=max(err,float(abs(y[0]-y[-1]).max()))
        maxT=max(maxT,float(x[-1,0]))
    print('animation end',maxT,'max delta',err)
count=0
for m in j['meshes']:
    print('mesh',m['name'],m.get('extras'))
    for p in m['primitives']:
        f=acc(p['indices']).reshape(-1,3)
        count+=len(f)
        attrs={k:acc(v) for k,v in p['attributes'].items()}
        v=attrs['POSITION']
        n=attrs['NORMAL']
        w=attrs['WEIGHTS_0']
        print(len(f),'tris',len(v),'verts',list(attrs),'wt sum',abs(w.sum(axis=1)-1).max(),'unweighted',sum(w.sum(axis=1)==0))
        vv=v[f]
        flags=np.linalg.norm(np.cross(vv[:,1]-vv[:,0],vv[:,2]-vv[:,0]),axis=1)
        print('Area min/max',flags.min(),flags.max(),'zero area',sum(flags<1e-12),'nan',np.isnan(v).sum(),'invalid normals',sum(np.linalg.norm(n,axis=1)<.5))
        print('bounds',v.min(axis=0),v.max(axis=0))
print('total triangles',count)
