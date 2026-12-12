"""Rebuild the entire scene. Run in Blender 5.2 with --factory-startup."""
import bpy,sys,os,time
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from geometry import *
from render_final import gpu,setup
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['r1','460']
label=args[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
api=None if label=='pack' else gpu()
sc.frame_start=1;sc.frame_end=900
setup(sc,api)
print('VIEW LAYER',sc.view_layers[0].cycles.use_denoising, sc.cycles.denoiser, sc.cycles.denoising_use_gpu,flush=True)
sc.unit_settings.scale_length=.24
def obj(name,data):
    thing=bpy.data.objects.new(name,data)
    sc.collection.objects.link(thing)
    return thing
def mesh(name,p,f,mat,smooth=True):
    m=bpy.data.meshes.new(name)
    m.from_pydata(p,[],f)
    m.materials.append(mat)
    if smooth:m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
    m.update()
    return obj(name,m)
def metal(name,c,rough,m=1.,grain=0.):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    n=mat.node_tree.nodes;l=mat.node_tree.links.new
    b=n.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*c,1)
    b.inputs['Metallic'].default_value=m
    b.inputs['Roughness'].default_value=rough
    if grain:
        tex=n.new('ShaderNodeTexNoise')
        coord=n.new('ShaderNodeTexCoord')
        l(coord.outputs['Object'],tex.inputs['Vector'])
        tex.inputs['Scale'].default_value=365
        tex.inputs['Detail'].default_value=2
        remap=n.new('ShaderNodeMapRange')
        remap.inputs['To Min'].default_value=rough-.075
        remap.inputs['To Max'].default_value=rough+.075
        l(tex.outputs[0],remap.inputs[0]);l(remap.outputs[0],b.inputs['Roughness'])
        bump=n.new("ShaderNodeBump")
        bump.inputs['Strength'].default_value=grain;bump.inputs['Distance'].default_value=.00052
        l(tex.outputs[0],bump.inputs['Height']);l(bump.outputs[0],b.inputs['Normal'])
    return mat
def glow(name,c,energy):
    m=bpy.data.materials.new(name)
    m.use_nodes=True;n=m.node_tree.nodes;n.clear()
    em=n.new('ShaderNodeEmission');em.inputs[0].default_value=(*c,1);em.inputs[1].default_value=energy
    m.node_tree.links.new(em.outputs[0],n.new('ShaderNodeOutputMaterial').inputs[0])
    m.cycles.emission_sampling='NONE'
    return m
ti=metal('Midnight | vapour deposited titanium',(.065,.129,.192),.253,.94,.18)
base=metal('Oxide | prism black',(.009,.019,.029),.25,.83,.11)
bronze=metal('Mandrel | rose alloy',(.71,.275,.099),.218,1,.085)
gold=metal('Vermeil | hot chamfer',(.94,.54,.247),.144)
cu=metal('Phosphor bronze | round wound',(.91,.364,.126),.196)
ag=metal('Argent | liquid conductor',(.96,.985,1),.037)
steel=metal('Reeds | ruthenium',(.385,.486,.54),.173)
teal=glow('Electroluminescent glass',(.065,.52,1),3.1)
def quads(n,k,loop=False):
    j=np.arange(n*k).reshape(n,k)
    a,b=(j,np.roll(j,-1,0)) if loop else (j[:-1],j[1:])
    return np.stack((a,b,np.roll(b,-1,1),np.roll(a,-1,1)),axis=2).reshape(-1,4).tolist()
def surface(name,p,mat,loop=False):
    return mesh(name,p.reshape(-1,3).tolist(),quads(*p.shape[:2],loop),mat)
def tube(name,p,r,mat,k=10,loop=False):
    d=unit(np.roll(p,-1,0)-np.roll(p,1,0))
    if not loop:d[0]=d[1];d[-1]=d[-2]
    ref=Z if abs(d@Z).max()<.996 else X
    a=unit(np.cross(d,ref));b=np.cross(a,d)
    q=np.arange(k)*tau/k
    pts=p[:,None,:]+np.asarray(r).reshape(-1,1,1)*(a[:,None,:]*np.cos(q)[:,None]+b[:,None,:]*np.sin(q)[:,None])
    return surface(name,pts,mat,loop)
def strip(name,contour,mat,t=None):
    if t is None:t=T
    p,d,a,b=section(t)
    return surface(name,np.stack([p+a*u+b*v for u,v in contour],axis=1),mat,t is T)
def ringprofile(x,y,w,h,r=0.1):
    path=[]
    for j,(dx,dy) in enumerate([[1,1],[-1,1],[-1,-1],[1,-1]]):
        for u in np.linspace(j*pi/2,(j+1)*pi/2,6):
            path.append((x+(w-r)*dx+r*np.cos(u),y+(h-1.6*r)*dy+1.6*r*np.sin(u)))
    return path
T=np.arange(900)*tau/900
p,d,a,b=section(T)
strip('Abyss • interior',ringprofile(0,0,.75,.74,.12),base)
tube('Helix • flux return',p-.58*a+1.055*b,.023+.004*np.sin(T*14+.4),ag,16,True)
for side in [-1,1]:
    for off in [-.012,.012]:
        tube('Induction rail',p+side*.81*a+off*4*b,.004,bronze,8,True)
    for u in [-.801,-.361]:
        tube('Lapped race',p+u*a+b*side*.922,.004,steel,8,True)
    for k in range(2):
        t0=k*pi+pi/2
        for delta in [-.19,.19]:
            for i in [-.006,.006]:
                t=t0+delta+i
                strip('Dovetail',ringprofile(0,.525*side,1.013,.423,.137),gold if i<0 else base,np.linspace(t-.0021,t+.0021,4))
        for delta in np.linspace(-.15,.15,9):
            t=np.linspace(t0+delta-.009,t0+delta+.009,5)
            strip('Hollow • baffle',ringprofile(.214,.938*side,.277,.013,.007),base,t)
        for k1 in [-.225,.225]:
            strip('Sound plate cap',ringprofile(0,.525*side,1.007,.416,.142),steel,np.linspace(k*pi+k1-.008,k*pi+k1+.008,4))

for side in [1,-1]:
    strip('Fluted resonator',ringprofile(0,.525*side,1,.41,.145),ti)
    strip('Penumbra',ringprofile(0,.13*side,.98,.033,.014),steel)
    for u in [-.82,.255,.82]:
        tube('Fillet',p+a*u+b*.93*side,.006 if u<0 else .0037,bronze if u==.255 else gold,8,True)
tube('Liquid race',edge(T),.036+.005*np.sin(22*T+.33),ag,24,True)
for u in [-.86,-.31]:
    tube('Channel bed',p+a*u-1.01*b,.009,bronze,10,True)
def stud(name,c,d,points,mat,k=24):
    u=unit(np.cross(d,Z));v=np.cross(u,d)
    q=np.arange(k)*tau/k
    return surface(name,np.stack([c+f*d+r*(np.cos(q)[:,None]*u+np.sin(q)[:,None]*v) for f,r in points]),mat)
for bank in range(2):
    for i in range(12):
        a,h,nn=wire(bank,i)
        d=unit(h-a)
        tube('Suspension %s %02d'%(bank,i),np.linspace(a,h,81),.0067-.00016*i,cu,10)
        for c,axis in [(a,d),(h,-d)]:
            stud('Anchor seat',c,axis,[(-.21,.049),(-.069,.049),(-.063,.048),(-.056,.04),(-.04,.04),(-.027,.032),(-.019,.031),(-.014,.026),(-.013,0)],bronze)
            stud('Lock',c,axis,[(-.05,.041),(-.042,.043),(-.026,.043),(-.025,.032)],base,12)
            for j in [-.021,-.056,-.073]:
                stud('Chased knurl',c,axis,[(j-.0015,.03),(j,.046),(j+.001,.046),(j+.002,.031)],steel if j!=-.021 else gold)
            stud('Jewelled socket',c,axis,[(0,.02),(.004,.019),(.006,.011),(.005,.006)],base)
            stud('Saddle',c,axis,[(.004,.013),(.007,.013),(.009,.010),(.009,.004)],steel)
            stud('Capstan',c,axis,[(-.018,.028),(-.006,.028),(0,.022),(.002,.008),(0,.005)],gold)
# Reflection cards have analytic highlights and cast no shadows.
def aim(thing,target,up='Y'):
    thing.rotation_euler=(Vector(target)-thing.location).to_track_quat('-Z',up).to_euler()
def card(loc,w,h,c,intensity,roll=0):
    m=glow('Softbox',c,intensity)
    ob=mesh('Strip reflector',[(-w/2,-h/2,0),(-w/2,h/2,0),(w/2,h/2,0),(w/2,-h/2,0)],[(0,1,2,3)],m,False)
    n=m.node_tree.nodes;l=m.node_tree.links.new
    uv=n.new('ShaderNodeTexCoord')
    v=n.new('ShaderNodeVectorMath');v.operation='SUBTRACT';v.inputs[1].default_value=(.5,.5,0)
    l(uv.outputs['Generated'],v.inputs[0])
    v1=n.new('ShaderNodeVectorMath');v1.operation='MULTIPLY';l(v.outputs[0],v1.inputs[0]);v1.inputs[1].default_value=(1,1,0)
    ll=n.new('ShaderNodeVectorMath');ll.operation='LENGTH';l(v1.outputs[0],ll.inputs[0])
    ramp=n.new('ShaderNodeMapRange');ramp.interpolation_type='SMOOTHERSTEP'
    ramp.inputs[1].default_value=.22;ramp.inputs[2].default_value=.54;ramp.inputs[3].default_value=intensity*.73;ramp.inputs[4].default_value=0
    l(ll.outputs[1],ramp.inputs[0]);l(ramp.outputs[0],n.get('Emission').inputs[1])
    ob.location=loc;aim(ob,(0,0,0))
    ob.rotation_euler.rotate_axis('Z',roll)
    ob.visible_camera=ob.visible_shadow=ob.visible_diffuse=False
def soft(loc,w,h,c,power):
    light=bpy.data.lights.new('Silk','AREA')
    light.shape='RECTANGLE';light.size=w;light.size_y=h
    light.energy=power*.7;light.color=c
    ob=obj('Silk',light);ob.location=loc;aim(ob,(0,0,0)); ob.visible_glossy=loc[2]>0
card((5,0,1),1.15,8,(.74,.9,1),10,.35)
card((-5,2,-.68),1.62,8,(.49,.8,1),12,-.28)
card((.5,5.2,-.48),8,.48,(1,.56,.3),8,-.27)
card((2,1,5),2.3,7,(1,.88,.71),8,-.42)
card((4.6,-4.9,-.44),.98,8,(.86,.91,1),8,.5)
card((-1,-5,1),6,1,(.83,.92,1),5,.33)
card((-4,-2,4),1.4,6,(.37,.62,1),7,.68)
soft((3,3.5,4),3.5,4,(.98,.86,.76),410)
soft((-4,-1,-3.5),1.8,5,(.75,.89,1),320)
soft((-1,-3,3),2,3,(.32,.54,1),195)
soft((2,-2,-3),3,3,(1,.63,.4),210)
def texture(name):
    im=bpy.data.images.load(str(root/'assets'/(name+'.exr')))
    im.pack();im.filepath='//assets/'+name+'.exr'
    return im
w=bpy.data.worlds.new('Deep field');sc.world=w;w.use_nodes=True
n=w.node_tree.nodes;l=w.node_tree.links.new
env=n.new('ShaderNodeTexEnvironment');env.image=texture('deep')
bg=n.get('Background');l(env.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.54
w.cycles.sampling_method='NONE'
rot=n.new('ShaderNodeVectorRotate');rot.inputs['Axis'].default_value=(-.584,-.812,0);rot.inputs['Angle'].default_value=1.492
l(n.new('ShaderNodeTexCoord').outputs['Generated'],rot.inputs[0]);l(rot.outputs[0],env.inputs[0])
bg.inputs[1].default_value=.24
spiral=texture('spiral')
for reflection in [True,False]:
    m=glow('Star nursery | reflection' if reflection else 'Star nursery | direct',(1,1,1),.84 if reflection else .48)
    n=m.node_tree.nodes;l=m.node_tree.links.new
    im=n.new('ShaderNodeTexImage');im.image=spiral
    add=n.new('ShaderNodeVectorMath');add.operation='ADD';add.inputs[1].default_value=(.002,.004,.009)
    l(im.outputs[0],add.inputs[0]);l(add.outputs[0],n.get('Emission').inputs[0])
    coords=np.linspace(-1,1,81)
    xx,yy=np.meshgrid(coords,coords)
    radius=1.30 if reflection else .55
    xx1=xx*radius;yy1=yy*radius*(.78 if reflection else .62)
    buf=np.stack((xx1*.94-yy1*.34,xx1*.34+yy1*.94,-1+0*yy),axis=-1)
    if not reflection:buf+=V(-.152,.014,0)
    else:
        r=np.hypot(xx1,yy1)
        buf[:,:,:2]*=np.sinc(r[:,:,None]/pi)
        buf[:,:,2]=-np.cos(r)
    ob=mesh('Star nursery',(190*buf).reshape(-1,3).tolist(),np.asarray(quads(*xx.shape)).tolist(),m,False)
    uv=ob.data.uv_layers.new()
    uv.data.foreach_set('uv',np.stack([xx.ravel(),yy.ravel()],axis=-1)[np.asarray(quads(*xx.shape)).ravel()].astype('f').ravel()*.5+.5)
    ob.visible_camera=not reflection;ob.visible_glossy=reflection
    if not reflection:
        # Blend the attenuated disk into the continuous sky, including its stars.
        tex=n.new('ShaderNodeTexCoord')
        dist=n.new('ShaderNodeVectorMath');dist.operation='DISTANCE'
        dist.inputs[1].default_value=(.5,.5,0);l(tex.outputs['UV'],dist.inputs[0])
        fade=n.new('ShaderNodeMapRange');fade.interpolation_type='SMOOTHSTEP'
        fade.inputs[1].default_value=.37;fade.inputs[2].default_value=.485
        l(dist.outputs[1],fade.inputs[0])
        ms=n.new('ShaderNodeMixShader');l(fade.outputs[0],ms.inputs[0]);l(n.get('Emission').outputs[0],ms.inputs[1])
        l(n.new('ShaderNodeBsdfTransparent').outputs[0],ms.inputs[2])
        l(ms.outputs[0],n.get('Material Output').inputs[0])
    ob.visible_shadow=ob.visible_diffuse=False
cam=obj('Tidal orbit',bpy.data.cameras.new('Macro'));sc.camera=cam
cam.data.clip_start=.003;cam.data.clip_end=500
cam.data.dof.use_dof=True
cam.data.dof.aperture_blades=9
def view(eye,subject,lens,stop,roll=0):
    cam.location=eye
    axis=unit(np.array(eye)-subject)
    R=unit(np.cross(Y if abs(axis[1])<.98 else Z,axis))
    U=np.cross(axis,R)
    cam.rotation_euler=Matrix((R,U,axis)).transposed().to_euler()
    cam.rotation_euler.rotate_axis('Z',roll)
    cam.data.lens=lens;cam.data.dof.aperture_fstop=stop
    cam.data.dof.focus_distance=length(axis*(length(np.array(eye)-subject)))
for j in range(9):
    n,k=((87,72) if j<4 else (169,64) if j==4 else (35,24))
    surface('Silver '+str(j),np.zeros((n,k,3)),ag)
code=(root/'geometry.py').read_text()+'\nevents='+repr(__import__('score').events)+'\n'+(root/'motion.py').read_text()+'\n'+(root/'handler.py').read_text()
text=bpy.data.texts.new('loom.py')
text.write(code)
text.use_module=True
exec(compile(code,'loom.py','exec'),{})
def checks():
    out=root/'studies'/label;out.mkdir(parents=True,exist_ok=True)
    for a in args[1:]:
        f=int(a)
        if (out/f"{f:04d}.png").exists() and (out/f"{f:04d}.png").read_bytes().endswith(bytes.fromhex("49454e44ae426082")):continue
        sc.frame_set(f)

        setup(sc,api,720 if label.startswith('hq') else 460,56 if label.startswith('hq') else 12)
        if label.endswith('oidn'):sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_prefilter='ACCURATE'
        sc.render.filepath=str(out/f'{f:04d}.png')
        start=time.time()
        bpy.ops.render.render(write_still=True)
        print('CHECK',f,'SECONDS',round(time.time()-start,3),flush=True)
checks()
if label=='pack':
    sc.frame_set(1)
    setup(sc,api,1080,64)
    sc.render.filepath='//frames/frame_'
    sc['variant']='silver-02'
    bpy.context.preferences.filepaths.save_version=0
    for im in bpy.data.images:
        if im.source=='FILE':
            assert im.packed_file
            for part in im.packed_files:part.filepath=im.filepath
            print('Packed',im.name,im.filepath,im.packed_file.size)
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'final.blend'),check_existing=False,compress=False,relative_remap=False)
