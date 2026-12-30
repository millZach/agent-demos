import time
sc.render.engine='CYCLES'
sc.cycles.samples=8
sc.cycles.use_denoising=True
sc.cycles.max_bounces=2
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.16
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.film_transparent=True
sc.view_settings.view_transform='Khronos PBR Neutral'
sc.view_settings.exposure=-.38
sc.world=bpy.data.worlds.new('Studio')
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.48,.51,.58,1)
sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.96
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA'
for d in prefs.get_devices_for_type('CUDA'):d.use=d.type=='CUDA'
sc.cycles.device='GPU'
def aim(o,pt):
 o.rotation_euler=(pt-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,loc,energy,size,color,at=(0,646,295)):
 d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=size;d.color=color
 o=links(bpy.data.objects.new(name,d));o.location=loc;aim(o,xyz(at));return o
lamp('Cloudbreak',(-3.7,-4.2,6.4),440,3.5,(1,.91,.79))
lamp('Sky',(3,-3.2,3.3),165,3.6,(.84,.91,1))
lamp('Rim',(1,3.8,5.6),510,3,(1,.95,.84))
lamp('Bounce',(-2,1,.6),70,3,(.94,.85,.7))
ca=bpy.data.cameras.new('Study');cam=links(bpy.data.objects.new('Study',ca));sc.camera=cam
ca.type='ORTHO';ca.clip_end=100
# inspect from all sides, keyed by yaw, elevation, focus, pixel coverage, resolution
views={
 'jaw':(18,8,None,200,840,645),
 'teeth':(69,6,None,225,840,645),
 'jab':(-49,19,None,276,680,620),
 'fist':(20,11,None,209,630,630),
 'fist2':(92,-16,None,204,630,630),
 'thigh':(97,1,None,360,720,630),
 'strike':(15,5,(0,640,297),890,960,825),
 'full':(0,0,(0,660,292),882,980,812),
 'move':(65,2,(0,651,309),934,970,840),
 'gait':(90,0,(0,722,351),771,720,700),
 'pace':(23,5,(0,663,339),784,740,804),
 'front':(0,0,(0,655,362),724,580,724),
 'back':(180,0,(0,655,362),724,580,724),
 'side':(90,0,(0,744,362),724,610,724),
 'right':(-90,0,(0,744,362),724,610,724),
 'top':(0,90,(0,744,362),650,630,740),
 'hero':(38,7,(0,689,340),738,740,920),
 'face':(46,4,(0,566,113),290,960,768),
 'mask':(0,0,(0,543,94),196,860,600),
 'profile':(90,0,(0,554,93),216,860,620),
 'armor':(63,9,(85,652,200),307,800,840),
 'hand':(34,6,(183,582,453),234,670,820),
 'feet':(28,4,(0,628,545),420,910,680),
 'dorsal':(141,9,(0,758,310),682,760,940),
}
for name in args[args.index('render')+1:]:
 f=name.split('@')
 if len(f)>1:
  if len(f)>2:
   arm.animation_data.action=bpy.data.actions[f[2]]
  sc.frame_set(int(f[1]))
 v,el,focus,width,w,h=views[f[0]]
 if f[0]=='top':el=89.999
 a=math.radians(v);e=math.radians(el)
 if focus is None:
  bone0={'jaw':'Head','teeth':'Head','jab':'Palm.R','fist':'Palm.L','fist2':'Palm.L','thigh':'Thigh.L'}[f[0]]
  p=arm.pose.bones[bone0];c=p.head.lerp(p.tail,.63)
 else:c=xyz(focus)
 cam.location=c+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*8
 aim(cam,c)
 ca.ortho_scale=B*width*max(w,h)/h if f[0] in ('front','side','right','back','hero','dorsal','feet','pace','gait','move','strike','full','hand','armor') else B*width*max(w,h)/w
 sc.render.resolution_x=w;sc.render.resolution_y=h
 sc.render.filepath=os.path.abspath('check/'+name+'.png')
 bpy.ops.render.render(write_still=True)
