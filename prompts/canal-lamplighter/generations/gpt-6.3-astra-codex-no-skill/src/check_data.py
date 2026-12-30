exec(open("inspect_asset.py").read())
assert len(D['skins'])==1 and len(D['skins'][0]['joints'])==64
assert len(D['meshes'])==1 and len(D['images'])==1 and len(D['materials'])==2 and 'bufferView' in D['images'][0]
assert 'uri' not in D['buffers'][0] and not D.get('extensionsRequired')
for primitive in D['meshes'][0]['primitives']:
    attrs=primitive['attributes'];v=get(attrs['POSITION']);j=get(attrs['JOINTS_0']);w=get(attrs['WEIGHTS_0'])
    n=get(attrs['NORMAL']);uv=get(attrs['TEXCOORD_0'])
    assert np.allclose(w.sum(1),1,atol=1e-5) and w.min()>=0 and j.max()<64
    assert np.isfinite(v).all() and np.isfinite(n).all() and np.isfinite(uv).all()
    assert np.allclose(np.linalg.norm(n,axis=1),1,atol=.0001)
    tri=get(primitive['indices']).reshape(-1,3)
    assert tri.max()<len(v)
    va,vb,vc=v[tri[:,0]],v[tri[:,1]],v[tri[:,2]]
    area=np.linalg.norm(np.cross(vb-va,vc-va),axis=1)*.5
    print('degenerate triangles',sum(area<1e-15),'of',len(tri),'min area',area.min())
assert sum(get(p['indices']).size for p in D['meshes'][0]['primitives'])==42984*3
assert {ani['name'] for ani in D['animations']}=={'Walk','Hands'}
for ani in D['animations']:
    for ch in ani['channels']:
        sp=ani['samplers'][ch['sampler']];x=get(sp['input'])[:,0];y=get(sp['output'])
        assert np.all(np.diff(x)>0) and np.isfinite(y).all()
        if ani['name']=='Hands' and np.ptp(y,axis=0).max()>1e-4:
            assert x[0]==0 and abs(x[-1]-3)<1e-6
            for first,last in [(0,12),(20,32),(40,52),(60,72)]:
                sub=y[(x>=first/24.-1e-5)&(x<=last/24.+1e-5)]
                assert len(sub)>=2 and abs(sub-sub[0]).max()<1e-6
        if ani['name']=='Walk':assert abs(y[-1]-y[0]).max()<1e-5
print("GLB payload checks PASS")
