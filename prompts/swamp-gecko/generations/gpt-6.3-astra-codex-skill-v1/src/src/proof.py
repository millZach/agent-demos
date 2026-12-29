import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from deliver import *
import numpy as np
def check():
 clean()
 source=sys.argv[-1]
 if source=='blend':
  bpy.ops.wm.open_mainfile(filepath=base+'final/gecko.blend',load_ui=True)
  sc=bpy.context.scene
  bodies=[o for o in sc.objects if o.type=='MESH' and o.parent]
 else:
  sc=bpy.context.scene;sc.render.fps=30
  bpy.ops.import_scene.gltf(filepath=base+'final/gecko.glb',import_pack_images=True)
  bodies=[o for o in sc.objects if o.type=='MESH' and o.find_armature()]
 rig=next(o for o in sc.objects if o.type=='ARMATURE')
 for im in bpy.data.images:
  print(im.name,im.size[:],im.colorspace_settings.name,'packed:',bool(im.packed_file))
 print('fps',sc.render.fps,sc.frame_start,sc.frame_end,'actions',[(a.name,a.frame_range[:]) for a in bpy.data.actions])
 print('Bones',len(rig.data.bones),'active action',rig.animation_data.action if rig.animation_data else None)
 for b in bodies:
  print('geo',b.name,len(b.data.vertices),sum(len(p.vertices)-2 for p in b.data.polygons),'bound',len(b.vertex_groups),'groups;',b.data.shape_keys and [(v.name,v.value) for v in b.data.shape_keys.key_blocks])
  assert all(.9999<sum(w.weight for w in v.groups)<1.0001 for v in b.data.vertices)
 def points(frame):
  sc.frame_set(frame);bpy.context.view_layer.update()
  dg=bpy.context.evaluated_depsgraph_get()
  return np.concatenate([np.array([o.matrix_world@v.co for v in o.evaluated_get(dg).data.vertices],dtype='f') for o in bodies])
 start=1 if source=='blend' else round(rig.animation_data.action.frame_range[0])
 pts=np.array([points(start+i) for i in range(33)])
 np.save(base+'build/'+source+'check.npy',pts)
 print('Animated bounds (m)',np.min(pts,(0,1)),np.max(pts,(0,1)),'end error',np.max(abs(pts[0]-pts[-1])))
 print('intervals',np.linalg.norm(np.diff(pts,axis=0),axis=2).mean(axis=1))
 sc.frame_set(start)
 if source=='blend':
  gpu();sc.cycles.samples=24
  sc.render.filepath=base+'views/cover.png'
  bpy.ops.render.render(write_still=True)
 else:
  setup(clay=False,samples=14)
  for o in sc.objects:
   if o.type=='LIGHT':
    o.location*=S
    o.data.energy*=S*S*.92;o.data.size*=S
   if o.type=='MESH' and o not in bodies:
    o.location.z=-.00003
  sc.camera.data.clip_start=.01
  render('reload',V((3.2,-7,3.36))*S,V((.05,.04,.923))*S,5.29*S,(875,693))
  sc.frame_set(start+23)
  render('reloadRear',V((-.52,6.77,4.43))*S,V((0,.45,.95))*S,5.5*S,(726,650))
if __name__=='__main__':check()
