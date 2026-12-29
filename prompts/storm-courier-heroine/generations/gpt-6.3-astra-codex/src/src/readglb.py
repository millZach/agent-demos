import struct,json,numpy as np
from collections import Counter
def read(f):
    data=open(f,'rb').read()
    magic,version,n,jsize,jtype=struct.unpack_from('<4sIII4s',data,0)
    assert magic==b'glTF' and n==len(data) and version==2
    g=json.loads(data[20:20+jsize])
    tail=data[28+jsize:]
    def array(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
        dt={5121:'B',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        assert not v.get('byteStride')
        return np.frombuffer(tail,dtype=dt,offset=v['byteOffset']+a.get('byteOffset',0),count=a['count']*size).reshape(-1,size)
    print('GLB',len(data),'bytes',len(g['meshes']),'meshes',len(g['skins']),'skins',len(g['materials']),'materials')
    print(g['materials'])
    for im in g['images']:
        assert im.get('uri')==None
        view=g['bufferViews'][im['bufferView']]
        print('atlas',im['mimeType'],struct.unpack_from('>II',tail,view['byteOffset']+16))
    print('skeleton',len(g['skins'][0]['joints']),'bones')
    for me in g['meshes']:
        for p in me['primitives']:
            attr=p['attributes'];idx=array(p['indices']).reshape(-1,3)
            v=array(attr['POSITION'])
            assert idx.min()>=0 and idx.max()<len(v)
            assert np.isfinite(v).all()
            weights=array(attr['WEIGHTS_0'])
            assert np.max(abs(weights.sum(axis=1)-1))<1.e-5 and weights.min()>=0
            assert array(attr['JOINTS_0']).max()<len(g['skins'][0]['joints'])
            a,b,c=v[idx].transpose(1,0,2)
            areas=np.linalg.norm(np.cross(b-a,c-a),axis=1)
            normals=array(attr['NORMAL'])
            print('Geometry',len(v),'verts',len(idx),'triangles',v.min(0),v.max(0))
            print('size',v.max(0)-v.min(0),'max influences',(weights>0).sum(axis=1).max(),'zero tris',(areas<1.e-13).sum(),'bad normals',(np.abs(np.linalg.norm(normals,axis=1)-1)>1.e-3).sum())
    for a in g['animations']:
        print('Clip',a['name'],len(a['channels']),'channels')
        counts=Counter()
        worst=0;move=0
        for c in a['channels']:
            sp=a['samplers'][c['sampler']]
            tm=array(sp['input']);val=array(sp['output'])
            assert np.isfinite(val).all()
            worst=max(worst,float(np.max(abs(val[-1]-val[0]))))
            move=max(move,float(np.max(abs(val-val[0]))))
            counts[(len(tm),round(float(tm[0,0]),5),round(float(tm[-1,0]),5))]+=1
        print(counts,'seam max',worst,'motion',move)
        assert worst<1.e-5 and move>.01
    assert len(g['animations'])==1
    return g
if __name__=='__main__':read('final/heroine.glb')
