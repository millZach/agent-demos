def look(obj,direction):obj.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
def setup():
    bpy.ops.object.camera_add();cam=C.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.001
    for k,(loc,pow,size) in enumerate([((-2,-4,5),112,4),((.8,1.7,3),57,2)]):
        bpy.ops.object.light_add(type='AREA',location=loc)
        ob=C.object;ob.data.energy=pow;ob.data.shape='DISK';ob.data.size=size
        look(ob,V((0,0,1))-V(loc))
    return cam
def snap(name,focus=(0,0,404),z=840,angle=0, elev=0,size=(560,960),persp=0):
    cam=sc.camera;az=radians(angle);alt=radians(elev)
    d=V((sin(az)*cos(alt),-cos(az)*cos(alt),sin(alt)))
    cam.location=world(focus)+d*(persp or 5)
    look(cam,-d)
    cam.data.type='PERSP' if persp else 'ORTHO'
    cam.data.ortho_scale=z*S
    if persp:cam.data.lens=36*persp/(z*S)
    sc.render.resolution_x,sc.render.resolution_y=size
    sc.render.filepath=os.path.join(os.getcwd(),'checks',name+'.png')
    bpy.ops.render.render(write_still=True)
setup()
if 'head' in args:
    for i,a in enumerate([0,90,180,33]):
        snap('head'+str(i),(0,8 if i!=1 else 37,110),226 if i!=1 else 255,a,0 if i!=3 else 7,(640,640),.85 if i==3 else 0)
if 'full' in args:
    for i,a in enumerate([0,90,180,36]):
        snap('full'+str(i),(0,0,402),822,a,0 if i!=3 else 6,(640,1100),4 if i==3 else 0)
if 'palms' in args:
    for i,a in enumerate([0,95,180,-36]):snap('palm'+str(i),(178,-10,385),102,a,0,(650,650))
if 'flex' in args:
    for f in [0,20,40,60,16]:
        show(hands,f)
        snap('flex'+str(f),(178,-11,383),98,0,0,(540,540))
    show(hands,20)
    for a in [55,180,-65]:snap('fist'+str(a),(178,-20,381),80,a,10,(480,480))
if 'gait' in args:
    for f in [0,3,6,9,12,15,18,21]:
        show(walk,f)
        snap('step'+str(f),(0,0,407),816,90,0,(410,810))
    for f in [0,6,12]:
        show(walk,f)
        snap('chase'+str(f),(0,0,407),838,163,8,(455,820),3.85)
        snap('towards'+str(f),(0,0,407),838,-13,5,(455,820),3.85)
if 'detail' in args:
    rig.animation_data.action=None;ad.pose_position='REST';sc.frame_set(0)
    for i,b in enumerate([0,90,27]):
        snap('close'+str(i),(0,4,121),243,b,0,(594,594))
    snap('shoes',(0,-18,711),248,26,5,(598,499))
    snap('belt',(0,-8,328),228,-24,5,(584,584))
    snap('figure',(0,0,401),830,0,0,(574,1014))
    ad.pose_position='POSE';show(walk,0)
if 'handside' in args:
    for f in [20,40,60]:
        show(hands,f)
        for i,a in enumerate([64,-25]):
            snap('pose'+str(f)+'-'+str(i),(178,-19,381),90 if f<60 else 107,a,2,(405,405))
    show(walk,0)
