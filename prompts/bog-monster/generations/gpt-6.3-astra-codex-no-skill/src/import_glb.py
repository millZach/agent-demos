import bpy,sys,os,math
from mathutils import Vector
from math import pi
os.chdir(os.path.dirname(os.path.abspath(__file__)))
args=sys.argv[sys.argv.index('--')+1:]
B=.0045
def xyz(p):return Vector((float(p[0])*B,(float(p[1])-660)*B,(675-float(p[2]))*B))
def links(obj):sc.collection.objects.link(obj);return obj
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24
bpy.ops.import_scene.gltf(filepath=os.path.abspath('final/bog.glb'),import_pack_images=True,merge_vertices=False)
print('REIMPORTED',len(sc.objects),len(bpy.data.materials),len(bpy.data.images),[(act.name,act.frame_range[:]) for act in bpy.data.actions],flush=True)
arm=next(o for o in sc.objects if o.type=='ARMATURE')
for o in sc.objects:
 if o.type=='MESH':print('mesh',len(o.data.vertices),len(o.data.loop_triangles),len(o.vertex_groups))
ad=arm.animation_data
print('NLA',[(a.name,a.mute) for a in ad.nla_tracks], 'active',ad.action,flush=True)
for t in ad.nla_tracks:t.mute=True
for act in bpy.data.actions:
 if 'Attack' in act.name:act.name='Attack'
 if 'Walk' in act.name:act.name='Walk'
ad.action=bpy.data.actions['Attack']
sc.frame_set(int(ad.action.frame_range[0]))
if 'render' in args:exec(open('render.py').read())
