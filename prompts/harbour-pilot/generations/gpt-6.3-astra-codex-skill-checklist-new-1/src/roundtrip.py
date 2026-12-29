import bpy,sys,os,numpy as np,hashlib,mathutils
from mathutils.kdtree import KDTree
os.chdir('/path/to/pilot')
folder=sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(folder+'/pilot.blend'))
def sample():
    sc=bpy.context.scene
    obs=[o for o in sc.objects if o.type=='MESH' and o.find_armature()]
    rig=obs[0].find_armature()
    assert rig.animation_data.action and rig.animation_data.action.name=='Walk'
    assert len(rig.data.bones)==67
    assert all(len(v.groups) in range(1,5) and abs(sum(g.weight for g in v.groups)-1)<.0001 for o in obs for v in o.data.vertices)
    count=sum(len(f.vertices)-2 for o in obs for f in o.data.polygons)
    frames=[]
    print(len(obs),'skinned meshes',len(rig.data.bones),'bones',count,'triangles',tuple(rig.animation_data.action.frame_range))
    f0=int(rig.animation_data.action.frame_range[0])
    for frame in [-1,0,4,8,13,16,20,24,28,32]:
        rig.data.pose_position='REST' if frame<0 else 'POSE'
        sc.frame_set(f0+max(0,frame))
        dg=bpy.context.evaluated_depsgraph_get()
        arr=[]
        for o in obs:
            e=o.evaluated_get(dg);p=np.empty(len(e.data.vertices)*3,'f')
            e.data.vertices.foreach_get('co',p)
            w=np.array(e.matrix_world)
            arr.append(p.reshape(-1,3)@w[:3,:3].T+w[:3,3])
        frames.append(np.concatenate(arr))
    assert np.max(abs(frames[1]-frames[-1]))<.000001
    print('Bounds at rest',np.ptp(frames[0],axis=0))
    sig=[]
    for im in bpy.data.images:
        if im.type!='IMAGE':continue
        assert im.packed_file and im.size[:]==(2048,2048)
        sig.append(hashlib.sha256(im.packed_file.data).hexdigest()[:16])
    print('Embedded image hashes',sig)
    assert len(sig)==3
    return count,frames,sorted(sig)
cnt,a,aa=sample()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=os.path.abspath(folder+'/pilot.glb'))
cnt2,b,bb=sample()
assert cnt==cnt2
assert aa==bb
for i,(m,n) in enumerate(zip(a,b)):
    tree=KDTree(len(m))
    for k,v in enumerate(m):tree.insert(v,k)
    tree.balance();dist=max(tree.find(v)[2] for v in n)
    print('Max deviation',i,dist*1000,'mm')
    assert dist<.00001
print('VERIFIED')

