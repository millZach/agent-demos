# q and -q are the same rotation. Keep keys on one hemisphere to support
# players that linearly blend the four components without a sign check.
import struct,json
def continuous(path):
    raw=bytearray(open(path,'rb').read())
    jslen=struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:20+jslen])
    start=20+jslen+8
    for anim in g['animations']:
        for chan in anim['channels']:
            if chan['target']['path']!='rotation':continue
            idx=anim['samplers'][chan['sampler']]['output']
            a=g['accessors'][idx]
            view=g['bufferViews'][a['bufferView']]
            assert a['componentType']==5126 and a['type']=='VEC4' and view.get('byteStride',16)==16
            off=start+view.get('byteOffset',0)+a.get('byteOffset',0)
            keys=np.frombuffer(raw,'<f4',count=4*a['count'],offset=off).reshape(-1,4)
            for i in range(1,len(keys)):
                if np.dot(keys[i-1],keys[i])<0:keys[i]*=-1
            assert np.allclose(keys[0],keys[-1])
    with open(path,'wb') as f:f.write(raw)
continuous(out+'gecko.glb')
