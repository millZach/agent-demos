import bpy, os, sys, hashlib
import numpy as np
from collections import Counter
os.chdir(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/kite.blend'))
s=bpy.context.scene
a=s.objects['Kite']
print('Active',bpy.context.view_layer.objects.active.name,a.animation_data.action.name,s.frame_current,s.frame_start,s.frame_end,s.render.fps)
print('Animation ranges',[(x.name,x.use_fake_user,list(x.frame_range),[(k.name,k.frame) for k in x.pose_markers]) for x in bpy.data.actions])
assert a.animation_data.action.name=='Walk' and (s.frame_current,s.frame_start,s.frame_end,s.render.fps)==(0,0,23,24)
assert len(a.data.bones)==64 and sorted(ac.name for ac in bpy.data.actions)==['Hands','Walk']
for area in bpy.context.screen.areas:
 sp=area.spaces.active
 if area.type=='DOPESHEET_EDITOR':print('Editor',sp.mode)
 if area.type=='VIEW_3D':print('View',sp.shading.type,sp.shading.light,sp.shading.color_type,sp.shading.show_backface_culling,sp.overlay.show_overlays,sp.region_3d.view_distance)
for i in bpy.data.images:
 if i.type=='IMAGE' and i.source=='FILE':
  print('Image',i.name,list(i.size),i.packed_file.size,i.filepath)
  assert i.packed_file and bytes(i.packed_file.data)==open('kite.png','rb').read()
assert all(m.use_backface_culling for m in bpy.data.materials if m.users)
cnt=Counter();bt=0
for o in s.objects:
 if o.type!='MESH':continue
 assert o.parent==a and o.modifiers[0].object==a
 assert not o.data.validate(verbose=True)
 o.data.calc_loop_triangles()
 cnt[o.name]=len(o.data.loop_triangles)
 for v in o.data.vertices:
  assert 0<len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1.)<1e-5
print('Named objects',cnt,'sum',sum(cnt.values()))
print('Bind',a.data.pose_position,'joints',len(a.pose.bones))
def eval_action(name,frames):
 ac=bpy.data.actions[name];a.animation_data.action=ac;a.animation_data.action_slot=ac.slots[0]
 vals=[]
 for f in frames:
  s.frame_set(f);bpy.context.view_layer.update()
  deps=bpy.context.evaluated_depsgraph_get()
  pts=[]
  for o in s.objects:
   if o.type=='MESH' and not o.name.startswith('Ink'):
    ev=o.evaluated_get(deps);m=ev.to_mesh();xyz=np.empty(3*len(m.vertices),'f');m.vertices.foreach_get("co",xyz);ev.to_mesh_clear();pts.append(xyz.reshape(-1,3))
  vals.append(np.concatenate(pts))
 return np.array(vals)
w=eval_action('Walk',[0,6,12,18,24])
h=eval_action('Hands',[0,12,18,30,36,48,54,66])
print('Travel in each pose (m)',np.abs(w[1:]-w[:-1]).max(axis=(1,2)),np.abs(h[2::2]-h[:-2:2]).max(axis=(1,2)))
assert np.allclose(w[0],w[-1]) and np.allclose(h[1::2],h[::2])
print('Saved blend and motion verified')
