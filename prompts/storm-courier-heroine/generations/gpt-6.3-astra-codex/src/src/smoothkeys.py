# Normalize quaternion signs for players that do not take the shortest path.
import struct,json,numpy as np
path='final/heroine.glb'
blob=bytearray(open(path,'rb').read())
n=struct.unpack_from('<I',blob,12)[0]
g=json.loads(blob[20:20+n].decode())
anim=g['animations'][0]
for chan in anim['channels']:
    if chan['target']['path']!='rotation':continue
    item=g['accessors'][anim['samplers'][chan['sampler']]['output']]
    buf=g['bufferViews'][item['bufferView']]
    assert item['type']=='VEC4' and item['componentType']==5126 and not buf.get('byteStride')
    assert 'min' not in item and 'max' not in item
    pos=28+n+buf.get('byteOffset',0)+item.get('byteOffset',0)
    ks=np.frombuffer(blob,dtype='<f4',count=item['count']*4,offset=pos).reshape(-1,4)
    for i in range(1,len(ks)):
        if ks[i-1].dot(ks[i])<0:ks[i]*=-1
    assert np.allclose(ks[0],ks[-1])
open(path,'wb').write(blob)
