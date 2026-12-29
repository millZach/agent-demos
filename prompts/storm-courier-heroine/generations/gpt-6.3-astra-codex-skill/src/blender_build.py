import bpy,sys,os,math,pickle,time
from mathutils import Vector,Matrix,Quaternion,Euler
from math import pi,sin,cos,radians
os.chdir(os.path.dirname(os.path.abspath(__file__)))
args=sys.argv[sys.argv.index('--')+1:]
print('Version',bpy.app.version_string)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24
sc.render.film_transparent=False
sc.render.resolution_percentage=100
sc.view_settings.view_transform='Standard'
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.72,.715,.71)
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.722,.713,.704,1)
sc.tool_settings.use_keyframe_insert_auto=False
bpy.context.preferences.filepaths.save_version=0
def point(p):return Vector((p[0],p[1],866-p[2]))/480.
def active(o):
 bpy.ops.object.select_all(action='DESELECT')
 o.select_set(True);bpy.context.view_layer.objects.active=o
def collection(name):
 c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
char=collection('01   /   Heroine')
studio=collection('02   /   Turnaround')
def mat():
 m=bpy.data.materials.new('Marigold   /   Cel paint')
 m.use_nodes=True
 m.use_backface_culling=True
 tree=m.node_tree;tree.nodes.clear()
 out=tree.nodes.new('ShaderNodeOutputMaterial');out.location=(260,10)
 em=tree.nodes.new('ShaderNodeEmission');em.location=(0,10)
 tex=tree.nodes.new('ShaderNodeTexImage');tex.location=(-360,10)
 img=bpy.data.images.load(os.path.abspath('art/Painted.png'));img.pack()
 tex.image=img;tex.interpolation='Linear'
 tree.links.new(tex.outputs[0],em.inputs[0]);tree.links.new(em.outputs[0],out.inputs[0])
 return m
paint=mat()
obs=[]
model=pickle.load(open('art/model.bin','rb'))
for g,meshes in model.items():
 vs=[];fs=[];uv=[];weights={}
 for name,xyz,f,uvco,ws in meshes:
  of=len(vs)
  fs.extend([tuple(i+of for i in face) for face in f])
  uv.extend(x for xy in uvco for x in xy)
  for k,ww in ws.items():
   d=weights.setdefault(k,{})
   for i,w in enumerate(ww):
    if w>.00001:d.setdefault(round(w,5),[]).append(of+i)
  vs.extend([tuple(point(p)) for p in xyz])
 me=bpy.data.meshes.new(g);me.from_pydata(vs,[],fs)
 obj=bpy.data.objects.new(g,me);char.objects.link(obj);obs.append(obj)
 me.materials.append(paint)
 me.uv_layers.new(name='Paint')
 me.uv_layers.active.data.foreach_set('uv',uv)
 me.polygons.foreach_set('use_smooth',[True]*len(fs))
 for k,d in weights.items():
  vg=obj.vertex_groups.new(name=k)
  for w,ii in d.items():vg.add(ii,w,'REPLACE')
 me.update()
cam=bpy.data.objects.new('Portrait',bpy.data.cameras.new('Turntable'));studio.objects.link(cam)
cam.data.type='ORTHO';sc.camera=cam
def aim(ang=0,el=0,c=(0,0,448),size=916,res=(500,1000)):
 v=Vector((sin(radians(ang))*cos(radians(el)),-cos(radians(ang))*cos(radians(el)),sin(radians(el))))
 cam.location=point(c)+v*6
 cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=size/480
 sc.render.resolution_x,sc.render.resolution_y=res
def views():
 shade=sc.display.shading
 if 'clay' in args:
  sc.render.engine='BLENDER_WORKBENCH'
  shade.light='STUDIO';shade.studio_light='paint.sl'
  shade.color_type='SINGLE';shade.single_color=(.68,.64,.59)
  shade.show_cavity=True;shade.cavity_type='WORLD';shade.curvature_ridge_factor=1.35;shade.curvature_valley_factor=1.45
  shade.show_specular_highlight=True
  sc.display.render_aa='8'
 else:
  sc.render.engine='CYCLES'
  sc.cycles.samples=5;sc.cycles.use_denoising=False;sc.cycles.max_bounces=2;sc.cycles.transparent_max_bounces=48
  sc.render.filter_size=1.2
  sc.cycles.device='CPU'
 def shoot(n,*v):
  aim(*v);sc.render.filepath=os.path.abspath('tests/'+n+'.png');bpy.ops.render.render(write_still=True)
 if 'turn' in args:
  for a,n in [(0,'front'),(90,'side'),(180,'back'),(-35,'angle')]:
   shoot(n,a,0,(0,0,448),940,(474,960))
  shoot('top',0,89.96,(0,0,448),490,(590,390))
 if 'portrait' in args:
  for a,n in [(0,'face'),(90,'profile'),(38,'bust'),(155,'rear'),(-48,'smile')]:shoot(n,a,0,(0,0,122),205,(740,810))
 if "walk" in args:
  for frame in (1,4,7,10,13,16,19,22):
   sc.frame_set(frame)
   for a,n in [(0,"f"),(90,"s"),(180,"b")]:shoot(n+str(frame),a,0,(0,0,439),926,(337,710))
  sc.frame_set(1)
 if 'detail' in args:
  for a,n in [(0,'torso'),(-75,'bag'),(99,'zip'),(-20,'boots'),(82,'shoes')]:
   if n in ('boots','shoes'):shoot(n,a,9,(0,-12,784),306,(900,520))
   else:shoot(n,a,2,(0,0,291),401,(870,745))
if not 'dense' in args:exec(open('stylize.py').read())
if 'audit' in args:exec(open('auditink.py').read())
if 'blink' in args:exec(open('blink.py').read())
if 'rig' in args:exec(open('rig.py').read())
if 'sculpt' in args:bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('art/sculpt.blend'))
views()
if 'testblink' in args:exec(open('blink_test.py').read())
if 'sample' in args:exec(open('motion_test.py').read())
if 'export' in args:exec(open('delivery.py').read())
if 'stress' in args:exec(open('stress.py').read())
