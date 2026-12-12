"""Cycles lighting, camera moves and production stills for Linnet TT."""
import bpy, sys, os, time, math, json
from mathutils import Vector as V
from math import pi, sin, cos, radians
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def device(scene):
    scene.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX','CUDA','HIP','ONEAPI'):
        try:
            prefs.compute_device_type=backend
            prefs.refresh_devices()
            for d in prefs.devices:
                d.use=d.type==backend
            enabled=[d.name for d in prefs.devices if d.use]
            if enabled:break
        except Exception: continue
    else: raise RuntimeError('No compatible GPU, refusing CPU fallback')
    print('Confirmed render device',backend,enabled,flush=True)
    scene.cycles.device='GPU'
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_prefilter='ACCURATE'
    if hasattr(scene.cycles,'denoising_use_gpu'):scene.cycles.denoising_use_gpu=True
    scene.cycles.max_bounces=7
    scene.cycles.diffuse_bounces=2
    scene.cycles.glossy_bounces=4
    scene.cycles.transparent_max_bounces=6
    scene.cycles.transmission_bounces=6
    scene.cycles.caustics_reflective=False
    scene.cycles.caustics_refractive=False
    scene.cycles.sample_clamp_indirect=3
    scene.cycles.blur_glossy=.7
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.use_animated_seed=False
    scene.cycles.seed=67
    scene.render.use_persistent_data=True
    scene.render.resolution_percentage=100
    scene.render.fps=30
    scene.frame_start=1
    scene.frame_end=360
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='8'
    scene.render.image_settings.compression=12

def studio(scene):
    folder=bpy.data.collections.new('STUDIO    /    six banks • infinity sweep')
    scene.collection.children.link(folder)
    world=bpy.data.worlds.new('Pearl skylight')
    scene.world=world
    world.use_nodes=True
    world.node_tree.nodes.get('Background').inputs[0].default_value=(.785,.805,.88,1)
    world.node_tree.nodes.get('Background').inputs[1].default_value=.285
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=-.63
    # Circular cove leaves the optical axis free through a full revolution.
    profile=[(.05,0),(4.5,0)]
    for j in range(1,33):
        theta=j*pi/64
        profile.append((4.5+2*sin(theta),2*(1-cos(theta))))
    profile.extend([(6.5,5),(6.5,14)])
    K=96
    verts=[(r*cos(2*pi*i/K),r*sin(2*pi*i/K),z) for r,z in profile for i in range(K)]
    faces=[tuple(range(K))]
    for j in range(len(profile)-1):
        for i in range(K):
            a=j*K+i;b=j*K+(i+1)%K
            faces.append((a,a+K,b+K,b))
    me=bpy.data.meshes.new('Cream cyclorama')
    me.from_pydata(verts,[],faces); me.update()
    me.polygons.foreach_set('use_smooth',[True]*len(faces))
    floor=bpy.data.objects.new('Silk floor • infinite radius',me); folder.objects.link(floor)
    m=bpy.data.materials.new('Vanilla studio paper')
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(.714,.643,.519,1)
    p.inputs['Roughness'].default_value=.446
    p.inputs['Specular IOR Level'].default_value=.235
    p.inputs['Emission Color'].default_value=(.71,.611,.488,1)
    p.inputs['Emission Strength'].default_value=.12
    me.materials.append(m)
    def light(name,c,target,power,width,height,color):
        data=bpy.data.lights.new(name,'AREA')
        data.shape='RECTANGLE'
        data.energy=power
        data.size=width;data.size_y=height
        data.color=color
        ob=bpy.data.objects.new(name,data);folder.objects.link(ob)
        ob.location=c
        ob.rotation_euler=(V(target)-V(c)).to_track_quat('-Z','Y').to_euler()
        return ob
    light('01 • key silk',(.68,-1.48,2.59),(.04,0,.42),160,2.45,1.42,(1,.917,.824))
    light('02 • cool return',(-1.65,1.76,1.77),(0,0,.53),145,1.7,1.15,(.794,.888,1))
    light('03 • rim strip',(.29,1.16,2.48),(.25,0,.55),200,2.6,.46,(1,.985,.944))
    light('04 • ceiling',(-.58,-.02,3.45),(0,0,.42),90,2.6,2.6,(1,.948,.896))
    light('05 • nose strip',(2.5,.15,1.13),(.35,0,.59),54,.56,1.93,(.85,.92,1))
    light('06 • rear strip',(-2.13,-.64,1.05),(-.2,0,.49),68,.48,1.5,(1,.956,.888))
    # Black flags seen only in specular reflections, for crisp shape in the metal.
    mat=bpy.data.materials.new('Negative fill • velvet')
    mat.use_nodes=True
    b=mat.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(.009,.01,.013,1)
    b.inputs['Specular IOR Level'].default_value=0
    for j,(a,w,z,h) in enumerate([(-95,3.7,.58,.55),(95,3.4,.68,.52),(5,1.89,.38,.65),(-175,1.94,.47,.78),(-49,.67,1.03,1.80),(134,.6,1.47,2.63)]):
        me=bpy.data.meshes.new('Flag')
        me.from_pydata([(0,s*w*.5,t*h*.5) for s,t in [(-1,-1),(-1,1),(1,1),(1,-1)]],[],[(0,1,2,3)])
        ob=bpy.data.objects.new('Flag %d'%j,me);folder.objects.link(ob)
        ob.location=(2.15*cos(radians(a)),2.15*sin(radians(a)),z)
        ob.rotation_euler.z=radians(a)
        me.materials.append(mat)
        ob.visible_camera=ob.visible_shadow=ob.visible_diffuse=ob.visible_transmission=ob.visible_volume_scatter=False
    cam=bpy.data.cameras.new('Portrait • 6 x 7')
    cam.sensor_fit='HORIZONTAL'
    cam.sensor_width=36
    cam.clip_start=.018
    cam.clip_end=50
    cam.dof.aperture_blades=9
    obj=bpy.data.objects.new('Linnet • product camera',cam);folder.objects.link(obj)
    scene.camera=obj
    setup(scene,'hero')

def setup(scene,view='hero',angle=None):
    cam=scene.camera
    c=cam.data
    c.dof.use_dof=False
    c.shift_x=c.shift_y=0
    if view in ('hero','spin','broad','back','head','other','tail','rear34'):
        if angle is None:
            angle={'hero':32,'spin':30,'broad':90,'back':180,'head':0,'other':-90,'tail':-144,'rear34':140}[view]
        a=radians(angle)
        h=1.67 if view=='hero' else .74
        dist=3.86
        target=V((0,0,.502))
        loc=V((dist*cos(a),-dist*sin(a),h))
        # Projections of extremal circles, including tyre section and clip-ons.
        pts=[]
        for x in (-.7,.7):
            for i in range(96):
                t=2*pi*i/96
                for y in [-.034,.034]:
                    pts.append(V((x+.334*cos(t),y,.33+.334*sin(t))))
        for y in [-1,1]:
            pts.extend([V((.26,.346*y,.882)),V((.46,.12*y,1.112)),V((-.9,y*.19,.278)),V((-.96,y*.11,.585))])
        for k in range(3):
            f=(target-loc).normalized()
            right=f.cross(V((0,0,1))).normalized()
            up=right.cross(f)
            xs=[(p-loc).dot(right)/(p-loc).dot(f) for p in pts]
            ys=[(p-loc).dot(up)/(p-loc).dot(f) for p in pts]
            target+=right*(max(xs)+min(xs))*dist*.5+up*(max(ys)+min(ys))*dist*.5
        w=(max(xs)-min(xs))/.903
        height=(max(ys)-min(ys))/(1.25*.884)
        # Soft maximum to avoid a speed discontinuity near nose-on views.
        fit=.5*(w+height+math.sqrt((w-height)**2+.00155))
        c.lens=36/fit
    else:
        location,target,focus,lens,stop={
           'closeup-1':((.327,-1.013,.598),(.053,-.11,.45),(.096,-.151,.476),52,4.3),
           'closeup-2':((1.422,-1.081,.564),(.68,-.047,.358),(.703,-.11,.348),58,4.5),
           'closeup-3':((-.144,-.112,1.69),(.314,0,.908),(.448,-.048,1.04),44.0,3.7)
        }[view]
        loc=V(location);target=V(target)
        c.lens=lens
        if view=='closeup-3':
            c.shift_y=-.07
            c.shift_x=.021
        c.dof.use_dof=True
        c.dof.focus_distance=(V(focus)-loc).dot((target-loc).normalized())
        c.dof.aperture_fstop=stop
    cam.location=loc
    cam.rotation_euler=(target-loc).to_track_quat('-Z','Y').to_euler()

def render(scene,name,w,h,samples):
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.cycles.samples=samples
    t=time.perf_counter()
    out=ROOT/(name+'.png')
    out.parent.mkdir(exist_ok=True,parents=True)
    scene.render.filepath=str(out)
    bpy.ops.render.render(write_still=True)
    dt=time.perf_counter()-t
    print('RENDERED',name,w,h,samples,round(dt,3),'s',flush=True)
    return dt
def preview(scene,prefix,views,size=480,samples=5):
    for v in views:
        setup(scene,v)
        render(scene,'previews/'+prefix+'-'+v,size,int(size*1.25),samples)

