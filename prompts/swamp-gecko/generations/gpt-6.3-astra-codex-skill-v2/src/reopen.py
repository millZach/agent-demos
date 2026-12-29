import bpy,os,sys,numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree
os.chdir(os.path.dirname(os.path.abspath(__file__)))
args=sys.argv[sys.argv.index('--')+1:]
folder=os.path.abspath(args[0] if args else 'final')
print('Reopening',folder)
bpy.ops.wm.open_mainfile(filepath=folder+'/gecko.blend')
s=bpy.context.scene
print('Range',s.frame_start,s.frame_end,s.render.fps)
assert s.frame_end==32 and s.frame_start==1 and s.render.fps==30
def get_actor():
 arm,=[a for a in s.objects if a.type=='ARMATURE']
 skin,=[a for a in s.objects if a.type=='MESH' and a.parent==arm or a.type=='MESH' and a.modifiers and a.modifiers[0].type=='ARMATURE']
 print('Actor',arm.name,skin.name,len(skin.data.loop_triangles),len(arm.data.bones))
 print('Action',arm.animation_data.action.name,arm.animation_data.action.frame_range)
 assert abs(np.ptp(arm.animation_data.action.frame_range)-32)<.001
 assert len(skin.data.materials)==1
 images=[node.image for node in skin.data.materials[0].node_tree.nodes if node.type=='TEX_IMAGE']
 print('Images',[(im.name,im.colorspace_settings.name,im.packed_file is not None) for im in images])
 assert len(images)>=3 and all(im.has_data or im.packed_file for im in images)
 return arm,skin
def points(skin,frame):
 s.frame_set(frame)
 graph=bpy.context.evaluated_depsgraph_get()
 ev=skin.evaluated_get(graph)
 co=np.empty(len(ev.data.vertices)*3,dtype='f')
 ev.data.vertices.foreach_get('co',co)
 return co.reshape((-1,3))@np.array(ev.matrix_world.to_3x3()).T+np.array(ev.matrix_world.translation)
arm,skin=get_actor()
assert all(im.packed_file for im in bpy.data.images if im.type=='IMAGE' and im.source=='FILE' and im.users)
ground=bpy.data.objects['Shadow stage']
print('Packed images and identity transforms',arm.scale[:],skin.scale[:])
saved=np.array([points(skin,f) for f in range(1,34)])
assert np.max(abs(saved[0]-saved[-1]))<1.e-6
print('World Z range',saved[:,:,2].min(),saved[:,:,2].max())
# Test foot contact and sliding at the base of every toe pad.
for limb in ['Fore','Hind']:
 for side in ['L','R']:
  digits=[skin.vertex_groups[limb+'.toe'+str(k)+'.'+side].index for k in range(1,5)]
  ids=[v.index for v in skin.data.vertices if any(g.group in digits and g.weight>.998 for g in v.groups)]
  foot=saved[:,ids]
  z=foot[:,:,2].min(1)
  grounded=(z<.0002)
  position_error=[]
  for j in range(32):
   step=((j/32)+(.5 if side=='R' else 0)+(.572 if limb=='Hind' else 0))%1
   if step+1/32<=.61:
    diff=foot[j+1]-foot[j]-[0,.082/32.,0]
    position_error.append(np.max(np.linalg.norm(diff,axis=1)))
  print(limb,side,'stance frames',np.count_nonzero(grounded[:-1]),'toe clearance',np.min(z),np.max(z),'slide error',max(position_error))
  assert max(position_error)<1.e-5 and min(z)>-1.e-5 and max(z)>.013
print('Loop endpoint error',np.max(abs(saved[0]-saved[-1])),'seam motion',np.mean(np.linalg.norm(saved[1]-2*saved[0]+saved[-2],axis=-1)))
np.save('work/source_vertices.npy',saved)
# Clean start. Recreate just the reference light stage in a second scene.
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=30;s.render.fps_base=1.
bpy.ops.import_scene.gltf(filepath=folder+'/gecko.glb')
arm,skin=get_actor()
print('Imported objects',[(o.type,o.name) for o in s.objects])
offset=int(round(arm.animation_data.action.frame_range[0]))-1
diffs=[]
for f in range(1,34):
 co=points(skin,f+offset)
 err=cKDTree(saved[f-1]).query(co)[0]
 diffs.append(err.max())
print('Reimport Max vertex deviation',max(diffs),'mean of max',np.mean(diffs))
assert max(diffs)<.00003
assert np.max(abs(points(skin,33+offset)-points(skin,1+offset)))<.00001
with bpy.data.libraries.load(folder+'/gecko.blend') as (frm,to):
 to.collections=[a for a in frm.collections if a.startswith('STUDIO')]
 to.worlds=[a for a in frm.worlds if a.startswith('Midday')]
s.collection.children.link(to.collections[0]);s.world=to.worlds[0]
s.camera=next(o for o in s.objects if o.type=='CAMERA')
s.render.engine='CYCLES';s.cycles.device='GPU';s.cycles.samples=18;s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2
s.cycles.use_denoising=True
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX'
pref.get_devices_for_type('OPTIX')
for d in pref.devices:d.use=d.type=='OPTIX'
s.view_settings.view_transform='Khronos PBR Neutral';s.view_settings.exposure=-.825
s.render.resolution_percentage=100;s.render.resolution_x=1280;s.render.resolution_y=818
s.render.image_settings.file_format='PNG'
def snap(name,f):
 s.frame_set(f+offset)
 s.render.filepath=os.path.abspath('checks/'+name+'.png')
 bpy.ops.render.render(write_still=True)
snap('reimport',1)
cam=s.camera
cam.location=(.72,-.5,.296)
cam.rotation_euler=(Vector((0,.044,.087))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=51
snap('reimport_walk',24)
s.cycles.samples=9;s.render.resolution_x=800;s.render.resolution_y=500;cam.data.lens=46
if 'movie' in args:
 cam.location=(.609,-.605,.316)
 cam.rotation_euler=(Vector((0,.035,.062))-cam.location).to_track_quat('-Z','Y').to_euler()
 for f in range(1,33):snap('movie/%02d'%f,f)
 cam.location=(-.266,.686,.467)
 cam.rotation_euler=(Vector((0,.078,.084))-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.lens=39
 for f in range(1,33):snap('movie/b%02d'%f,f)
print('PASS: Native and GLB correspond')
