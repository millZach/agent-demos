import bpy,sys,os,math,numpy as np
from mathutils import Vector as Vec,Quaternion as Quat,Matrix as Mat
from math import radians as rad,sin,cos
args=sys.argv[sys.argv.index('--')+1:]
S=.0022
def V(x,y,h):return Vec((x,y,-h))
def pos(p):return (p+Vec((0,0,794)))*S
def execute(p):exec(compile(open(p).read(),p,'exec'),globals())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24
bpy.ops.import_scene.gltf(filepath=os.path.abspath("final/lamp.glb"))
arm=next(o for o in sc.objects if o.type=='ARMATURE')
sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG'
sc.render.film_transparent=True
sc.render.engine='BLENDER_WORKBENCH'
shade=sc.display.shading
shade.light='FLAT';shade.color_type='TEXTURE';shade.show_backface_culling=True
shade.show_specular_highlight=False;shade.show_cavity=False;shade.show_shadows=False
sc.display.render_aa='16'
for m in bpy.data.materials:
 print(m.name,m.use_backface_culling)
 for t in m.node_tree.nodes:
  if t.type=='TEX_IMAGE':m.node_tree.nodes.active=t
for a in bpy.data.actions:print('action',a.name,a.frame_range[:])
for obj in sc.objects:
 if obj.type=='MESH':
  print('Mesh',obj.name,obj.data.validate(verbose=True),len(obj.data.polygons))
  if obj.data.shape_keys:facial=obj.data.shape_keys
for t in arm.animation_data.nla_tracks:t.mute=True
walk=next(a for a in bpy.data.actions if 'Walk' in a.name)
gestures=next(a for a in bpy.data.actions if 'Hands' in a.name)
def change(act,f):
 arm.animation_data.action=act
 if act:arm.animation_data.action_slot=act.slots[0]
 sc.frame_set(f-1 if act==walk or act==gestures else f);bpy.context.view_layer.update()
change(gestures,1)
if 'rest' in args:arm.data.pose_position='REST';bpy.context.view_layer.update()
execute("render.py")
if 'fingerpass' in args:execute('fingerpass.py')
if 'review' in args:
 for k,a in [('fullthree',33),('threerev',-135),('viewB',172)]:render(k,V(0,0,396),854,a,10,(800,1330),69)
 render("top",V(0,0,170),540,0,89.9,(840,760))
 for k,a in [('face3',-39),('faceL',-90),('faceR',90),('tail',165)]:render(k,V(0,23,115),238,a,0,(772,772))
 for k,a in [('belt',0),('case',180),('gear',-57),('sash',52)]:render(k,V(0,0,357),240,a,7,(800,610))
 for k,a in [('boots',0),('bootprofile',90),('bootback',180),('bootthree',47)]:render(k,V(0,-10,706),273,a,4,(800,600))
 for k,a in [('hem',0),('hemBack',180),('hem3',65)]:render(k,V(0,0,470),360,a,0,(760,710))
 for k,a in [('coat',0),('coat3',49),('coatBack',180)]:render(k,V(0,0,202),300,a,6,(860,730))
 for f in [1,21,41,61]:
  change(gestures,f)
  for s,h in [(-1,'R'),(1,'L')]:
   for n,a in [('p',0),('d',180),('s',85)]:
    render(n+h+str(f),V(s*173,-18,378),135,a*s,0,(600,600))
  render('both'+str(f),V(0,-8,350),495,0,0,(1152,560))
 for f in [1,4,7,10,13,16,19,22]:
  change(walk,f)
  for k,a in [('wf',0),('ws',90),('wb',180)]:render(k+str(f),V(0,0,400),850,a,0,(490,930))
  if f in (1,7,13,19):render('game'+str(f),V(0,0,400),1080,193,14,(720,920),51)
if 'test' in args:execute("stress.py")

