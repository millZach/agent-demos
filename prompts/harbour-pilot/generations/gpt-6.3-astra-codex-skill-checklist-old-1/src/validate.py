import json,struct,io
import numpy as np
from scipy.spatial.transform import Rotation
from PIL import Image
from pathlib import Path
data=Path('final/pilot.glb').read_bytes()
magic,version,length=struct.unpack_from('<4sII',data)
assert magic==b'glTF' and version==2 and length==len(data)
end=20+struct.unpack_from('<I',data,12)[0]
g=json.loads(data[20:end])
buf=memoryview(data)[end+8:]
def view(i):
    v=g['bufferViews'][i];a=v.get('byteOffset',0)
    return buf[a:a+v['byteLength']]
def acc(i):
    a=g['accessors'][i]
    b=view(a['bufferView'])
    dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
    n={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[a['type']]
    vals=np.frombuffer(b,dtype=dtype,count=a['count']*n,offset=a.get('byteOffset',0)).reshape(-1,n)
    assert np.isfinite(vals).all()
    return vals
assert len(g['materials'])==1 and len(g['skins'])==1 and len(g['animations'])==1
for im in g['images']:
    b=view(im['bufferView'])
    pic=Image.open(io.BytesIO(b))
    print(im['name'],pic.size)
    assert pic.size==(2048,2048) and pic.mode=='RGB'
    original=np.asarray(Image.open('work/'+im['name']+'.png'))
    assert np.max(np.abs(np.asarray(pic).astype('i')-original))==0
assert len(g['images'])==3
clip=g['animations'][0]
skin=g['skins'][0]
J=skin['joints'];bind=acc(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
print('Animation',clip['name'],len(J),'joints')
assert len(J)==66 and clip['name']=='Walk'
N=g['nodes']
def rep(x):return np.repeat(np.array(x)[None,:],25,axis=0)
props=[{'translation':rep(n.get('translation',[0,0,0])),'scale':rep(n.get('scale',[1,1,1])),'rotation':rep(n.get('rotation',[0,0,0,1]))} for n in N]
for chan in clip['channels']:
    sampler=clip['samplers'][chan['sampler']];target=chan['target']
    frames=acc(sampler['input']).ravel();values=acc(sampler['output'])
    assert frames[0]==0 and frames[-1]==1 and np.max(np.abs(values[0]-values[-1]))<.0001
    assert len(frames) in (2,25)
    if len(frames)==2:values=rep(values[0])
    props[target['node']][target['path']]=values
T=np.zeros((len(N),25,4,4));T[:,:,3,3]=1
for i,q in enumerate(props):
    T[i,:,:3,3]=q['translation']
    T[i,:,:3,:3]=Rotation.from_quat(q['rotation']).as_matrix()*q['scale'][:,None,:]
def place(i):
    for child in N[i].get('children',[]):
        T[child]=T[i]@T[child];place(child)
for root in g['scenes'][g['scene']]['nodes']:place(root)
A=T[J].transpose(1,0,2,3)@bind
tri=0;total=0
pieces={}
for m in g['meshes']:
    assert len(m['primitives'])==1
    p=m['primitives'][0]
    q={n:acc(i) for n,i in p['attributes'].items()}
    f=acc(p['indices']).reshape(-1,3)
    tri+=len(f)
    points=q['POSITION']
    total+=len(points)
    assert f.max()<len(points)
    corners=points[f]
    areas=np.linalg.norm(np.cross(corners[:,1]-corners[:,0],corners[:,2]-corners[:,0]),axis=1)
    weights=q['WEIGHTS_0'];joint=q['JOINTS_0']
    assert np.max(abs(weights.sum(axis=1)-1))<1e-5 and joint.max()<len(J)
    print(m['name'],len(points),'verts',len(f),'triangles','degenerate',sum(areas<1e-12),'range',np.min(q['TEXCOORD_0']),np.max(q['TEXCOORD_0']))
    if 'targets' in p:
        assert m['extras']['targetNames']==['Blink.L','Blink.R','JawOpen']
        print('Morphs',m['extras']['targetNames'],m.get('weights'))
    pos=np.c_[points,np.ones(len(points))]
    samples=[]
    for mat in A:
        posed=np.einsum('ni,nijk,nk->nj',weights,mat[joint],pos)[:,:3]
        samples.append(posed[:,[0,2,1]]*[1,-1,1])
    pieces[m['name']]=(points[:,[0,2,1]]*[1,-1,1],np.stack(samples))
print(tri,total)
assert tri==49376
import pickle
from scipy.spatial import cKDTree
_,src,atlas=pickle.load(open('work/patterns.bin','rb'))
saved=np.load('work/scene.npy')
begin=0
for name in ['Portrait','Details','Oilskins']:
    rest=np.asarray(src[name]['pts'])*[.0022,.0022,-.0022]+[0,0,822*.0022]
    count=len(rest)
    imported,posed=pieces[name]
    dist,idx=cKDTree(rest).query(imported)
    assert dist.max()<.000005
    delta=np.linalg.norm(posed-saved[:,begin+idx,:],axis=-1)
    print(name,'maximum skinned difference in mm',np.max(delta)*1000, 'over 0.01mm',np.sum(delta>.00001))
    begin+=count
    assert np.max(delta)<.00005
root=next(i for i,n in enumerate(N) if n.get('name')=='Root')
assert np.max(abs(T[root]-T[root,0]))<.000001
for suffix in ('.L','.R'):
    i=next(i for i,n in enumerate(N) if n.get('name')=='Toe'+suffix)
    path=np.roll(T[i,:24,:3,3],0 if suffix=='.L' else -12,axis=0)[2:15]
    path[:,2]+=np.arange(len(path))*.044
    print('Ball',suffix,'vary by mm with matched travel',np.ptp(path,axis=0)*1000)
    assert np.max(np.ptp(path,axis=0))<.00001
