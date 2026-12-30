import sys,os
os.chdir('/path/to/kite')
sys.path.insert(0,os.path.abspath('src'))
sys.dont_write_bytecode=True
from core import *
from portrait import *
import struct
args=sys.argv[sys.argv.index('--')+1:]
scene=bpy.context.scene
scene.render.fps=24
scene.view_settings.view_transform='Standard'
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
scene.render.resolution_percentage=100
scene.render.engine='CYCLES';scene.cycles.samples=3;scene.cycles.use_denoising=False
scene.cycles.max_bounces=1;scene.cycles.transparent_max_bounces=20
scene.render.film_transparent=False
scene.world=bpy.data.worlds.new('Warm paper');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.726,.719,.719,1)
def material(name,image):
 mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.use_backface_culling=True
 tree=mat.node_tree;tree.nodes.clear();nd=tree.nodes.new
 out=nd('ShaderNodeOutputMaterial');out.location=(450,0)
 tex=nd('ShaderNodeTexImage');tex.location=(-550,0);tex.image=image;tex.interpolation='Linear'
 sh=nd('ShaderNodeEmission');sh.location=(-160,0);tree.links.new(tex.outputs[0],sh.inputs[0])
 tree.links.new(sh.outputs[0],out.inputs[0]);return mat
def cull(mat):
 tree=mat.node_tree;nd=tree.nodes.new
 output=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
 original=output.inputs[0].links[0].from_socket
 geo=nd('ShaderNodeNewGeometry');geo.location=(-160,460)
 tra=nd('ShaderNodeBsdfTransparent');tra.location=(-160,-170)
 mix0=nd('ShaderNodeMixShader');mix0.location=(170,0)
 tree.links.new(geo.outputs['Backfacing'],mix0.inputs[0]);tree.links.new(original,mix0.inputs[1]);tree.links.new(tra.outputs[0],mix0.inputs[2])
 tree.links.new(mix0.outputs[0],output.inputs[0])
def frame():
 cam=bpy.data.cameras.new('Sheet');o=bpy.data.objects.new('Sheet',cam);scene.collection.objects.link(o)
 scene.camera=o;cam.type='ORTHO';cam.clip_start=.002;cam.clip_end=50;cam.lens=65
 return o
def render(o,dst,center,width,view=(0,0),px=(750,750),ss=3):
 cam=o.data;az,el=(rad(k) for k in view)
 dir=Vector([sin(az)*cos(el),-cos(az)*cos(el),sin(el)])
 o.location=Vector(world(center))+dir*3.8;o.rotation_euler=(-dir).to_track_quat('-Z','Y').to_euler();cam.ortho_scale=width*scale*max(1,px[1]/px[0])
 scene.render.resolution_x,scene.render.resolution_y=px
 scene.cycles.samples=ss;scene.render.filepath=os.path.abspath('check/'+dst+'.png')
 bpy.ops.render.render(write_still=True)
def post(file):
 # explicitly declare unlit paint in glTF, including on engines that ignore Blender emission
 raw=open(file,'rb').read()
 sz=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+sz]);tail=raw[20+sz:]
 for mat in doc['materials']:
  ix=mat.pop('emissiveTexture',None)
  assert ix,mat
  mat.pop('emissiveFactor',None);mat['pbrMetallicRoughness']={'baseColorTexture':ix,'metallicFactor':0,'roughnessFactor':1}
  mat['extensions']={'KHR_materials_unlit':{}}
  mat['doubleSided']=False
 doc['extensionsUsed']=['KHR_materials_unlit']
 # Keep time zero consistent even if a Blender exporter version changes its defaults.
 for anim in doc.get('animations',[]):print('ACTION',anim['name'],len(anim['channels']))
 t=json.dumps(doc,separators=(',',':')).encode();t+=b' '*(-len(t)%4)
 open(file,'wb').write(struct.pack('<4sIII4s',b'glTF',2,20+len(t)+len(tail),len(t),b'JSON')+t+tail)
 print('total',sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives']),'triangles')
def main():
 bone('Root',(0,0,752),(0,-35,752));bone('Hips',(0,0,330),(0,0,291),'Root')
 bone('Spine',(0,0,291),(0,-1,226),'Hips');bone('Chest',(0,-1,226),(0,2,119),'Spine')
 bone('Neck',(0,2,119),(0,0,89),'Chest');bone('Head',(0,0,89),(0,-2,32),'Neck')
 skull();expressions();mane()
 if 'body' in args:
  from outfit import tailor
  tailor()
 if "light" in args:
  from light import prune
  prune()
 rig=rig_create()
 image=bpy.data.images.load(os.path.abspath('src/Sundown.png'));image.pack()
 mat=material('Sundown • cel',image)
 if 'batch' in args:
  grouped=Model('Kite • Tailoring and skin')
  for m in [head,body,gear,limbs,hair]:
   base=len(grouped.p);grouped.p.extend(m.p);grouped.w.extend(m.w);grouped.f.extend([[v+base for v in f] for f in m.f]);grouped.uv.extend(m.uv)
  gamebody=grouped.create(rig,mat);out.create(rig,mat);face.create(rig,mat)
 else:
  for m in models:m.create(rig,mat)
 if 'animate' in args:
  import motion
  motion.actions(rig)
 path=os.path.abspath('final/kite.glb' if 'final' in args else 'check/proof.glb')
 bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',export_animations='animate' in args,export_frame_range=False,export_force_sampling=True,export_morph_normal=False,export_try_sparse_sk=True,export_anim_slide_to_zero=True,export_rest_position_armature=True,export_yup=True,export_animation_mode='ACTIONS',export_image_format='AUTO')
 post(path)
 if 'batch' in args and 'final' in args:
  me=gamebody.data;bpy.data.objects.remove(gamebody,do_unlink=True);bpy.data.meshes.remove(me)
  for m in [head,body,gear,limbs,hair]:m.create(rig,mat)
 cull(mat);o=frame()
 mat.node_tree.nodes.active=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
 img=mat.node_tree.nodes.active;img.select=True
 if "lower" in args:
  for az in [0,90,180,42]:render(o,"lower"+str(az),(0,0,509),333,(az,0),(615,936),5)
  render(o,"boot",(96,-21,687),162,(36,9),(622,622),6)
 if "sheet" in args:
  for az in [0,90,180,42,-95]:render(o,"model"+str(az),(0,0,387),475,(az,0),(475,790),9)
  for az in [0,-52,48,180]:render(o,"kit"+str(az),(0,0,327),253,(az,6),(764,462),7)
 if "chest" in args:
  for az in [0,90,180,42]:render(o,"upper"+str(az),(0,0,204),459,(az,0),(920,840),4)
  render(o,"hand",(168,-5,345),105,(0,0),(540,540),6)
 if "throat" in args:
  for az in [0,54,90]:render(o,"stand"+str(az),(0,0,124),111,(az,0),(649,433),9)
 if 'portrait' in args:
  for az in [0,50,90,180]:render(o,'head'+str(az),(0,0,64),120,(az,0),(720,660),4)
 if 'final' in args:
  from motion import presentation
  presentation(rig,o)
  bpy.context.preferences.filepaths.save_version=0
  image.filepath="//Sundown.png"
  bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/final/kite.blend',compress=True)
if __name__=='__main__':main()
