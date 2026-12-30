import os,sys,bpy
from math import radians
from mathutils import Vector,Matrix
os.chdir(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/kite.blend'))
sc=bpy.context.scene
arm=next(o for o in sc.objects if o.type=='ARMATURE')
print('SCENE',arm.animation_data.action.name,sc.frame_start,sc.frame_end,sc.render.fps,[a.name for a in bpy.data.actions],[(i.name,len(i.packed_files)) for i in bpy.data.images if i.type=='IMAGE'])
def draw(label,focus,yaw,elevation,w,h,scale):
 camera=sc.camera
 if not camera:
  camera=bpy.data.objects.new('Check',bpy.data.cameras.new('Check'))
  sc.collection.objects.link(camera);sc.camera=camera
 camera.data.type='ORTHO'
 camera.data.ortho_scale=.0025*scale
 M=Matrix.Rotation(radians(yaw),3,'Z')@Matrix.Rotation(radians(90-elevation),3,'X')
 camera.rotation_mode='QUATERNION';camera.rotation_quaternion=M.to_quaternion()
 camera.location=Vector((focus[0],focus[1],752-focus[2]))*.0025+M@Vector((0,0,5))
 sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=8
 sc.cycles.use_adaptive_sampling=False;sc.cycles.use_denoising=False
 sc.render.film_transparent=False;sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
 sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.72,.7,.68,1);sc.render.filepath=os.path.abspath('checks/'+label+'.png')
 bpy.ops.render.render(write_still=True)
args=sys.argv[sys.argv.index('--')+1:]
arm.data.pose_position='REST'
draw('cycles_head',(0,0,82),12,0,640,700,154)
draw('cycles_front',(0,0,385),0,0,470,800,770)
arm.data.pose_position='POSE'
sc.frame_set(5);draw('cycles_game',(0,0,380),157,12,550,800,794)
if 'more' in args:
 sc.frame_set(10);draw('cycles_walk',(0,0,380),48,4,500,800,786)
 arm.animation_data.action=bpy.data.actions['Hands'];arm.animation_data.action_slot=bpy.data.actions['Hands'].slots[0]
 sc.frame_set(1);draw('cycles_hand',(168,-10,339),-4,-12,600,600,136)
 sc.frame_set(21);draw('cycles_fist',(162,-15,328),47,-25,610,560,102)
