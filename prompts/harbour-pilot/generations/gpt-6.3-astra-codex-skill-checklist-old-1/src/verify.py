import bpy,os,sys,math,pickle
import numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
os.chdir(here)
bpy.ops.wm.open_mainfile(filepath=str(here/'final/pilot.blend'))
scene=bpy.context.scene
rig=bpy.data.objects['Harbour Pilot']
assert scene.frame_start==1 and scene.frame_end==24 and rig.animation_data.action.name=='Walk'
print('Stored frame',scene.frame_current,'bones',len(rig.data.bones),'action',rig.animation_data.action.frame_range[:],flush=True)
print('Packed',[(im.name,im.size[:],im.packed_file.size) for im in bpy.data.images if im.packed_file],flush=True)
print('Material',bpy.data.objects['Oilskins'].active_material.node_tree.nodes.active.label,flush=True)
print('Triangle total',sum(len(i.vertices)-2 for o in scene.objects if o.type=='MESH' for i in o.data.polygons),flush=True)
for o in scene.objects:
    if o.type=='MESH':
        assert len(o.modifiers)==1 and o.modifiers[0].object==rig
        for vert in o.data.vertices:
            assert 0<len(vert.groups)<=4 and abs(sum(a.weight for a in vert.groups)-1)<.001
assert scene.camera
def sample():
    data=[]
    for f in range(1,26):
        scene.frame_set(f)
        ev=bpy.context.evaluated_depsgraph_get()
        P=[]
        for obj in ['Portrait','Details','Oilskins']:
            ob=scene.objects[obj].evaluated_get(ev)
            pts=np.empty(3*len(ob.data.vertices),dtype='f')
            ob.data.vertices.foreach_get('co',pts)
            P.append(pts.reshape(-1,3))
        data.append(np.concatenate(P))
    return np.stack(data)
P=sample()
print('Loop closure',np.max(abs(P[0]-P[-1])),'ground extrema',P[:,:,2].min(axis=1))
assert np.max(abs(P[0]-P[-1]))<1e-5
np.save('work/scene.npy',P)
scene.frame_set(1)
scene.render.filepath=str(here/'work/studio.png')
bpy.ops.render.render(write_still=True)
