import bpy,sys,os,math
from math import pi,sin,cos,radians
from mathutils import Vector,Matrix
import numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
args=sys.argv[sys.argv.index('--')+1:]
source='final/heroine' if 'final' in args else 'tests/fixture'
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(source+'.blend'))
def geom(sc,frame):
 sc.frame_set(frame);dp=bpy.context.evaluated_depsgraph_get()
 p=[]
 for o in sc.objects:
  if o.type!='MESH' or not o.find_armature():continue
  eo=o.evaluated_get(dp);v=eo.data.vertices
  co=np.empty(len(v)*3,'f');v.foreach_get('co',co)
  p.append(co.reshape(-1,3)@np.array(eo.matrix_world.to_3x3()).T+np.array(eo.matrix_world.translation))
 return np.vstack(p)
def box(x):return np.r_[x.min(0),x.max(0)]
frames=[0,3,6,9,12,15,18,21,24]
sc=bpy.context.scene
print('SAVED PROJECT',sc.render.fps,sc.frame_start,sc.frame_end,len([x for x in bpy.data.images if x.packed_file]))
bounds=[box(geom(sc,f+1)) for f in frames]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.fps=24
bpy.ops.import_scene.gltf(filepath=os.path.abspath(source+'.glb'))
sc=bpy.context.scene;sc.view_settings.view_transform='Standard'
sc.world=bpy.data.worlds.new('Validation')
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.722,.713,.704,1)
rig=next(o for o in sc.objects if o.type=='ARMATURE')
clip=rig.animation_data.action
print('Imported objects',[(o.name,o.type,o.hide_render,o.find_armature() is not None) for o in sc.objects])
print('REIMPORT',clip.name,list(clip.frame_range),len(rig.data.bones),sum(len(p.vertices)-2 for o in sc.objects if o.type=='MESH' and o.find_armature() for p in o.data.polygons))
start=int(clip.frame_range[0])
tests=[geom(sc,f+start) for f in frames]
print('Loop error',abs(tests[0]-tests[-1]).max(),'Bounds delta',max(abs(x-box(y)).max() for x,y in zip(bounds,tests)))
print('Materials',[(m.name,m.use_backface_culling) for m in bpy.data.materials])
print('Textures',[(i.name,i.size[:]) for i in bpy.data.images])
# Cycles treats faces as double-sided. Emulate glTF culling for inspection only.
for m in bpy.data.materials:
 if not m.use_backface_culling or not m.node_tree:continue
 t=m.node_tree;out=next(z for z in t.nodes if z.type=='OUTPUT_MATERIAL')
 prev=out.inputs[0].links[0].from_socket
 geo=t.nodes.new('ShaderNodeNewGeometry')
 mix=t.nodes.new('ShaderNodeMixShader')
 tr=t.nodes.new('ShaderNodeBsdfTransparent')
 t.links.new(geo.outputs['Backfacing'],mix.inputs[0]);t.links.new(prev,mix.inputs[1]);t.links.new(tr.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],out.inputs[0])
sc.render.engine='CYCLES';sc.cycles.samples=7;sc.cycles.use_denoising=False;sc.cycles.max_bounces=1;sc.cycles.transparent_max_bounces=60
sc.render.resolution_percentage=100
cam=bpy.data.objects.new('Validation',bpy.data.cameras.new('Orthographic'));sc.collection.objects.link(cam);cam.data.type='ORTHO';sc.camera=cam
def shoot(n,a=0,c=(0,0,448),size=926,res=(480,960),el=0):
 v=Vector((sin(radians(a))*cos(radians(el)),-cos(radians(a))*cos(radians(el)),sin(radians(el))))
 cam.location=Vector((c[0],c[1],866-c[2]))/480+v*6
 cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=size/480;sc.render.resolution_x,sc.render.resolution_y=res
 sc.render.filepath=os.path.abspath('tests/'+n+'.png');bpy.ops.render.render(write_still=True)
rig.data.pose_position='REST';sc.frame_set(start)
for a,name,w in [(0,'front',426),(90,'left',252),(180,'back',402)]:
 shoot('re_'+name,a,(0,0,470.5),941,(w*2,1882))
shoot('re_head',0,(0,0,129.5),219,(684,898))
mo=next((o for o in sc.objects if o.type=='MESH' and o.data.shape_keys),None)
if mo:
 ks=mo.data.shape_keys.key_blocks
 print('Expressions',list(ks.keys()))
 ks['Blink.R'].value=1;ks['Blink.L'].value=.53
 shoot('re_blink',12,(0,0,110),114,(612,457))
 ks['Blink.R'].value=0;ks['Blink.L'].value=0
shoot('re_three',-43,(0,0,114),199,(620,680))
shoot('re_over',0,(0,0,448),510,(640,410),89.5)
rig.data.pose_position='POSE'
for f,a in [(0,-25),(6,90),(12,152),(18,-90)]:
 sc.frame_set(start+f);shoot('re_walk'+str(f),a,(0,0,453),937,(578,1040),4)
print('Finished')
if 'demo' in args:exec(open('demo.py').read())
