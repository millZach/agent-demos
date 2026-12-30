def render(name,center,scale,az=0,el=0,size=(700,700),persp=0):
 if not sc.camera:
  ca=bpy.data.cameras.new('Portrait');cam=bpy.data.objects.new('Portrait',ca);sc.collection.objects.link(cam);sc.camera=cam
 cam=sc.camera;ca=cam.data
 ca.type='PERSP' if persp else 'ORTHO';ca.ortho_scale=scale*S;ca.lens=persp or 55
 ca.clip_start=.005;ca.clip_end=50
 d=Vec((sin(rad(az))*cos(rad(el)),-cos(rad(az))*cos(rad(el)),sin(rad(el))))
 cam.location=pos(center)+d*(scale*S*persp/36 if persp else 4)
 cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
 sc.render.resolution_x,sc.render.resolution_y=size;sc.render.resolution_percentage=100
 sc.render.filepath=os.path.abspath('check/'+name+'.png')
 bpy.ops.render.render(write_still=True)
if 'face' in args:
 for k,a in [('head',0),('profile',90),('quarter',38),('rear',180)]:render(k,V(0,0,95),180,a,0,(810,810))
if 'front' in args:
 for k,a in [('front',0),('side',90),('back',180),('left',-90)]:render(k,V(0,0,399),822,a,0,(760,1240))
if 'extra' in args:execute('extra.py')

