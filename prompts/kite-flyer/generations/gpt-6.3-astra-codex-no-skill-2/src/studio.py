if 'clear' in args:exec(open('clearance.py').read())
if 'topology' in args:exec(open('topology.py').read())
if 'normals' in args:exec(open('normals.py').read())
if 'gait' in args:exec(open('gaitcheck.py').read())
if 'cross' in args:exec(open('collisions.py').read())
scene.render.engine='CYCLES'
scene.cycles.samples=5
scene.cycles.use_denoising=False
scene.cycles.max_bounces=2
scene.cycles.diffuse_bounces=1
scene.cycles.use_adaptive_sampling=False
scene.view_settings.view_transform='Standard'
scene.world=bpy.data.worlds.new('Skylight')
scene.world.use_nodes=True
n=scene.world.node_tree.nodes.get('Background')
n.inputs[0].default_value=(1,1,1,1);n.inputs[1].default_value=.72
sun=bpy.data.lights.new('Sun','SUN')
sun.energy=1.6;sun.angle=.15
ob=bpy.data.objects.new('Sun',sun);scene.collection.objects.link(ob)
ob.rotation_euler=Vector((.46,.84,-1)).to_track_quat('-Z','Y').to_euler()
ca=bpy.data.cameras.new('Front');camera=bpy.data.objects.new('Front',ca)
scene.collection.objects.link(camera);scene.camera=camera
def render(name,x=0,d=0,z=66,angle=0,elev=0,span=139,w=620,h=620,persp=False):
 t=math.radians(angle);e=math.radians(elev)
 vec=Vector((math.sin(t)*cos(e),-cos(t)*cos(e),sin(e)))
 camera.location=co((x,d,z))+vec*sc*span*(1.9 if persp else 5)
 camera.rotation_euler=(-vec).to_track_quat('-Z','Y').to_euler()
 ca.type='PERSP' if persp else 'ORTHO';ca.lens=67
 ca.ortho_scale=span*sc
 r=scene.render;r.resolution_x=w;r.resolution_y=h;r.resolution_percentage=100
 r.filepath=root+'review/'+name+'.png'
 bpy.ops.render.render(write_still=True)
for arg in args:
 if arg=='face':render('face',z=69,span=117,w=640,h=660)
 if arg=='profile':render('profile',angle=90,z=68,span=116)
 if arg=='rear':render('rear',angle=180,z=69,span=118)
 if arg=='top':render('top',angle=0,elev=89,span=117)
 if arg=='face3':render('face3',angle=-37,elev=3,z=74,span=130,persp=True)
 if arg=='bust':render('bust',z=96,span=197,w=820,h=750)
 if arg=='torso':render('torso',z=202,span=368,w=850,h=730)
 if arg=='torso3':render('torso3',z=212,angle=130,span=370,w=820,h=750)
 if arg=='legs':render('legs',z=515,span=510,w=600,h=940)
 if arg=='front':render('front',z=386,span=779,w=690,h=1190)
 if arg=='side':render('side',z=386,angle=90,span=779,w=474,h=1090)
 if arg=='back':render('back',z=386,angle=180,span=779,w=668,h=1090)
 if arg=='three':render('three',z=386,angle=34,elev=4,span=815,w=700,h=1160,persp=True)
 if arg=='test':exec(compile(open('test.py').read(),'test.py','exec'))
