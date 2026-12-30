import bpy,sys,os,numpy as np,pickle,math
from mathutils import Matrix,Vector,Quaternion
from math import radians,sin,cos,pi
os.chdir('/path/to/build')
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=30
scene.view_settings.view_transform='Standard'
ctx=bpy.context
def vec(p):return Vector((p[0],p[1]-662,674-p[2]))*.0045
def link(name,data):
 ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);return ob
def activate(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);ctx.view_layer.objects.active=o
def create():
 global ob,arm,B
 verts,weights,F,C,B=pickle.load(open('form.bin','rb'))
 mesh=bpy.data.meshes.new('Reedmaw • skin')
 mesh.from_pydata([vec(p) for p in verts],[],[f for c,f,u in F])
 mesh.update()
 ob=link('Reedmaw',mesh)
 for p in mesh.polygons:p.use_smooth=True
 if 'paint' in args or 'final' in args:exec(open('material.py').read(),dict(globals(),**locals()))
 else:
  materials={}
  colors={'eye':(.98,.68,.2),'eyeRim':(.085,.06,.045),'pupil':(.015,.008,.005),'tooth':(.94,.75,.48),'mushroom':(.68,.28,.036),'moss':(.20,.22,.046),'spike':(.50,.38,.21),'horn':(.61,.44,.27),'talon':(.10,.084,.067),'scute':(.22,.14,.10),'palette':(.15,.025,.02),'tongue':(.30,.082,.058),'tonguebed':(.18,.05,.04),'throat':(.02,.004,.002)}
  for i,(c,_,_) in enumerate(F):
   tag=C[c][0].split(':')[0]
   if tag not in colors:tag='clay'
   if tag not in materials:
    materials[tag]=len(materials);m=bpy.data.materials.new(tag);m.diffuse_color=(*colors.get(tag,(.32,.29,.225)),1);m.use_nodes=True;m.node_tree.nodes.get("Principled BSDF").inputs[0].default_value=m.diffuse_color;mesh.materials.append(m)
   mesh.polygons[i].material_index=materials[tag]
 bones=bpy.data.armatures.new('Reedmaw • skeleton')
 arm=link('Reedmaw Rig',bones);arm.show_in_front=True;bones.display_type='STICK'
 activate(arm);bpy.ops.object.mode_set(mode='EDIT')
 for name,(parent,h,t) in B.items():
  b=bones.edit_bones.new(name);b.head=vec(h);b.tail=vec(t)
  if parent:b.parent=bones.edit_bones[parent]
 bpy.ops.object.mode_set(mode='OBJECT')
 groups={name:ob.vertex_groups.new(name=name) for name in B}
 for i,w in enumerate(weights):
  for n,q in w.items():groups[n].add([i],float(q),'REPLACE')
 ob.parent=arm
 ob.modifiers.new('Skin','ARMATURE').object=arm
 if 'anim' in args or 'final' in args:exec(open('animate.py').read(),globals())
def rendering():
 global cam
 scene.render.engine='CYCLES'
 pref=ctx.preferences.addons['cycles'].preferences
 pref.compute_device_type='OPTIX'
 for d in pref.get_devices_for_type('OPTIX'):d.use=d.type=='OPTIX'
 scene.cycles.device='GPU';scene.cycles.samples=14 if 'fast' not in args else 3;scene.cycles.max_bounces=2
 scene.cycles.use_denoising=True
 scene.render.film_transparent=True
 scene.render.resolution_percentage=100
 scene.render.use_persistent_data=True
 scene.render.image_settings.color_mode='RGBA'
 scene.world=bpy.data.worlds.new('Skylight');scene.world.color=(.57,.57,.57)
 scene.world.use_nodes=True
 scene.world.node_tree.nodes.get("Background").inputs[0].default_value=(.66,.66,.655,1)
 def light(name,p,energy,radius,color):
  l=bpy.data.lights.new(name,'AREA')
  l.energy=energy;l.shape='DISK';l.size=radius;l.color=color
  obj=link(name,l);obj.location=p
  obj.rotation_euler=(Vector((0,0,1.55))-obj.location).to_track_quat('-Z','Y').to_euler()
 light('Canopy',(-3.3,-4.5,6),115,4,(1,.92,.82))
 light('Bounce',(3,-3,3.6),65,3.2,(.89,.94,1))
 light('Edge',(1,3.5,5.3),135,3,(1,.98,.90))
 light('Low fill',(0,-3.7,.68),48,4.2,(1,.91,.82))
 cam=link('Study',bpy.data.cameras.new('Orthographic'));cam.data.type='ORTHO';scene.camera=cam
def view(name,ang=0,elev=0,target=(0,662,345),span=724,w=724,h=724,persp=0):
 az,el=radians(ang),radians(elev);ray=Vector((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))
 cam.location=vec(target)+ray*(persp or 8)
 cam.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=span*.0045
 cam.data.type='PERSP' if persp else 'ORTHO'
 if persp:cam.data.lens=36*persp/(span*.0045)
 scene.render.resolution_x=w;scene.render.resolution_y=h
 scene.render.filepath=os.path.abspath('look/'+name+'.png')
 bpy.ops.render.render(write_still=True)
if 'reimport' in args:
 bpy.ops.import_scene.gltf(filepath=os.path.abspath('stress.glb' if 'stress' in args else 'final/bog.glb'))
 arm=next(o for o in scene.objects if o.type=='ARMATURE')
 ob=next(o for o in scene.objects if o.type=='MESH')
elif 'open' in args:
 bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/bog.blend'));scene=bpy.context.scene
 ob=bpy.data.objects['Reedmaw'];arm=ob.parent
else:create()
if 'final' in args:exec(open('deliver.py').read())
if 'views' in args:
 rendering()
 exec(open('views.py').read())
