import os,sys,math
from mathutils import Vector as V
import bpy
base='/path/to/gecko/'
def clean():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.context.preferences.filepaths.save_version=0
 bpy.context.preferences.filepaths.temporary_directory=base+'tmp'
def mat(name,col,rough=.50,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True
 sh=m.node_tree.nodes.get('Principled BSDF')
 sh.inputs['Base Color'].default_value=(*col,1);sh.inputs['Roughness'].default_value=rough;sh.inputs['Metallic'].default_value=metal
 m.diffuse_color=(*col,1);return m
def gpu():
 sc=bpy.context.scene;sc.render.engine='CYCLES'
 cp=bpy.context.preferences.addons['cycles'].preferences
 cp.compute_device_type='OPTIX'
 cp.get_devices_for_type('OPTIX')
 for dev in cp.devices:dev.use=(dev.type=='OPTIX')
 sc.cycles.device='GPU'
 sc.cycles.use_denoising=True
 sc.cycles.max_bounces=3
 sc.cycles.diffuse_bounces=2
 sc.cycles.glossy_bounces=2
 sc.cycles.transparent_max_bounces=6
def light(p,target,size,power,col):
 b=bpy.data.lights.new('Softbox','AREA');b.energy=power;b.shape='DISK';b.size=size;b.color=col
 o=bpy.data.objects.new('Softbox',b);bpy.context.collection.objects.link(o);o.location=p
 o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
 return o
def setup(ground=True,clay=True,samples=8):
 sc=bpy.context.scene;gpu();sc.cycles.samples=samples
 sc.world=bpy.data.worlds.new('Soft skylight');sc.world.use_nodes=True
 sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.36,.455,.60,1)
 sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.57
 sc.view_settings.view_transform='AgX'
 sc.view_settings.look='AgX - Medium High Contrast'
 sc.render.resolution_percentage=100
 sc.render.image_settings.file_format='PNG'
 sc.render.film_transparent=not ground
 if ground:
  bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.009))
  floor=mat('Lagoon',(.145,.19,.22) if clay else (.056,.115,.145),.81)
  bpy.context.object.data.materials.append(floor)
 light((-3.25,-4.5,6.3),(0,-.3,.65),4.1,625,(1,.883,.735))
 light((4,-1.75,4.23),(0,0,.72),4,350,(.64,.851,1))
 light((1.5,4.5,5.5),(0,0,1),3.6,805,(1,.87,.67))
 ca=bpy.data.cameras.new('Portrait');ob=bpy.data.objects.new('Portrait',ca);bpy.context.collection.objects.link(ob)
 sc.camera=ob;return sc
def render(name,offset,target,size,res=(640,480),lens=None):
 sc=bpy.context.scene;ob=sc.camera
 ob.location=V(target)+V(offset)
 ob.rotation_euler=(-V(offset)).to_track_quat('-Z','Y').to_euler()
 ob.data.type='ORTHO' if not lens else 'PERSP';ob.data.ortho_scale=size
 if lens:ob.data.lens=lens
 sc.render.resolution_x=res[0];sc.render.resolution_y=res[1]
 sc.render.filepath=base+'views/'+name+'.png'
 bpy.ops.render.render(write_still=True)
def views(key):
 render(key+'A',(4.2,-7,3.9),(0,.15,.91),5.55,(760,620))
 render(key+'F',(0,-6,.48),(0,-1,1.21),4.11,(600,429))
 render(key+'S',(7,0,.18),(0,.57,1.21),6.11,(784,370))
 render(key+'T',(0,0,8),(.01,.57,.8),6.77,(432,674))
 render(key+'B',(-1.58,6,3.5),(.08,.62,1.07),5.25,(606,510))
