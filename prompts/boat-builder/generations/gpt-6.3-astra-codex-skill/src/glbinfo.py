import json,struct,os,sys,numpy as np
fn=sys.argv[1] if len(sys.argv)>1 else 'final/woman.glb'
with open(fn,'rb') as fp:
    magic,version,sz,n,_=struct.unpack('<5I',fp.read(20));g=json.loads(fp.read(n));assert magic==0x46546c67 and version==2 and sz==os.path.getsize(fn)
    nb,sig=struct.unpack('<2I',fp.read(8));data=fp.read(nb)
def acc(i):
    a=g['accessors'][i];buf=g['bufferViews'][a['bufferView']];n=a['count'];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    d={5120:'int8',5121:'uint8',5122:'int16',5123:'uint16',5125:'uint32',5126:'float32'}[a['componentType']]
    return np.frombuffer(data,d,n*k,offset=buf.get('byteOffset',0)+a.get('byteOffset',0)).reshape(n,k)
if __name__=='__main__':
    print('MiB',round(sz/2**20,2))
    print('Scenes',len(g['scenes']),'skins',len(g['skins']),'joints',len(g['skins'][0]['joints']),'embedded images',sum('bufferView' in i for i in g['images']))
    for m in g['materials']:
        print(m['name'],[n for n in m if n!='name'],list(m['pbrMetallicRoughness']))
    tris=0;prim=0;verts=0;deg=0;weighted=0;invalid=0
    for m in g['meshes']:
        for p in m['primitives']:
            prim+=1;assert p.get('mode',4)==4
            f=acc(p['indices']).reshape(-1,3);atts={k:acc(i) for k,i in p['attributes'].items()};v=atts['POSITION'];w=atts['WEIGHTS_0']
            assert f.max()<len(v)
            assert np.isfinite(v).all()
            a,b,c=v[f].transpose(1,0,2)
            area=np.linalg.norm(np.cross(b-a,c-a),axis=1)
            deg+=np.sum(area<1.e-12)
            tris+=len(f);verts+=len(v)
            weighted=max(weighted,(w>1.e-5).sum(axis=1).max());invalid+=(abs(w.sum(1)-1)>1e-5).sum()
    print('triangles',tris,'vertices',verts,'degenerate',deg,'primitives',prim,'max weights',weighted,'bad sums',invalid)
    for a in g['animations']:
        t0=1.e6;t1=0;maxchange=0
        for sm in a['samplers']:
            t=acc(sm['input']).flatten();o=acc(sm['output']);t0=min(t0,t.min());t1=max(t1,t.max())
            assert np.isfinite(o).all()
            maxchange=max(maxchange,np.max(abs(o[0]-o[-1])))
        print(a['name'],'seconds',t0,t1,'at 24 fps',round((t1-t0)*24,2),'channels',len(a['channels']),'endpoint error',maxchange)
