# A real Blender reload of both delivered files. Compare every exported vertex
# with the animated position of its counterpart in the working mesh.
import os,sys,bpy,numpy as np
from mathutils import Matrix,Vector as V
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
os.chdir('/path/to/build')
src='final/' if 'deliver' in sys.argv else 'checks/'
def load(kind):
    global scene,rig,msh,actions
    if kind=='blend':
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src+'lamp.blend'),load_ui=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.render.fps=24
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(src+'lamp.glb'),disable_bone_shape=True)
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    msh=sorted([o for o in scene.objects if o.type=='MESH'],key=lambda o:o.name)
    actions={a.name:a for a in bpy.data.actions}
    assert set(actions)=={'Walk','Hands'}
    assert len(rig.data.bones)==64
    assert scene.render.fps==24
    assert all(img.packed_file for img in bpy.data.images if img.type=='IMAGE' and img.size[0]>=2048)
    print(kind,[(i.name,tuple(i.size),bool(i.packed_file)) for i in bpy.data.images if i.type=='IMAGE'])
    print(kind,'fps',scene.render.fps,'frame range',scene.frame_start,scene.frame_end,'active',rig.animation_data.action)
    for t in rig.animation_data.nla_tracks:t.mute=True
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    scene.frame_set(0)
    bpy.context.view_layer.update()
    print(kind,'bone count',len(rig.data.bones),'tris',sum(len(p.vertices)-2 for ob in msh for p in ob.data.polygons))
def verts():
    dg=bpy.context.evaluated_depsgraph_get();pieces=[]
    for o in msh:
        ob=o.evaluated_get(dg);m=ob.data;P=np.empty(len(m.vertices)*3,dtype=np.float32);m.vertices.foreach_get('co',P)
        T=np.array(ob.matrix_world)
        pieces.append(P.reshape((-1,3))@T[:3,:3].T+T[:3,3])
    return np.vstack(pieces)
def play(name):
    rig.animation_data.action=actions[name]
    rig.animation_data.action_slot=actions[name].slots[0]
    for f in range(25) if name=='Walk' else range(73):
        scene.frame_set(f);bpy.context.view_layer.update()
        yield f,verts()
load('blend')
srcRest=verts()
tree=KDTree(len(srcRest))
for i,v in enumerate(srcRest):tree.insert(v,i)
tree.balance()
orig={}
for n in ['Walk','Hands']:
    for f,v in play(n):orig[n,f]=v.copy()
    print(n,'max change from rest (mm)',1000*max(abs(orig[n,i]-srcRest).max() for i in range(25)))
print('Height',srcRest[:,2].max()-srcRest[:,2].min(),'metres')
load('glb')
new=verts()
match=[tree.find(v) for v in new]
ids=np.array([m[1] for m in match])
print('rest max (mm)',1000*max(m[2] for m in match),'matched',len(np.unique(ids)),len(srcRest))
for n in ['Walk','Hands']:
    errors=[]
    for f,VV in play(n):
        assert np.isfinite(VV).all()
        diff=np.linalg.norm(orig[n,f][ids]-VV,axis=1)*1000
        errors.append(diff.max())
    print(n,'worst (mm)',max(errors),'frame',np.argmax(errors),'mean of max errors',np.mean(errors))
    assert max(errors)<.1
print('PASS')
