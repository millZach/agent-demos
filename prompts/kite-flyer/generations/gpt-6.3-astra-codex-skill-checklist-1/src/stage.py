def cycles_ink():
 for m in bpy.data.materials:
  if not m.use_nodes:continue
  tree=m.node_tree;nd=tree.nodes;link=tree.links.new
  output=next((n for n in nd if n.type=='OUTPUT_MATERIAL'),None)
  if not output:continue
  e=output.inputs[0].links[0].from_socket
  mix=nd.new('ShaderNodeMixShader');geo=nd.new('ShaderNodeNewGeometry')
  link(geo.outputs['Backfacing'],mix.inputs[0]);link(e,mix.inputs[1]);link(nd.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[2]);link(mix.outputs[0],output.inputs[0])
def setup():
 global cam
 sc.render.engine='CYCLES';sc.cycles.samples=4
 sc.cycles.max_bounces=1;sc.cycles.transparent_max_bounces=32;sc.cycles.use_denoising=False
 sc.view_settings.view_transform='Standard'
 sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
 sc.render.image_settings.color_mode='RGB'
 sc.render.image_settings.compression=10
 sc.world=bpy.data.worlds.new('Paper');sc.world.use_nodes=True
 sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.71,.71,.71,1)
 cam=bpy.data.objects.new('Study',bpy.data.cameras.new('Study'));sc.collection.objects.link(cam);sc.camera=cam
 cam.data.type='ORTHO';cam.data.clip_start=.01
 cycles_ink()
def render(name,az,el=0,target=(0,0,384),height=790,w=640,h=1024,dist=None,samples=4):
 sc.cycles.samples=samples
 sc.render.resolution_x=w;sc.render.resolution_y=h
 az=radians(az);el=radians(el);rel=V((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))
 cam.location=C(target)+rel*(dist or 5)
 cam.rotation_euler=(-rel).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=height*U*max(w/h,1)
 if dist:cam.data.type='PERSP';cam.data.lens=dist*36/cam.data.ortho_scale
 else:cam.data.type='ORTHO'
 sc.render.filepath=root+'/views/'+name+'.png'
 bpy.ops.render.render(write_still=True)
if 'driver' not in args:
 setup()
 if 'face' in args or 'head' in args:
  for a in [0,-90,42,180,115]:
   render('head'+str(a),a,0,(0,-4,72),133,680,720)
 if 'full' in args:
  for a in [0,-90,180,35]:render('body'+str(a),a)
if 'coat' in args:
 for a in [0,90,180,38]:
  render('coat'+str(a),a,0,(0,0,157),319,820,790)
if 'palm' in args:
 for a in [0,90,180,-47]:
  render('palm'+str(a),a,0,(170,-5,338),131,580,840,samples=7)
if 'grip' in args:
 for ph in ['open','fist','point','relax']:
  posehands(ph)
  for a in [0,54,120,180,-65]:
   render(ph+str(a),a,-16 if a in [54,-65] else 0,(169,-10,350 if ph!='fist' else 333),126 if ph!='fist' else 94,500,605,samples=5)
if 'gear' in args:
 for a in [0,90,-90,180,-33,38]:
  render('gear'+str(a),a,0,(0,0,364),254,914,655)
if 'feet' in args:
 for a in [0,90,180,49]:
  render('feet'+str(a),a,6,(103,-15,687),173,636,645)
if 'walk' in args:
 for f in range(0,24,3):
  useact(WA,f)
  for a in [0,90]:
   render('walk%d-%d'%(a,f),a,0,(0,0,394),790,400,780)
 for f in [3,8,13,18]:
  useact(WA,f);render('game%d'%f,165,11,(0,0,380),845,648,1024,dist=3.88)
