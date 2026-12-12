"""SUNDOG - scene builder, animation and headless renderer. Run in Blender."""
import sys,os,pathlib,time,random,pickle,json,math,argparse
from math import pi,tau,sin,cos,exp,sqrt,floor,atan2
import numpy as np
import bpy
from mathutils import Vector,Matrix,Euler,Quaternion
from bpy_extras.object_utils import world_to_camera_view
ROOT=pathlib.Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0,str(ROOT))
parser=argparse.ArgumentParser()
parser.add_argument('--out',default='tests')
parser.add_argument('--size',type=int,default=368)
parser.add_argument('--samples',type=int,default=4)
parser.add_argument('--frames',default='1,75,95,127,165,231,330,360,398,420,428,440,554')
parser.add_argument('--save',action='store_true')
parser.add_argument('--skip',action='store_true')
parser.add_argument('--preview',action='store_true')
parser.add_argument('--bench',action='store_true')
opts=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
folder=ROOT/opts.out
folder.mkdir(exist_ok=True)
scene=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
devices=[]
for d in prefs.devices:
    d.use=d.type=='OPTIX'
    if d.use: devices.append(d.name)
assert devices, 'OptiX required'
print('CYCLES GPU OptiX',devices,flush=True)
scene.render.engine='CYCLES'
scene.cycles.device='GPU'
scene.render.use_persistent_data=True
scene.cycles.use_adaptive_sampling=False
scene.cycles.samples=opts.samples
scene.cycles.use_denoising=True
scene.cycles.denoiser='OPTIX'
scene.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
scene.cycles.max_bounces=3
scene.cycles.diffuse_bounces=1
scene.cycles.glossy_bounces=2
scene.cycles.transmission_bounces=2
scene.cycles.transparent_max_bounces=3
scene.cycles.sample_clamp_indirect=3
scene.cycles.blur_glossy=.7
scene.cycles.seed=214
scene.render.resolution_x=opts.size
scene.render.resolution_y=opts.size*5//4
scene.render.resolution_percentage=100
scene.render.fps=30
scene.frame_start=1;scene.frame_end=600
scene.render.film_transparent=False
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.compression=10
scene.render.threads_mode='FIXED'; scene.render.threads=4
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.08
world=bpy.data.worlds.new('Tobacco sky')
world.use_nodes=True; scene.world=world
rng=random.Random(498)
rnd=rng.uniform
prng=np.random.default_rng(732)
V=Vector
def norm(x): return V(x).normalized()
def clamp(x,a=0,b=1):return min(b,max(a,x))
def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)
def ss(a,b,x):return smooth((x-a)/(b-a))
def mix(a,b,t):return a+(b-a)*t
def key(f,values):
    # Shape-preserving cubic interpolation at hand-authored poses.
    if f<=values[0][0]:return np.array(values[0][1:],float)
    if f>=values[-1][0]:return np.array(values[-1][1:],float)
    for i in range(len(values)-1):
        if f<=values[i+1][0]:break
    a=np.array(values[max(0,i-1)],float)
    b=np.array(values[i],float)
    c=np.array(values[i+1],float)
    d=np.array(values[min(len(values)-1,i+2)],float)
    h=c[0]-b[0]; x=(f-b[0])/h
    deriv=(c[1:]-b[1:])/h
    def slope(a,b):
        return np.divide(2*a*b,a+b,out=np.zeros_like(a),where=(a*b>0))
    m0=slope((b[1:]-a[1:])/max(.0001,b[0]-a[0]),deriv)
    m1=slope(deriv,(d[1:]-c[1:])/max(.0001,d[0]-c[0]))
    return mix(b[1:],c[1:],x*x*(3-2*x))+x*(1-x)*h*(m0*(1-x)-m1*x)
def obj(name,data,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,data)
    scene.collection.objects.link(o)
    if parent:o.parent=parent
    o.location=loc
    return o
def mesh(name,verts,faces,material,loc=(0,0,0),smoothly=False,mids=None,parent=None):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces);data.update()
    for m in (material if type(material) in (list,tuple) else [material]): data.materials.append(m)
    if mids is not None:data.polygons.foreach_set('material_index',np.array(mids,'i'))
    if smoothly:data.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    return obj(name,data,loc,parent)
def attr(o,name,x):
    z=o.data.attributes.new(name,type='FLOAT_VECTOR',domain='POINT')
    z.data.foreach_set('vector',np.asarray(x,dtype='f').ravel())
def links(m):return m.node_tree.links
def put(m,node,sock,x):
    port=node.inputs[sock]
    if hasattr(x,'is_output'):links(m).new(x,port)
    elif port.type=='RGBA':port.default_value=(*x[:3],1) if isinstance(x,(tuple,list,np.ndarray)) else (x,x,x,1)
    else:port.default_value=x
    return port
def node(m,name,**kwargs):
    n=m.node_tree.nodes.new('ShaderNode'+name)
    n.location=(len(m.node_tree.nodes)%7*210,-len(m.node_tree.nodes)//7*260)
    for k,v in kwargs.items():setattr(n,k,v)
    return n
def mathnode(m,op,a,b=None):
    n=node(m,'Math',operation=op);put(m,n,0,a)
    if b is not None:put(m,n,1,b)
    return n.outputs[0]
def vec(m,op,a,b):
    n=node(m,'VectorMath',operation=op);put(m,n,0,a);put(m,n,1,b)
    return n.outputs[1 if op=='DOT_PRODUCT' else 0]
def parts(m,v):
    n=node(m,'SeparateXYZ');put(m,n,0,v)
    return n.outputs
def xyz(m,a,b,c):
    n=node(m,'CombineXYZ')
    for i,x in enumerate((a,b,c)):put(m,n,i,x)
    return n.outputs[0]
def noisy(m,v,s=1,detail=5,rough=.63,warp=0,color=False):
    n=node(m,'TexNoise')
    for i,x in [('Vector',v),('Scale',s),('Detail',detail),('Roughness',rough),('Distortion',warp)]:put(m,n,i,x)
    return n.outputs['Color' if color else 'Fac']
def color(m,x,stops,method='EASE'):
    n=node(m,'ValToRGB')
    cr=n.color_ramp; cr.interpolation=method
    for i,(pos,c) in enumerate(stops):
        e=cr.elements[i] if i<2 else cr.elements.new(pos)
        e.position=pos;e.color=(*c,1.)
    put(m,n,'Fac',x)
    return n.outputs[0]
def blend(m,x,a,b,method='MIX'):
    n=node(m,'MixRGB',blend_type=method)
    for i,y in enumerate((x,a,b)):put(m,n,i,y)
    return n.outputs[0]
def base(m):return m.node_tree.nodes.get('Principled BSDF')
def setbs(m,k,v):return put(m,base(m),k,v)
def mat(name,c=(.2,.2,.2),rough=.5,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    setbs(m,'Base Color',c);setbs(m,'Roughness',rough);setbs(m,'Metallic',metal)
    return m
def emission(m,c,st=1):
    n=node(m,'Emission');put(m,n,0,c);put(m,n,1,st)
    return n.outputs[0]
def output(m,s):put(m,m.node_tree.nodes.get('Material Output'),'Surface',s)
def mixshader(m,a,b,t):
    n=node(m,'MixShader')
    for i,x in enumerate([t,a,b]):put(m,n,i,x)
    return n.outputs[0]
def bump(m,y,amp,strength=.5):
    n=node(m,'Bump');put(m,n,'Distance',amp);put(m,n,'Strength',strength);put(m,n,'Height',y)
    setbs(m,'Normal',n.outputs[0])
def coords(m,space='Object'):return node(m,'TexCoord').outputs[space]
def grain(m,v,s,amp,detail=3):bump(m,noisy(m,v,s,detail),amp,.54)
def noise_mat(name,lo,hi,scale,grain_scale,bump_h,rough=.62,metal=0,stretch=(1,1,1),warp=.1):
    m=mat(name,rough=rough,metal=metal)
    v=vec(m,'MULTIPLY',coords(m),stretch)
    y=noisy(m,v,scale,6,.65,warp)
    setbs(m,'Base Color',color(m,y,[(.28,lo),(.72,hi)]))
    grain(m,v,grain_scale,bump_h)
    return m
def haze(m,scale=.007,sky=(1.22,.76,.43),lim=1):
    camera=node(m,'CameraData').outputs['View Distance']
    d=mathnode(m,'MULTIPLY',camera,-scale)
    t=mathnode(m,'MULTIPLY',mathnode(m,'SUBTRACT',1,mathnode(m,'EXPONENT',d)),lim)
    output(m,mixshader(m,base(m).outputs[0],emission(m,sky),t))
def luminous(name,c,strength):
    m=mat(name)
    output(m,emission(m,c,strength))
    return m
def rings_mesh(name,rows,m,loc=(0,0,0),smoothly=True,parent=None,cap=True):
    w=len(rows[0]);n=len(rows)
    fs=[(a*w+j,a*w+(j+1)%w,(a+1)*w+(j+1)%w,(a+1)*w+j) for a in range(n-1) for j in range(w)]
    if cap:fs.extend([tuple(range(w-1,-1,-1)),tuple(range(w*(n-1),w*n))])
    return mesh(name,[p for row in rows for p in row],fs,m,loc,smoothly,parent=parent)
def oval(name,loc,sc,m,parent=None,rot=(0,0,0),seg=36):
    rows=[]
    for j in range(seg//2+1):
        z=pi*(j/(seg//2)-.5)*.9999
        rows.append([(sc[0]*cos(z)*cos(tau*i/seg),sc[1]*cos(z)*sin(tau*i/seg),sc[2]*sin(z)) for i in range(seg)])
    o=rings_mesh(name,rows,m,loc,parent=parent);o.rotation_euler=rot
    return o
def turn(name,axis,profile,m,loc,parent=None,seg=96,wave=0):
    rows=[]
    for x,r in profile:
        row=[]
        for j in range(seg):
            a=tau*j/seg
            rr=r*(1+wave*(sin(4*a+x*11)+.55*sin(16*a+x*23)))
            p=(x,rr*cos(a),rr*sin(a))
            row.append(p if axis=='x' else (p[1],p[2],p[0]))
        rows.append(row)
    return rings_mesh(name,rows,m,loc,True,parent)
def light(name,kind,loc,look,c,energy,size=1,height=None):
    data=bpy.data.lights.new(name,kind)
    data.energy=energy;data.color=c
    if kind=='AREA':
        data.shape='RECTANGLE' if height else 'DISK';data.size=size
        if height:data.size_y=height
    if kind=='SUN':data.angle=size
    if kind=='POINT':data.shadow_soft_size=size
    o=obj(name,data,loc)
    o.rotation_euler=(V(look)-V(loc)).to_track_quat('-Z','Y').to_euler()
    return o
def lines(name,paths,material,parent=None,depth=.001,resolution=0):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=depth
    c.bevel_resolution=resolution;c.resolution_u=1;c.use_fill_caps=True
    for path in paths:
        s=c.splines.new('POLY');s.points.add(len(path)-1)
        for i,p in enumerate(path):
            s.points[i].co=(*p[:3],1)
            if len(p)==4:s.points[i].radius=p[3]
    c.materials.append(material)
    return obj(name,c,parent=parent)
cam=obj('Hand-held camera',bpy.data.cameras.new('Spherical glass'))
cam.data.sensor_fit='HORIZONTAL'
cam.data.sensor_width=36
cam.data.clip_start=.002
cam.data.clip_end=1200
cam.data.dof.use_dof=True
cam.data.dof.aperture_blades=9
scene.camera=cam
def stage(name):
    t=time.perf_counter()
    with open(ROOT/(name+'.py'),encoding='utf-8-sig') as fp:exec(compile(fp.read(),name+'.py','exec'),globals())
    print(name,'built in %.3fs'%(time.perf_counter()-t),flush=True)
stage('land')
stage('fruit')
stage('rivulets')
stage('figure')
stage('flight')
stage('perform')

