"""Verification of embedded GLB data and playback, independent of the exporter."""
import struct,json,io,sys,os
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from PIL import Image
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(base)
path='final/gecko.glb' if 'final' in sys.argv else 'checks/gecko.glb'
with open(path,'rb') as inp:
    head,version,blen=struct.unpack('<4sII',inp.read(12))
    assert (head,version,blen)==(b'glTF',2,os.stat(path).st_size)
    ln,ty=struct.unpack('<I4s',inp.read(8));g=json.loads(inp.read(ln))
    ln,ty=struct.unpack('<I4s',inp.read(8));buff=inp.read(ln)
def bv(k):
    v=g['bufferViews'][k];offset=v.get('byteOffset',0)
    return memoryview(buff)[offset:offset+v['byteLength']]
def acc(k):
    a=g['accessors'][k]
    typ={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]
    sz={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4,'MAT4':16}[a['type']]
    arr=np.frombuffer(bv(a['bufferView']),dtype=typ,count=a['count']*sz,offset=a.get('byteOffset',0)).reshape(a['count'],sz)
    assert np.isfinite(arr).all()
    return arr
assert not any('uri' in v for v in g['images']+g['buffers'])
assert len(g['animations'])==len(g['skins'])==len(g['images'])==1
assert len(g['materials'])==2 and len(g['meshes'])==3
assert 'cameras' not in g and not g.get('extensionsRequired')
im=Image.open(io.BytesIO(bv(g['images'][0]['bufferView'])))
print('Embedded',im.size,im.mode,im.format,'•',blen,'bytes total')
im.verify()
nodes=g['nodes'];sk=g['skins'][0];joints=sk['joints'];N=len(joints)
inv=acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
jnames=[nodes[i]['name'] for i in joints]
print('Joint count',N,jnames)
assert not any(' IK' in n or 'Pole' in n for n in jnames)
assert 'Root' in jnames
meshes=[];nf=nv=0
for me in g['meshes']:
    for p in me['primitives']:
        assert p.get('mode',4)==4
        attrs={k:acc(v) for k,v in p['attributes'].items()}
        ind=acc(p['indices']).reshape(-1,3)
        vs=attrs['POSITION'];js=attrs['JOINTS_0'];ws=attrs['WEIGHTS_0'];ns=attrs['NORMAL']
        assert len(ind)>0 and ind.min()>=0 and ind.max()<len(vs)
        assert ws.min()>=0 and int(js.max())<N and np.allclose(ws.sum(axis=1),1,atol=1e-6)
        assert ws.shape[1]==4 and 'WEIGHTS_1' not in attrs
        assert np.max(abs(np.linalg.norm(ns,axis=1)-1))<.001
        assert attrs['TEXCOORD_0'].min()>=0 and attrs['TEXCOORD_0'].max()<=1
        p0,p1,p2=vs[ind.T]
        area=np.linalg.norm(np.cross(p1-p0,p2-p0),axis=1)/2
        print(me['name'],'vertices',len(vs),'triangles',len(ind),'tiny',np.sum(area<1e-11),'influences',np.sum(ws>0,axis=1).max())
        assert area.min()>1e-11
        assert not g['materials'][p['material']].get('doubleSided',False)
        nf+=len(ind);nv+=len(vs)
        meshes.append((me['name'],np.c_[vs,np.ones(len(vs))],js,ws))
print('total',nv,'render vertices',nf,'triangles')
anim=g['animations'][0]
assert anim['name']=='Walk'
chans={}
for c in anim['channels']:
    sampler=anim['samplers'][c['sampler']]
    t=acc(sampler['input']).flatten()
    assert len(t)==33 and np.allclose(t,np.arange(33)/30)
    assert sampler.get('interpolation','LINEAR')=='LINEAR'
    vals=acc(sampler['output'])
    target=c['target']
    assert np.max(np.abs(vals[0]-vals[-1]))<2e-5
    if target['path']=='rotation':
        assert np.allclose(np.linalg.norm(vals,axis=1),1,atol=1e-6)
        dots=np.sum(vals[1:]*vals[:-1],axis=1)
        if dots.min()<.9:print(nodes[target['node']]['name'],'hemisphere',dots.min(),np.abs(dots).min())
        assert dots.min()>.9
    chans[target['node'],target['path']]=vals
print(anim['name'],len(chans),'channels, duration',t[-1])
parents={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}
def positions(frame):
    worlds={}
    def trx(i):
        if i in worlds:return worlds[i]
        n=nodes[i]
        def tr(k,default):
            arr=chans.get((i,k))
            if frame<0 or arr is None:return n.get(k,default)
            return arr[frame]
        loc=np.eye(4)
        loc[:3,:3]=Rotation.from_quat(tr('rotation',[0,0,0,1])).as_matrix()@np.diag(tr('scale',[1,1,1]))
        loc[:3,3]=tr('translation',[0,0,0])
        worlds[i]=trx(parents[i])@loc if i in parents else loc
        return worlds[i]
    displ=np.stack([trx(k) for k in joints])@inv
    if frame==-1:assert np.allclose(displ,np.eye(4),atol=3e-6)
    points=[]
    for name,vs,js,ws in meshes:
        pp=np.einsum('ijk,ik->ij',np.einsum('iakl,ia->ikl',displ[js],ws),vs)
        points.append(pp[:,[0,2,1]]*np.array([1,-1,1]))
    return np.concatenate(points)
bind=positions(-1)
print('Rest bounds',bind.min(axis=0),bind.max(axis=0))
allpts=np.stack([positions(fr) for fr in range(33)])
print('Loop max deltas',np.nanmax(abs(allpts[-1]-allpts[0])),'range zmin',np.min(allpts[:,:,2]),np.max(np.min(allpts[:,:,2],axis=1)))
assert np.max(abs(allpts[-1]-allpts[0]))<1e-6 and np.min(allpts[:,:,2])>-.00001
for side in ['L','R']:
    for end in ['Fore','Hind']:
        js=''.join([end,'toes.',side])
        ids=np.concatenate([(jj[np.arange(len(jj)),np.argmax(ww,axis=1)]==jnames.index(js)) for _,_,jj,ww in meshes])
        ids &= bind[:,2]<.00002
        st=(0 if side=='L' else 16)+(0 if end=='Fore' else -19)
        pts=allpts[(st+np.arange(21))%32][:,ids,:].copy()
        pts[:,:,1]-=np.arange(len(pts))[:,None]*.1968/32
        err=np.max(np.ptp(pts,axis=0))
        print(js,'plant points',ids.sum(),'slip',round(err*1e6,3),'microns','swing clearance',round(1000*allpts[:,ids,2].min(axis=1).max(),3),'mm')
        assert err<.000005
if 'compare' in sys.argv:
    for k in ('source','roundtrip'):
        source=np.load('checks/'+k+'.npy')
        diff=max(max(cKDTree(a).query(b)[0].max(),cKDTree(b).query(a)[0].max()) for a,b in zip(source,allpts))
        print(k,'all frames, max point distance',diff)
        assert diff<.00002
print('PASS')
