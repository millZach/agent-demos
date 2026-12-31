"""Portrait cameras and CPU illustration proofs."""
from atelier import *
from pathlib import Path
STAGE='90   /   Gallery'
def settings(scene,samples=4):
    scene.render.engine='CYCLES';scene.cycles.device='CPU'
    scene.cycles.samples=samples;scene.cycles.use_denoising=False
    scene.cycles.max_bounces=0
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.pixel_filter_type='BLACKMAN_HARRIS'
    scene.cycles.filter_width=1.24
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0
    scene.view_settings.gamma=1
    scene.world=bpy.data.worlds.new('Dusk')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(*rgb('2b1c3e'),1)
    scene.render.film_transparent=False
    scene.render.fps=24
def camera(scene,name,target,height,yaw=0,pitch=0,width=540,pixels=960):
    ob=bpy.data.objects.get(name)
    if ob is None: ob=link(bpy.data.objects.new(name,bpy.data.cameras.new(name)),STAGE)
    t=V(target)*.001
    a=radians(yaw);b=radians(pitch)
    ob.location=t+V((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))*4.2
    ob.rotation_euler=(t-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.data.type='ORTHO';ob.data.ortho_scale=height*.001*max(1.,width/pixels)
    ob.data.clip_start=.02;ob.data.clip_end=40
    scene.camera=ob
    scene.render.resolution_x=width;scene.render.resolution_y=pixels
    return ob
def render(scene,directory,name,target,height,yaw=0,pitch=0,width=540,pixels=960):
    camera(scene,'Study camera',target,height,yaw,pitch,width,pixels)
    # Prevent Blender from embedding the input file path in PNG text metadata.
    scene.render.use_stamp_filename=False
    scene.render.filepath=str(Path(directory)/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print('Saved study',name,flush=True)
