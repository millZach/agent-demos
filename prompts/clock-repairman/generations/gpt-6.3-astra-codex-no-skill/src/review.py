def lighting():
 global cam
 scene.render.engine='CYCLES'
 scene.cycles.samples=5
 scene.cycles.max_bounces=1
 scene.cycles.diffuse_bounces=0
 scene.cycles.use_denoising=True
 scene.cycles.use_adaptive_sampling=False
 scene.render.film_transparent=False
 world=bpy.data.worlds.new('Skylight');world.use_nodes=True;scene.world=world
 bg=world.node_tree.nodes.get('Background')
 bg.inputs[0].default_value=(.79,.77,.76,1)
 bg.inputs[1].default_value=.86
 ld=bpy.data.lights.new('Sun','SUN');ld.energy=1.2;ld.angle=radians(11)
 so=bpy.data.objects.new('Sun',ld);scene.collection.objects.link(so)
 so.rotation_euler=V((.45,.72,-.85)).to_track_quat('-Z','Y').to_euler()
 cam=bpy.data.objects.new('Sheet',bpy.data.cameras.new('Sheet'));scene.collection.objects.link(cam)
 scene.camera=cam
 scene.render.image_settings.file_format='PNG'
 scene.render.resolution_percentage=100
def shot(name,target,scale,az=0,el=0,w=640,h=640,persp=False,frame=None,samples=12):
 if frame is not None:scene.frame_set(frame)
 scene.render.resolution_x=w;scene.render.resolution_y=h
 t=radians(az);e=radians(el)
 a=V((sin(t)*cos(e),-cos(t)*cos(e),sin(e)))
 cam.data.type='PERSP' if persp else 'ORTHO'
 cam.data.ortho_scale=scale*S
 cam.data.lens=65
 cam.location=W(target)+a*(scale*S*65/36 if persp else 4)
 cam.rotation_euler=(-a).to_track_quat('-Z','Y').to_euler()
 cam.data.clip_start=.002
 scene.cycles.samples=samples
 scene.render.filepath=os.path.abspath('check/'+name+'.png')
 bpy.ops.render.render(write_still=True)
lighting()
if 'deliver' in args:run('deliver')
if 'head' in args:
 for i,az in enumerate((0,90,180,-32,125,0)):
  shot('head'+str(i),(0,-18,66),156,az,[0,0,0,6,18,90][i],640,620,i==3)
if 'full' in args:
 for i,az in enumerate((0,90,180,-32,130,0)):
  shot('full'+str(i),(0,-12,377 if i<5 else 226),770 if i<5 else 520,az,[0,0,0,5,7,90][i],720,1100 if i<5 else 600,i in (3,4))
if os.path.exists('shots.py'):run('shots')
