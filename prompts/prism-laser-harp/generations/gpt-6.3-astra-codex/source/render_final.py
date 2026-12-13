"""The Prism Laser Harp • build with Blender 5.2 in background mode.
blender -b --factory-startup -P render_final.py -- --out film --save --render
Everything below is authored in metres. All animation is baked into portable F-curves.
"""
import bpy, math, sys, os, argparse, random, time
from pathlib import Path
from mathutils import Vector as V, Quaternion, Matrix
from math import pi, tau, sin, cos, radians as rad, sqrt, exp, atan2
from array import array
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from performance import *

P=argparse.ArgumentParser()
P.add_argument('--out',default='film')
P.add_argument('--width',type=int,default=1440)
P.add_argument('--samples',type=int,default=96)
P.add_argument('--frames',default='')
P.add_argument('--start',type=int,default=0)
P.add_argument('--end',type=int,default=FRAMES-1)
P.add_argument('--step',type=int,default=1)
P.add_argument('--save',action='store_true')
P.add_argument('--render',action='store_true')
P.add_argument('--draft',action='store_true')
P.add_argument('--views',action='store_true')
args=P.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
OUT=Path(args.out).resolve()
OUT.mkdir(exist_ok=True,parents=True)
t0=time.monotonic()
rng=random.Random(4163)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='Prism | Sonata in glass'
scene.render.engine='CYCLES'
scene.render.resolution_x=args.width
scene.render.resolution_y=args.width*5//4
scene.render.resolution_percentage=100
scene.render.fps=FILM_FPS
scene.frame_start=0
scene.frame_end=FRAMES-1
scene.render.use_persistent_data=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.color_depth='8'
scene.render.image_settings.compression=12
scene.render.film_transparent=False
scene.render.use_motion_blur=True
scene.render.motion_blur_shutter=.31
scene.render.compositor_device='GPU'
scene.render.compositor_precision='FULL'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - High Contrast'
scene.view_settings.exposure=-1.48
cy=scene.cycles
cy.samples=args.samples
cy.use_adaptive_sampling=args.samples>20
cy.adaptive_threshold=.016
cy.adaptive_min_samples=10
cy.max_bounces=10
cy.diffuse_bounces=1
cy.glossy_bounces=4
cy.transmission_bounces=9
cy.transparent_max_bounces=12
cy.volume_bounces=0
cy.caustics_reflective=False
cy.caustics_refractive=False
cy.sample_clamp_indirect=14
cy.blur_glossy=.12
cy.filter_width=1.22
cy.use_denoising=True
cy.denoiser='OPTIX'
cy.denoising_use_gpu=True
cy.denoising_input_passes='RGB_ALBEDO_NORMAL'
cy.device='GPU'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.get_devices_for_type('OPTIX')
for d in prefs.devices: d.use=d.type=='OPTIX'
devices=[d.name for d in prefs.devices if d.use]
print('CYCLES / OptiX + GPU denoiser:', devices, flush=True)
if not devices: raise RuntimeError('This film requires an OptiX GPU')
W=scene.world=bpy.data.worlds.new('Blue hour')
W.use_nodes=True
W.node_tree.nodes['Background'].inputs[0].default_value=(.055,.077,.114,1)
W.node_tree.nodes['Background'].inputs[1].default_value=.20

def section(name):
    global COL
    COL=bpy.data.collections.new(name)
    scene.collection.children.link(COL)
def obj(name,data=None,p=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,data)
    COL.objects.link(o)
    if parent is not None: o.parent=parent
    o.location=p
    if data is None: o.empty_display_type='PLAIN_AXES';o.empty_display_size=.07
    return o
def link(g,a,b,i=0,j=0):g.links.new(a.outputs[i],b.inputs[j])
def node(g,t,**args):
    n=g.nodes.new(t)
    for k,v in args.items():setattr(n,k,v)
    return n
def material(name):
    m=bpy.data.materials.new(name);m.use_nodes=True
    g=m.node_tree;g.nodes.clear()
    return m,g,node(g,'ShaderNodeOutputMaterial')
def layout(g):
    def arrange(n,x,y):
        n.location=(x,y)
        for i,l in enumerate([lk for s in n.inputs for lk in s.links]):
            if l.from_node.location.x>x-220:arrange(l.from_node,x-260, y-340*i)
    for n in g.nodes:
        if n.type=='OUTPUT_MATERIAL': arrange(n,680,0)
def animate(block,path,vals,start=0,frames=None,idx=None):
    # Interpolate measured poses at the frame rate. The .blend needs no script callbacks.
    if frames is None: frames=list(range(start,start+len(vals)))
    if not vals:return
    ad=block.animation_data_create()
    if not ad.action:ad.action=bpy.data.actions.new(block.name+' • score')
    count=1 if idx is not None or isinstance(vals[0],(float,int)) else len(vals[0])
    for j in range(count):
        ch=idx if idx is not None else j
        fc=ad.action.fcurve_ensure_for_datablock(block,path,index=ch)
        fc.keyframe_points.add(len(vals))
        points=fc.keyframe_points
        coords=array('f')
        for f,v in zip(frames,vals):coords.extend((f*RATE,v if count==1 else v[j]))
        points.foreach_set('co',coords)
        for kp in points:kp.interpolation='LINEAR'
        fc.update()
def animsocket(s,vals,**kw):
    animate(s.id_data,s.path_from_id('default_value'),vals,**kw)

def metal(name,color,met,rough,kind='',coat=.0):
    m,g,end=material(name)
    bs=node(g,'ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Metallic'].default_value=met
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Coat Weight'].default_value=coat
    bs.inputs['Coat Roughness'].default_value=.025 if kind=='floor' else .12
    link(g,bs,end)
    if kind:
        coord=node(g,'ShaderNodeTexCoord')
        a=node(g,'ShaderNodeTexNoise')
        a.inputs['Scale'].default_value={'stone':2.6,'floor':5.5,'brush':146,'matte':140}[kind]
        a.inputs['Detail'].default_value=5
        a.inputs['Roughness'].default_value=.68
        link(g,coord,a,'Object')
        if kind=='brush':
            bs.inputs['Anisotropic'].default_value=.36
            v=node(g,'ShaderNodeVectorMath',operation='MULTIPLY')
            v.inputs[1].default_value=(.46,2.2,7.6);link(g,coord,v,'Object');link(g,v,a)
        ramp=node(g,'ShaderNodeValToRGB')
        lo,hi=ramp.color_ramp.elements
        lo.position=.23;hi.position=.76
        var={'stone':.65,'floor':.45,'brush':.125,'matte':.18}[kind]
        lo.color=(*(x*(1-var) for x in color),1)
        hi.color=(*(x*(1+var) for x in color),1)
        link(g,a,ramp);link(g,ramp,bs,0,'Base Color')
        mr=node(g,'ShaderNodeMapRange')
        mr.inputs[3].default_value=rough*.54;mr.inputs[4].default_value=rough*1.5
        link(g,a,mr);link(g,mr,bs,0,'Roughness')
        b=node(g,'ShaderNodeBump')
        b.inputs['Strength'].default_value={'stone':.68,'floor':.10,'brush':.115,'matte':.16}[kind]
        b.inputs['Distance'].default_value={'stone':.025,'floor':.000048,'brush':.000085,'matte':.00035}[kind]
        if kind=='stone':
            d=node(g,'ShaderNodeTexNoise')
            d.inputs['Scale'].default_value=105;d.inputs['Detail'].default_value=3.
            link(g,coord,d,'Object')
            mix=node(g,'ShaderNodeMath',operation='MULTIPLY_ADD')
            mix.inputs[1].default_value=.44
            link(g,d,mix);link(g,a,mix,0,2);link(g,mix,b,0,'Height')
        else:link(g,a,b,0,'Height')
        link(g,b,bs,0,'Normal')
    layout(g);m.diffuse_color=(*color,1)
    return m
def luminous(name,col,power,add=False,profile=False):
    m,g,end=material(name)
    light=node(g,'ShaderNodeEmission');light.inputs[0].default_value=(*col,1);light.inputs[1].default_value=power
    if profile:
        attr=node(g,'ShaderNodeAttribute',attribute_name='flux')
        mul=node(g,'ShaderNodeMath',operation='MULTIPLY')
        mul.inputs[1].default_value=power
        link(g,attr,mul,'Fac');link(g,mul,light,0,1)
        ctrl=mul.inputs[1]
    else:ctrl=light.inputs[1]
    if 'ion core' in name or 'Broadband' in name or 'Resonance' in name:
        depth=node(g,'ShaderNodeLightPath')
        ramp=node(g,'ShaderNodeMapRange')
        ramp.inputs[1].default_value=0.;ramp.inputs[2].default_value=1.055
        ramp.inputs[3].default_value=1.;ramp.inputs[4].default_value=.028 if 'Broadband' in name else .037
        link(g,depth,ramp,'Transmission Depth')
        mul=node(g,'ShaderNodeMixRGB',blend_type='MULTIPLY')
        mul.inputs[0].default_value=1.;mul.inputs[1].default_value=(*col,1)
        link(g,ramp,mul,0,2);link(g,mul,light,0,0)
    if 'ion core' in name:
        # The air path scatters toward the lens. Limit the amount of that scattering
        # seen after passing through glass, leaving the facets and internal source visible.
        trans=node(g,'ShaderNodeBsdfTransparent')
        fraction=node(g,'ShaderNodeMapRange')
        fraction.inputs[2].default_value=1.;fraction.inputs[3].default_value=0.
        fraction.inputs[4].default_value=.885
        link(g,depth,fraction,'Transmission Depth')
        gate=node(g,'ShaderNodeMixShader')
        link(g,fraction,gate);link(g,light,gate,0,1);link(g,trans,gate,0,2);link(g,gate,end)
    elif add:
        plus=node(g,'ShaderNodeAddShader');link(g,light,plus);link(g,node(g,'ShaderNodeBsdfTransparent'),plus,0,1);link(g,plus,end)
    else:link(g,light,end)
    m.cycles.emission_sampling='NONE'
    layout(g)
    return m,ctrl
def optic():
    m,g,end=material('Lead crystal  •  F / d / C  |  n = 1.760')
    last=None
    for i,ior in enumerate([1.736,1.76,1.792]):
        b=node(g,'ShaderNodeBsdfGlass',distribution='BECKMANN')
        b.inputs['Color'].default_value=tuple(1 if i==j else 0 for j in range(3))+(1,)
        b.inputs['IOR'].default_value=ior;b.inputs['Roughness'].default_value=.002
        if last is not None:
            s=node(g,'ShaderNodeAddShader');link(g,b,s,0,0);link(g,last,s,0,1);last=s
        else:last=b
    # A neutral transmission path stabilizes internal reflections at low sample counts.
    b=node(g,'ShaderNodeBsdfGlass')
    b.inputs[0].default_value=(.975,.993,1,1);b.inputs['IOR'].default_value=1.76;b.inputs['Roughness'].default_value=.003
    s=node(g,'ShaderNodeMixShader');s.inputs[0].default_value=.050
    link(g,b,s,0,1);link(g,last,s,0,2)
    link(g,s,end);layout(g);return m
brass=metal('Satin • 68/32 brass',(.64,.35,.132),.96,.26,'brush')
dial=metal('Rose engine • spun brass',(.714,.398,.151),.96,.268,'brush')
def turned_material():
    g=dial.node_tree
    co=next(n for n in g.nodes if n.type=='TEX_COORD')
    noise=next(n for n in g.nodes if n.type=='TEX_NOISE')
    shader=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED')
    tangent=node(g,'ShaderNodeTangent',direction_type='RADIAL',axis='Z')
    link(g,tangent,shader,'Tangent','Tangent')
    shader.inputs['Anisotropic'].default_value=.51
    uv=node(g,'ShaderNodeVectorMath',operation='MULTIPLY')
    uv.inputs[1].default_value=(1.,1.,0.);link(g,co,uv,'Object')
    r=node(g,'ShaderNodeVectorMath',operation='LENGTH');link(g,uv,r)
    groove=node(g,'ShaderNodeMath',operation='MULTIPLY');groove.inputs[1].default_value=689
    link(g,r,groove,'Value')
    xyz=node(g,'ShaderNodeSeparateXYZ');link(g,co,xyz,'Object')
    arr=node(g,'ShaderNodeCombineXYZ');link(g,groove,arr,0,2)
    for i in (0,1):
        gain=node(g,'ShaderNodeMath',operation='MULTIPLY');gain.inputs[1].default_value=6.
        link(g,xyz,gain,i);link(g,gain,arr,0,i)
    noise.inputs['Scale'].default_value=1.;noise.inputs['Detail'].default_value=3.2
    link(g,arr,noise);layout(g)
turned_material()
gold=metal('Polished bevels • champagne',(.87,.526,.197),.98,.148,'brush')
bronze=metal('Patinated bronze',(.235,.096,.029),.89,.34,'brush')
ceramic=metal('Black zirconia',(.016,.020,.026),.24,.31,'matte',.22)
black=metal('Anodized graphite',(.035,.043,.051),.83,.245,'brush')
steel=metal('Bright rhodium',(.57,.61,.67),.99,.16,'brush')
nickel=metal('Nickel silver',(.31,.30,.265),.96,.31,'brush')
stone=metal('Shuttered basalt concrete',(.054,.063,.075),.04,.82,'stone')
shadow=metal('Relief • charcoal',(.009,.012,.016),.07,.7)
obsidian=metal('Honed obsidian',(.012,.014,.018),.68,.029,'floor',.19)
mirror=metal('Black glass • polished edge',(.007,.009,.011),.73,.048,'floor',.54)
glass=optic()
milky=luminous('Silk • 4800 K',(1,.87,.64),.78)[0]
warm=luminous('Incandescent • indicator',(1,.40,.084),5)[0]
sky=luminous('Clerestory glass',(.70,.86,1.),.26)[0]
ink=metal('Engraving • lampblack',(.012,.007,.003),.1,.53)
gate=metal('Inlay • bone',(.78,.685,.48),.48,.31)

def mesh(name,vs,fs,mat=None,p=(0,0,0),par=None,sm=False):
    me=bpy.data.meshes.new(name)
    me.from_pydata(vs,[],fs);me.update()
    if sm:me.polygons.foreach_set('use_smooth',[True]*len(fs))
    if mat:me.materials.append(mat)
    return obj(name,me,p,par)
def soften(o,w,n=3,accent=None):
    if not w:return o
    b=o.modifiers.new('Milled edge','BEVEL');b.width=w;b.segments=n
    b.limit_method='ANGLE';b.angle_limit=.3;b.harden_normals=True
    if accent is not None:
        if accent not in list(o.data.materials):o.data.materials.append(accent)
        b.material=list(o.data.materials).index(accent)
    wn=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');wn.keep_sharp=True
    return o
def rot(o,axis):
    if axis=='Y':o.rotation_euler.x=-pi/2
    if axis=='X':o.rotation_euler.y=pi/2
    return o
def box(name,p,size,mat,be=0,par=None,accent=None):
    a,b,c=(k/2 for k in size)
    vs=[(x*a,y*b,z*c) for z in (-1,1) for y in (-1,1) for x in (-1,1)]
    fs=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]
    return soften(mesh(name,vs,fs,mat,p,par),be,3,accent)
def lathe(name,p,profile,mat,par=None,axis='Z',n=64,close=True,be=0,accent=None):
    vs=[];fs=[]
    for r,z in profile: vs.extend([(r*cos(tau*i/n),r*sin(tau*i/n),z) for i in range(n)])
    for j in range(len(profile)-(not close)):
        for i in range(n):
            a=j*n+i; b=j*n+(i+1)%n
            fs.append((a,b,(b+n)%len(vs),(a+n)%len(vs)))
    o=mesh(name,vs,fs,mat,p,par,True)
    for e in o.data.edges:
        i,j=e.vertices
        if i//n==j//n:e.use_edge_sharp=True
    return rot(soften(o,be,3,accent),axis)
def cyl(name,p,r,d,mat,be=0,par=None,axis='Z',n=56,accent=None):
    vs=[(r*cos(tau*i/n),r*sin(tau*i/n),z) for z in (-d*.5,d*.5) for i in range(n)]
    fs=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(reversed(range(n))),tuple(range(n,n*2))]
    o=mesh(name,vs,fs,mat,p,par)
    if n>10:
        for i in range(n):o.data.polygons[i].use_smooth=True
        for e in o.data.edges:
            i,j=e.vertices
            if i//n==j//n:e.use_edge_sharp=True
    return rot(soften(o,be,3,accent),axis)
def ann(name,p,r,w,d,mat,be=0,par=None,axis='Z',n=96,accent=None):
    a,b=r-w*.5,r+w*.5
    return lathe(name,p,[(a,-d*.5),(b,-d*.5),(b,d*.5),(a,d*.5)],mat,par,axis,n,True,be,accent)
def rod(name,p,q,r,mat,be=0,par=None,n=32):
    v=V(q)-V(p)
    o=cyl(name,(V(q)+V(p))*.5,r,v.length,mat,be,par,n=n)
    o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    return o
def path(name,pts,width,mat,par=None):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=12
    c.bevel_depth=width;c.bevel_resolution=3;c.resolution_u=16
    s=c.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
    for bp,p in zip(s.bezier_points,pts):
        bp.co=p;bp.handle_left_type=bp.handle_right_type='AUTO'
    c.materials.append(mat)
    return obj(name,c,parent=par)
def sphere(name,p,r,mat,par=None,n=18):
    return lathe(name,p,[(r*cos(pi*(i/n-.5)),r*sin(pi*(i/n-.5))) for i in range(n+1)],mat,par,n=n*2,close=False)
def text3(txt,p,size,mat,par=None,angle=0,axis='Y'):
    c=bpy.data.curves.new('Scale mark','FONT');c.body=txt;c.align_x='CENTER';c.align_y='CENTER'
    c.size=size;c.extrude=.00025;c.resolution_u=4;c.space_character=1.13;c.materials.append(mat)
    o=obj('Etched '+txt,c,p,par);o.rotation_euler=(pi/2,angle,0) if axis=='Y' else (0,0,angle)
    return o
def copies(master,poses,par=None):
    for p,ang in poses:
        o=master.copy();COL.objects.link(o);o.parent=par;o.location=p;o.rotation_euler.y=ang
def screw(p,r,par,axis='Y'):
    a=obj('Hex socket',None,p,par)
    if axis=='Z':a.rotation_euler.x=-pi/2
    cyl('Screw • rim',(0,0,0),r,.32*r,steel,.08*r,a,'Y',20)
    cyl('Hex recess',(0,-.164*r,0),r*.52,r*.025,ink,0,a,'Y',6)
    return a
def gear(name,p,r,w,h,n,mat,par=None,axis='Y'):
    vs=[];fs=[]
    for z in (-h/2,h/2):
        for j in range(n):
            for offset,d in [(0,-w),(.12,0),(.54,0),(.66,-w)]:
                a=tau*(j+offset)/n;vs.append(((r+d)*cos(a),(r+d)*sin(a),z))
    l=4*n
    for i in range(l):fs.append((i,(i+1)%l,(i+1)%l+l,i+l))
    fs+=[tuple(reversed(range(l))),tuple(range(l,l*2))]
    return rot(soften(mesh(name,vs,fs,mat,p,par),w*.09,2),axis)
def facet(name,p,r,h,par,n=12):
    # A brilliant crown with split kite facets, a polished girdle and nested pavilion.
    vs=[];fs=[]
    for z,ratio,phase in [(-.53,.054,0),(-.165,.795,.5),(-.048,1,0),(-.008,1,0),
                          (.205,.845,.5),(.356,.62,0),(.41,.46,.5)]:
        vs.extend([(r*ratio*sin(tau*(i+phase)/n),-r*ratio*cos(tau*(i+phase)/n),z*h) for i in range(n)])
    for j in range(6):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;c=a+n;d=b+n
            if j==2:fs.append((a,b,d,c))
            elif j in (0,3,5):fs.extend([(a,b,c),(c,b,d)])
            else:fs.extend([(a,b,d),(a,d,c)])
    fs+=[tuple(reversed(range(n))),tuple(range(n*6,n*7))]
    o=mesh(name,vs,fs,glass,p,par)
    b=o.modifiers.new('Polished breaks','BEVEL');b.width=r*.004;b.segments=2
    return o


C=V((0,0,3.55))
S=V((0,0,2.08))
R=2.72
def unit(a):return V((sin(a),0,cos(a)))
def polar(a,r,y=0):return unit(a)*r+V((0,y,0))
angles=[rad(-77+154*i/15) for i in range(16)]
targets=[C+polar(a,R,(-.152 if i%2==0 else .11)) for i,a in enumerate(angles)]
colors=[(1,.003,.006),(1,.016,.002),(1,.056,.002),(1,.155,.003),
        (1,.35,.003),(1,.72,.006),(.54,1,.006),(.04,1,.055),
        (.002,1,.38),(.002,.93,1),(.001,.48,1),(.006,.18,1),
        (.043,.04,1),(.24,.014,1),(.53,.003,1),(.88,.007,.67)]
def raypos(i,t):
    return S.lerp(targets[i],t)
def radius_point(i,z):
    return raypos(i,z/(targets[i].z-S.z))
def marks(name,ring,r,y,num,length,width,mat,mod=10,axis='Y',height=.001,offset=0):
    vs=[];fs=[]
    for k in range(num):
        a=tau*k/num+offset;l=length*(1 if k%mod==0 else .70 if k%(max(1,mod//2))==0 else .36)
        w=width*(1.45 if k%mod==0 else 1.)
        j=len(vs)
        for v in (y,y+height):
            for u,z in ((-w,r),(w,r),(w,r+l),(-w,r+l)):
                x,z=u*cos(a)+z*sin(a),z*cos(a)-u*sin(a)
                vs.append((x,v,z) if axis=='Y' else (x,z,v))
        fs.extend([tuple(j+i for i in q) for q in ((0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0))])
    return mesh(name,vs,fs,mat,par=ring)
def rotor():
    section('01    /    Azimuth • vernier drive')
    mount=obj('Bearing race',None,C)
    drive=obj('Rotating sector • 45 degrees',None,C)
    animate(drive,'rotation_euler',[pi*.25*turn(f) for f in range(TURN-5,LOCK+2)],TURN-5,idx=1)
    for r,w,y,d,m,b,par in [
        (3.07,.37,.035,.38,black,.035,mount),(3.129,.286,.044,.31,brass,.022,drive),
        (3.257,.049,.01,.34,gold,.009,drive),(3.195,.041,-.142,.145,ceramic,.006,drive),
        (3.09,.17,-.159,.116,brass,.009,drive),(3.005,.016,-.224,.014,gold,.004,drive),
        (2.947,.074,-.151,.122,bronze,.011,mount),(2.912,.038,-.204,.063,gold,.008,mount),
        (2.866,.042,.009,.26,brass,.007,mount),(2.863,.029,.146,.055,gold,.005,mount),
        (3.19,.23,.227,.071,brass,.009,drive),(3.20,.015,.27,.023,gold,.004,drive),
        (3.251,.018,-.168,.029,bronze,.004,drive),(3.234,.034,-.18,.027,brass,.005,drive),
        (3.161,.006,-.219,.004,ink,0,drive),(3.031,.005,-.219,.003,ink,0,drive),
        (2.971,.012,-.224,.015,black,.002,mount),(2.965,.006,-.234,.005,gold,0,mount)]:
        ann('Concentric race',(0,y,0),r,w,d,dial if m==brass else m,b,par,'Y',320,gold if m==brass else None)
    marks('Vernier | half degrees',drive,3.036,-.2184,720,.074,.00225,ink)
    marks('Rack teeth',drive,3.272,-.063,480,.031,.010,bronze,10,'Y',.136)
    marks('Recessed travel scale',mount,2.936,-.215,360,.028,.00225,gate,5)
    for i in range(36):
        a=tau*i/36
        text3('%03d'%(i*10),polar(a,3.132,-.2185),.038,ink,drive,a)
        screw(polar(a+pi/36,3.128,-.221),.0175,drive)
        if i%3==0:
            x=obj('Outer register',None,polar(a,3.21,-.186),drive);x.rotation_euler.y=a
            box('Index plate',(0,0,0),(.208,.104,.17),black,.018,x)
            box('Gilded lip',(0,-.056,0),(.119,.018,.167),brass,.007,x)
            box('Fiducial',(0,-.066,-.025),(.006,.002,.11),ink,0,x)
            for s in (-1,1):screw((s*.081,-.053,0),.011,x)
    for s in (-1,1):
        a=obj('Yoke • port' if s<0 else 'Yoke • starboard',None,(s*3.44,.11,0))
        box('Footing',(0,0,.145),(.78,1.38,.29),obsidian,.065,a)
        for iz,(z,w,d,h,m) in enumerate([(.36,.58,.99,.17,brass),(.63,.48,.75,.45,black),
                  (1.98,.285,.52,2.76,black),(3.43,.39,.61,.52,bronze),(3.69,.46,.69,.105,brass)]):
            box('Pedestal',(0,0,z),(w,d,h),m,.032,a,gold if m==brass else None)
        for si in (-1,1):
            box('Pillar arris',(si*.135,-.24,2.01),(.05,.059,2.43),brass,.01,a)
        for z in (1.0,1.07,2.88,2.95):
            box('Clamp',(0,0,z),(.346,.57,.036),brass,.006,a)
        cyl('Trunnion',(-s*.061,0,3.55),.225,.71,brass,.018,a,'X')
        for dx,m in [(-.145,black),(.18,ceramic),(.24,gold),(.28,bronze)]:
            cyl('Roller bearing',(s*dx,0,3.55),.253,.038,m,.006,a,'X')
        for k in range(3):
            p=(-s*(.63+.263*k),-.19,.47+.17*k)
            wheel=gear('Drive pinion',p,.238-.028*k,.023,.092,52,brass,a)
            animate(wheel,'rotation_euler',[(-1)**k*.25*pi*480/52*turn(f) for f in range(TURN-2,LOCK+4)],TURN-2,idx=1)
            for count in range(6):
                phi=count*tau/6
                cyl('Drive • oil pocket',((.168-.022*k)*cos(phi),(.168-.022*k)*sin(phi),-.047),.028-.004*k,.003,bronze,.001,wheel,n=14)
            cyl('Spindle',V(p)+V((0,-.049,0)),.102,.039,black,.005,a,'Y')
            screw(V(p)+V((0,-.074,0)),.043,a)
        box('Plinth return',(-s*.95,.10,.201),(1.65,1.04,.24),black,.05,a)
        for k in range(2):
            path('Braided power return',[(0,.24,3.5),(s*.36,.34,3.48),(s*(.46+k*.062),.32,2.63),
                    (s*(.29+k*.07),.38,.57),(.05,.4,.245)],.023,black,a)
    for i in range(16):
        a=pi+rad(-74+i*(148/15))
        p=obj('Return collimator',None,C+polar(a,2.849,.055));p.rotation_euler.y=a
        cyl('Return bearing',(0,0,.002),.089,.147,brass,.007,p)
        ann('Baffle',(0,0,-.076),.078,.017,.034,gold,.004,p)
        cyl('Aperture',(0,0,-.079),.066,.018,ceramic,.003,p)
        facet('Relay lens',(0,0,-.091),.052,.065,p,8)
    return drive
drive=rotor()

def alignment():
    section('01B    /    Register and drive train')
    # A fixed fork straddles top dead centre. Its moving carriage starts 45° to port.
    top=obj('Fixed detent',None,C)
    for side in (-1,1):
        pivot=rad(3.7*side)
        det=obj('Detent prong',None,polar(pivot,3.19,-.05),top);det.rotation_euler.y=pivot
        box('Fork bridge',(0,.19,.085),(.096,.176,.29),black,.012,det)
        box('Fork lip',(0,.078,.176),(.056,.16,.12),gold,.01,det)
        box('Stop',(0,-.057,.187),(.049,.19,.098),black,.009,det)
        box('Wire marker',(0,-.162,.17),(.017,.024,.125),milky,.003,det)
        box('Detent screw',(0,.050,.261),(.025,.066,.064),brass,.006,det)
    for j in range(4):
        a=-pi/4+j*pi*.5
        block=obj('Traveling sapphire',None,polar(a,3.154,-.245),drive)
        block.rotation_euler.y=a
        box('Carriage',(0,0,0),(.351,.114,.36),bronze,.033,block,gold)
        box('Inlaid tab',(0,-.069,0),(.29,.075,.32),black,.023,block)
        for s in (-1,1):
            screw((s*.135,-.083,.128),.021,block)
            screw((s*.135,-.083,-.13),.021,block)
            box('Split line',(s*.078,-.11,0),(.013,.017,.181),brass,.002,block)
        cyl('Lock • bezel',(0,-.131,0),.119,.066,gold,.008,block,'Y')
        cyl('Lock • seat',(0,-.167,0),.101,.032,black,.003,block,'Y')
        gem=facet('Alignment jewel',(0,-.189,0),.084,.101,block,8)
        gem.rotation_euler.x=pi/2
        lens,knob=luminous('Index jewel %d'%j,(1,.66,.245),4.)
        sphere('Crown lamp',(0,-.188,0),.045,lens,block,12)
        animsocket(knob,[.74+smooth((RAIL[f]-545)/17)*(11 if j==0 else 3.2)+44*bell(f,LOCK-1,3.4) for f in range(TURN-60,N)],start=TURN-60)
        if j==0:
            for ratio in (-1,1):
                for k in range(12):
                    a=-pi/4+ratio*(.072+.039*k)
                    ob=obj('Register window',None,polar(a,3.20,-.226),drive);ob.rotation_euler.y=a
                    box('Window',(0,0,0),(.106,.064,.054),ceramic,.008,ob)
                    box('Travel trace',(0,-.033,0),(.082,.013,.032),lens,.004,ob)
    for s in (-1,1):
        a=obj('Gearbox',None,(s*3.44,.11,0))
        # Bearing housings follow the reduction train into the teeth of the ring.
        bar=box('Gear bridge',(-s*.89,-.049,.635),(.97,.24,.42),black,.063,a,bronze)
        bar.rotation_euler.y=s*.573
        box('Pivot pedestal',(-s*.72,-.09,.393),(.818,.56,.291),black,.036,a,brass)
        for k in range(3):
            q=V((-s*(.63+.263*k),-.281,.47+.17*k))
            ann('Recessed oil channel',q,.16-.027*k,.009,.011,gold,.0015,a,'Y',n=48)
            cyl('Axle',q,.082-.011*k,.147,bronze,.008,a,'Y')
            screw(q+V((0,-.078,0)),.033,a)
        for k in range(7):
            box('Flutes',(-s*.72+(.047*k-.141),-.38,.41),(.019,.025,.15),bronze,.006,a)
        for k in range(6):
            z=1.03+k*.322
            screw((0,-.267,z),.017,a)
        for k in range(2):
            path('Return lead',[(0,-.15,1.04),(-s*.17,-.223,.88),(-s*.335,-.228,.62),(-s*.46,-.26,.47+k*.037)],.017,bronze,a)
        cyl('Pivot cap',(0,-.314,3.51),.172,.077,ceramic,.012,a,'Y')
        ann('Cap ring',(0,-.366,3.51),.145,.026,.031,gold,.003,a,'Y')
        screw((0,-.363,3.51),.066,a)
alignment()


def escapement(f,i,opening=5,release=7):
    # A long accent lets the central latch fully open before the spring takes up.
    total=0.
    for k,n in SHUTTERS:
        if n!=i:continue
        if k==SOLO:
            total+=smooth((f-k+opening)/opening)*(1.-smooth((f-k-14)/6.))
        else:total+=struck(f,k,opening,release)
    return total
def latch(f):
    return smooth((f-SOLO+19)/18)*(1.-smooth((f-SOLO-19)/14))
def shutters():
    section('02    /    Sixteen jewel escapements')
    satin=metal('Satin • watch wheels',(.42,.215,.064),.92,.394,'brush')
    for i,(ang,p) in enumerate(zip(angles,targets)):
        body=obj('Gimbal %02d'%(i+1),None,p);body.rotation_euler.y=ang
        box('Offset dovetail',(0,-p.y*.5,.24),(.211,.34+abs(p.y),.069),bronze,.014,body,gold)
        for z,r,h,m in [(.155,.165,.088,black),(.177,.172,.025,brass),(.13,.155,.035,brass),
                        (.098,.137,.034,ceramic),(.081,.128,.008,gold)]:
            cyl('Rotary table',(0,0,z),r,h,m,.004,body)
        box('Black alumina spine',(0,.122,.03),(.27,.086,.3),ceramic,.026,body)
        for s in (-1,1):
            box('Fork',(s*.124,-.012,.016),(.041,.16,.188),brass,.015,body,gold)
            cyl('Pivot',(s*.13,-.018,-.023),.057,.057,bronze,.006,body,'X')
            screw((s*.123,-.096,.033),.017,body)
        rotor=obj('Optical shutter %02d'%(i+1),None,(0,-.018,-.02),body)
        fseq=list(range(N))
        tilt=[-.12+(.62 if i%2 else -.62)*pulse(f,i,a=4,d=8)+.67*closure(f,i) for f in fseq]
        animate(rotor,'rotation_euler',tilt,frames=fseq,idx=0)
        animate(rotor,'rotation_euler',[(1.21 if i%2 else -.93)*escapement(f,i,10 if i==7 else 5,7) for f in fseq],frames=fseq,idx=1)
        facet('Shutter gem',(0,0,0),.112,.232,rotor,8)
        ann('Girdle',(0,0,-.004),.111,.008,.013,gold,.002,rotor,n=32)
        for side in (-1,1):
            rod('Shutter index',(.093*side,0,-.047),(.094*side,0,.058),.0055,gold,.0013,rotor)
        box('Shutter fiducial',(0,-.112,0),(.058,.006,.012),brass,.002,rotor)
        pin=gear('Escapement',(.192,-.086,.1),.085,.011,.026,28,satin,body)
        animate(pin,'rotation_euler',[x*-1.7+(latch(f)*2.15 if i==7 else 0) for x,f in zip(tilt,fseq)],frames=fseq,idx=1)
        ann('Spring • retaining ring',(0,0,-.01356),.0475,.004,.00135,bronze,.00036,pin,n=48)
        ann('Machined ring',(0,0,-.0134),.071,.0017,.0009,gold,.00022,pin,n=48)
        for k in range(5):
            theta=k*tau/5
            pos=(.0595*cos(theta),.0595*sin(theta),-.01365)
            cyl('Gear counterbore',pos,.009,.0015,bronze,.00046,pin,n=18)
            cyl('Gear • sunk black',(*pos[:2],-.01448),.0068,.0005,ink,0,pin,n=18)
        mark=box('Reference line',(.058,0,-.0147),(.021,.0032,.0007),gate,.00022,pin)
        mark.location.y=.013
        cyl('Backplate',(.192,-.061,.1),.078,.021,black,.0023,body,'Y')
        cyl('Bushing',(.192,-.105,.1),.044,.014,black,.003,body,'Y')
        screw((.192,-.113,.1),.017,body)
        box('Enamel number plate',(0,-.166,.16),(.108,.011,.055),black,.004,body)
        text3('%02d'%(i+1),(0,-.1723,.163),.037,gate,body)
        for s in (-1,1):
            path('Signal cable',[(s*.1,.11,.168),(s*.135,.176,.229),(s*.18,.235,.14),(s*.275,.209,.191)],.009,black,body)
        lamp,knob=luminous('Indicator %02d'%i,colors[i],1.)
        animsocket(knob,[.44+12*pulse(f,i)+1.4*closure(f,i) for f in fseq],frames=fseq)
        cyl('Pilot',(-.074,-.156,.16),.008,.014,lamp,.002,body,'Y',18)
shutters()
def bench():
    section('03    /    Collimator • optical bench')
    for s in (-1,1):
        rod('Spider',(s*1.3,.24,1.53),(s*.76,.21,.56),.071,brass,.012)
        rod('Reinforcement',(s*1.61,.23,1.45),(s*1.86,.15,1.23),.084,black,.01)
        for k in (-1,1):
            rod('Brace',(s*1.5,.37*k,1.53),(s*2.42,.15*k,1.82),.038,bronze,.006)
    for z,d,w,h,m in [(1.41,1.41,3.28,.22,black),(1.514,1.61,3.66,.06,brass),
                      (1.548,1.63,3.66,.04,ceramic),(1.613,1.82,3.74,.095,mirror)]:
        box('Obsidian slab',(0,.05,z),(w,d,h),m,.017)
    for z,r,h,m in [(1.25,.34,.32,black),(1.092,.378,.061,brass),(.81,.236,.54,black),
                      (.549,.269,.071,bronze),(1.184,.366,.031,gold)]:
        cyl('White-light source',(0,.10,z),r,h,m,.008)
    o=obj('Calibrated throat',None,(0,0,1.662))
    for z,r,w,d,m in [(0,.353,.005,.002,bronze),(.003,.269,.03,.009,black),(.01,.222,.079,.016,brass),
                      (.025,.146,.04,.035,ceramic),(.044,.128,.013,.009,gold),(.05,.104,.016,.049,brass),
                      (.064,.081,.025,.046,black),(.081,.061,.014,.018,steel)]:
        ann('Beam stop',(0,0,z),r,w,d,m,.0017,o,n=128)
    marks('Iris ticks',o,.199,.0183,180,.043,.0011,ink,10,'Z')
    # A low reticle under the light catches the moving pupil. Sub-millimetre
    # graduations interrupt the reflected light without cluttering the glass.
    reg=obj('Bench • incident angle',None,(0,0,1.66079))
    satin=metal('Black nickel • bench index',(.104,.084,.064),.84,.34,'brush')
    for radius,width,finish in [(.418,.0027,nickel),(.426,.00127,bronze),(.563,.00182,satin),(.61,.00188,nickel)]:
        ann('Fine etched ring',(0,0,0),radius,width,.00057,finish,0,reg,n=256)
    marks('Circumference subdivisions',reg,.569,.00018,180,.037,.00077,satin,5,'Z',height=.0006)
    for n in range(10):
        a=n*tau/10
        lug=obj('Index • tie',None,(.517*sin(a),-.517*cos(a),0.),reg)
        lug.rotation_euler.z=a
        box('Index • shoe',(0,-.026,.00059),(.026,.027,.0009),black,.00042,lug)
        box('Pupil • index',(0,-.018,.0011),(.0027,.038,.00075),gold,.00032,lug)
        for x in (-.010,.010):
            cyl('Bridge pin',(x,-.024,.00108),.0023,.00059,brass,.00025,lug,n=12)


    cyl('Optic',(0,0,.072),.048,.007,sky,.002,o)
    for i in range(12):
        a=i*pi/6
        screw((.274*sin(a),.274*cos(a),.008),.011,o,'Z')
    gem=obj('Main spindle',None,S)
    stone=facet('The splitter',(0,0,0),.302,.516,gem,10)
    animate(gem,'rotation_euler',[spindle(f) for f in range(0,N+1,5)],frames=list(range(0,N+1,5)),idx=2)
    animate(gem,'rotation_euler',[.07*sin(RAIL[f]*.030) for f in range(0,N+1,5)],frames=list(range(0,N+1,5)),idx=0)
    # The stone turns on a fork with a hollow axis for the white beam.
    carrier=obj('Hollow spindle',None,(0,0,1.707))
    animate(carrier,'rotation_euler',[spindle(f) for f in range(0,N+1,5)],frames=list(range(0,N+1,5)),idx=2)
    ann('Azimuth rim',(0,0,.002),.124,.018,.012,brass,.0014,carrier,n=128)
    marks('Spindle • arc minutes',carrier,.115,.0084,96,.017,.00055,ink,8,'Z')
    ann('Light trap',(0,0,.008),.11,.005,.005,ceramic,.001,carrier,n=96)
    ann('Pivot crown',(0,0,-.2655),.0335,.008,.013,brass,.001,gem,n=80)
    ann('Shadow line',(0,0,-.268),.038,.002,.0025,black,.0005,gem,n=80)
    ann('Diamond seat',(0,0,-.259),.038,.007,.0035,gold,.0007,gem,n=80)
    for side in (-1,1):
        x=side
        y=0
        # The two shoe bearings form a flexure around the tilting gem.
        p=V((x*.042,0,.1075))
        cyl('Trunnion • jewel',p,.013,.022,bronze,.001,carrier,'X',32)
        cyl('Trunnion • polished pin',p+V((x*.011,0,0)),.009,.004,steel,.0009,carrier,'X',24)
        path('Spindle • prong',[(x*.108,0,.007),(x*.10,0,.052),(x*.078,0,.088),p],.008,brass,carrier)
        rod('Ankle',(x*.105,0,.004),(x*.103,0,.04),.014,ceramic,.002,carrier)
        cyl('Pivot • cover',(x*.104,0,.035),.015,.004,gold,.0007,carrier,n=32)
        screw((x*.042,-.014,.106),.006,carrier)


    for s in (-1,1):
        p=V((s*1.30,0,1.668))
        for z,r,d,m in [(.049,.257,.089,black),(.094,.244,.019,gold),(.145,.194,.085,brass),
                        (.212,.173,.063,black),(.245,.177,.012,gold),(.275,.14,.044,brass)]:
            cyl('Actuator mount',p+V((0,0,z)),r,d,m,.005)
        for k in range(4):
            ann('Heat sink',p+V((0,0,.114+k*.018)),.194,.027,.007,bronze,.002)
        box('Stator',p+V((0,.026,.441)),(.26,.245,.356),ceramic,.056,None,brass)
        for k in range(4):
            box('Vertical inlay',p+V((s*(.028*k-.042),-.098,.43)),(.009,.01,.163),gold,.002)
        for k in range(3):
            path('Wire harness',[p+V((.044*k,0,.504)),p+V((s*.24,.085,.52-k*.029)),
                 p+V((s*(.38+k*.022),.081,.297)),p+V((s*.403,.075,.002))],.014,black)
bench()


def bend(f,i):
    direction=-1. if i<8 else 1.
    # The tip loads the string once, then slips clear at the note onset.
    for k,n in HANDS:
        if n==i and -5<=f-k<=2:
            return direction*(.042+.034*VELOCITY[k,i])*smooth((f-k+5)/5.)*(1.-smooth((f-k)/2.))
    return 0.
def contact(i):
    return .405+.047*abs(i-7.5)/7.5
def manual_position(s,f):
    strikes=[(k,i) for k,i in HANDS if (i<8)==(s<0)]
    rest=S+V((s*.435,-.163,.269))
    home=S+V((s*.66,-.128,.212))
    def seat(i,t):
        return radius_point(i,contact(i))+V((bend(t,i),0,0))
    def clear(i,k):
        return seat(i,k)+V((s*.039,-.145,.026))
    # No second reach on release. Retreat in depth, arc over the other
    # strings, and make the next approach straight onto the new string.
    if f<34:return rest
    prev=None
    for k,i in strikes:
        if k-5<=f<=k:return seat(i,f)
        if k<f<=k+4:
            t=smooth((f-k)/4.)
            return seat(i,k).lerp(clear(i,k),t)
        if f<k-5:
            if prev is None:
                when=max(34,k-31)
                if f<=when:return rest
                start=rest
            else:
                j,m=prev
                start=clear(m,j);when=j+4
            span=k-5-when
            t=smooth((f-when)/span)
            goal=seat(i,k-5)
            if span>33:
                # Long rests give the idle hand a visible place to park.
                park=V((s*.458,-.220,2.348))
                if prev is None:park=rest
                mid=k-5-min(18,span//2)
                if f<mid:
                    u=smooth((f-when)/min(19,mid-when))
                    return start.lerp(park,u)+V((s*.012,0,.031))*sin(pi*u)
                start=park
                t=smooth((f-mid)/(k-5-mid))
            return start.lerp(goal,t)+V((s*.042,-.088,.043))*sin(pi*t)
        prev=(k,i)
    k,i=prev
    u=smooth((f-k-4)/27.)
    return clear(i,k).lerp(home,u)+V((s*.024,-.072,.055))*sin(pi*u)


arm_track=[]
def link_arm():
    # The journal's outer scale belongs to the casting. The central hub
    # follows the other member of the linkage, so the index measures the bend.
    red=metal('Fired enamel • vermilion',(.52,.024,.007),.18,.238,'matte',.36)
    blued=metal('Heat-blued cap steel',(.021,.08,.138),.76,.257,'brush',.2)
    spring=metal('Beryllium bronze',(.62,.29,.09),.87,.244,'brush')
    ivory=metal('Vitreous enamel',(.81,.76,.62),.12,.24,'matte',.28)
    def bearing(parent,R,front,rotations):
        bezel=obj('Bearing scale',None,(0,-front,0),parent)
        # All clearances in this subassembly are fractions of the seat radius.
        bezel.scale=(R,)*3
        cyl('Shoulder washer',(0,.194,0),1.035,.412,black,.032,bezel,'Y',96,brass)
        ann('Gilt flange',(0,.135,0),1.027,.074,.255,brushed,.015,bezel,'Y',112,gold)
        for y,r,w,d,m in ((.015,1.018,.062,.062,gold),(.001,.970,.028,.051,bronze),
            (-.019,.817,.247,.051,black),(-.046,.949,.025,.018,nickel),(-.048,.689,.029,.026,steel),
            (-.062,.652,.035,.034,bronze),(-.046,.513,.215,.032,ink)):
            ann('Register • ground ring',(0,y,0),r,w,d,m,.0055,bezel,'Y',112)
        marks('Degrees • index',bezel,.712,-.054,72,.137,.0085,ivory,6,height=.008)
        for i in range(12):
            a=i*tau/12.
            p=polar(a,.887,-.054)
            if i%3==0:
                cyl('Retaining collar',p,.047,.023,brass,.006,bezel,'Y',28)
                cyl('Sapphire screw',p+V((0,-.021,0)),.034,.028,blued,.007,bezel,'Y',24)
                key=box('Screw slot',p+V((0,-.036,0)),(.055,.005,.009),shadow,.0018,bezel)
                key.rotation_euler.y=.48+i*.47
            else:
                text3('%02d'%(3*i),p,.087,gate,bezel,a)
        rotor=obj('Driven dial',None,(0,-.075,0),bezel)
        animate(rotor,'rotation_euler',rotations,idx=1,frames=MOTION_CLOCK)
        gear('Reduction wheel',(0,.002,0),.62,.076,.06,38,brushed,rotor)
        cyl('Dial recess',(0,-.029,0),.478,.041,bronze,.02,rotor,'Y')
        ann('Polished race',(0,-.045,0),.469,.041,.060,gold,.006,rotor,'Y')
        for j in range(6):
            a=tau*j/6.
            centre=polar(a,.357,-.059)
            cyl('Counterbore',centre,.071,.025,ink,.008,rotor,'Y',28)
            ann('Counterbore • rim',centre,.073,.011,.019,nickel,.003,rotor,'Y',28)
            cyl('Hub insert',centre+V((0,-.006,0)),.036,.018,blued,.0055,rotor,'Y',24)
        for r,y,d,m in ((.267,-.066,.11,brushed),(.228,-.126,.032,black),(.181,-.156,.061,steel),(.12,-.185,.029,blued)):
            cyl('Spindle lock',(0,y,0),r,d,m,.009,rotor,'Y')
        cyl('Socket',(0,-.2,0),.078,.016,ink,.0035,rotor,'Y',6)
        a=pi*.79
        pointer=box('Index • arm',polar(a,.481,-.133),(.062,.049,.481),gold,.015,rotor)
        pointer.rotation_euler.y=a
        blade=mesh('Index • enamel',[(-.049,-.168,.562),(.049,-.168,.562),(0,-.168,.747)],[(0,1,2)],red,par=rotor)
        blade.rotation_euler.y=a
        sphere('Ruby datum',polar(a,.565,-.164),.034,red,rotor,12)
    def drawbar(finger,s):
        # Recessed spring cartridge, threaded end stops and bright draw pin.
        taper('Spring recess',[(.118,-.022),(.323,-.019),(.415,-.01),(.415,.014),(.308,.027),(.118,.031)],-.064,.008,black,.0021)
        rod('Load pin',(.137,-.077,.004),(.414,-.077,.004),.0054,steel,.0005,finger,24)
        slide=obj('Sliding sleeve',None,(0,0,0),finger)
        for x,r,w,m in ((.141,.019,.025,brushed),(.155,.014,.011,bronze),
                        (.171,.0148,.009,gold),(.179,.014,.006,steel),(.297,.014,.006,steel),
                        (.305,.015,.01,brushed),(.321,.012,.022,ceramic),(.394,.014,.025,brushed)):
            cyl('Collet • shoulder',(x,-.077,.004),r,w,m,.0013,slide if .295<x<.335 else finger,'X',32)
        cyl('Polished slip tube',(.347,-.077,.004),.0084,.080,steel,.0008,finger,'X',40)
        cyl('Bushing • dark sleeve',(.331,-.077,.004),.0106,.031,blued,.0007,slide,'X',48)
        ann('Travel index',(.341,-.077,.004),.011,.0014,.0029,gold,.0003,slide,'X',48)
        # A true wound spring with a turned wire cross section. Supported on the pin.
        coil=bpy.data.curves.new('Helix • return','CURVE');coil.dimensions='3D'
        coil.bevel_resolution=2;coil.bevel_depth=.00237
        spl=coil.splines.new('POLY');spl.points.add(252)
        for i,p in enumerate(spl.points):
            u=i/252.;a=u*tau*14
            p.co=(.182+.112*u,-.077+.011*cos(a),.004+.011*sin(a),1)
        coil.materials.append(spring)
        wound=obj('Compression spring',coil,parent=finger)
        # The fixed collet captures the first turn and the sliding sleeve bears
        # on the last. The draw pin loads once and releases without a bounce.
        def travel(f):
            for k,i in HANDS:
                if (i<8)==(s<0) and k-5<=f<=k+4:
                    return (.014+.012*VELOCITY[k,i])*smooth((f-k+5)/5.)*(1.-smooth((f-k)/4.))
            return 0.
        stroke=[travel(f) for f in MOTION_CLOCK]
        animate(slide,'location',[-t for t in stroke],frames=MOTION_CLOCK,idx=0)
        animate(wound,'scale',[1.-t/.112 for t in stroke],frames=MOTION_CLOCK,idx=0)
        animate(wound,'location',[.182*t/.112 for t in stroke],frames=MOTION_CLOCK,idx=0)
        for x in (.139,.398):
            cyl('Mounting boss',(x,-.069,.004),.017,.036,black,.002,finger,'Y',32,brass)
            screw((x,-.09,.004),.0115,finger)
        # Fine chased rule on the top land and a second on the chuck.
        for i in range(22):
            x=.148+.0085*i
            box('Adjustment tick',(x,-.06215,-.030+.00028*i),(.00114,.001,.010 if i%5==0 else .0048),ink,.00018,finger)
        for i in range(3):
            ann('Collar • dark line',(.533+i*.027,0,0),.046,.0028,.0045,nickel if i==1 else blued,.00055,finger,'X',64)
        for j in range(36):
            a=tau*j/36
            t=box('Chuck • axial knurl',(.50,.0595*cos(a),.0595*sin(a)),(.018,.0028,.0029),brushed,.0006,finger)
            t.rotation_euler.x=a
        for i in range(8):
            a=tau*i/8
            c=V((.554,.0446*cos(a),.0446*sin(a)))
            box('Ceramic chuck • keyway',c,(.022,.0034,.0048),bronze,.0005,finger).rotation_euler.x=a
        for q in (-1,1):
            c=(.632,q*.033,0)
            cyl('Retainer plate',c,.017,.015,black,.0015,finger,'Y',32,gold)
            if q==-1:screw((.632,-.043,0),.010,finger)
        # Two small stroke limit stops at the underside of the machined rib.
        for x in (.182,.299):
            box('Locator pad',(x,-.065,.038),(.03,.009,.018),brushed,.003,finger)
            screw((x,-.070,.038),.0068,finger)
    def yoke(lower):
        # Concentric piston glands, an enamel identification plate, and a
        # stainless capillary routed through the two clamps on the arm.
        for x,r,w,m in ((.088,.037,.038,bronze),(.129,.035,.01,brass),(.417,.035,.017,nickel),
                        (.442,.038,.027,brass),(.467,.034,.014,black),(.485,.029,.009,brass),(.58,.03,.023,black)):
            cyl('Ram • gland',(x,0,-.089),r,w,m,.002,lower,'X',40)
        for z,m,r in ((.024,steel,.0041),(-.024,brass,.0032)):
            path('Hydraulic line',[(.122,-.055,z*.52),(.165,-.102,z),(.32,-.106,z),(.475,-.102,z),(.521,-.06,z*.68)],r,m,lower)
        for x in (.18,.45):
            box('Tube clamp',(x,-.105,0),(.026,.013,.073),brushed,.004,lower,gold)
            for j in (-1,1):screw((x,-.113,j*.022),.008,lower)
        box('Rocker • inset panel',(.312,-.102,0),(.189,.009,.033),black,.003,lower,brass)
        for i in range(13):
            x=.232+i*.0134
            rib=box('Vent fins',(x,-.108,0),(.004,.006,.024),nickel,.0014,lower)
            rib.rotation_euler.y=-.22



    section('04    /    Pallets • parallel linkage')
    brushed=metal('Palladium brass • draw filing',(.521,.286,.092),.948,.315,'brush')
    for s in (-1,1):
        base=V((1.30*s,-.014,2.204))
        shoulder=obj('Shoulder',None,base)
        lower=obj('Upper link');finger=obj('Distal link');tip=obj('Plectrum')
        for parent,r in ((shoulder,.14),(finger,.102)):
            cyl('Oil bearing',(0,0,0),r,1.36*r,brass,r*.03,parent,'Y')
            ann('Bearing • seal',(0,.68*r,0),r*.75,r*.13,r*.11,black,r*.02,parent,'Y')
        h=.637
        for q in (-1,1):
            box('Shoulder clevis',(h*.5,q*.059,0),(h,.055,.127),brass,.022,lower,gold)
            box('Relieved flute',(h*.48,q*.087,0),(h*.65,.01,.068),bronze,.005,lower)
            box('Ceramic insert',(h*.48,q*.094,0),(h*.56,.006,.033),ceramic,.002,lower)
        rod('Piston',(.066,0,-.089),(.485,0,-.089),.032,black,.005,lower)
        rod('Polished rod',(.468,0,-.089),(.60,0,-.089),.022,steel,.004,lower)
        h2=.691
        # Slim taper leaves the lens profile visible at the moment of contact.
        def taper(name,coords,y,d,m,w):
            k=len(coords);vs=[(x,a,z) for a in (y-d*.5,y+d*.5) for x,z in coords]
            fs=[tuple(range(k)),tuple(reversed(range(k,2*k)))]
            fs.extend([(j,j+k,(j+1)%k+k,(j+1)%k) for j in range(k)])
            return soften(mesh(name,vs,fs,m,par=finger),w,3,gold if m in (brass,brushed) else None)
        taper('Tapered alumina tongue',[(.02,-.064),(.335,-.061),(.53,-.035),(.632,-.028),(.632,.028),(.296,.063),(.02,.064)],0,.095,ceramic,.013)
        for side in (-1,1):
            taper('Inlaid flexure',[(.025,-.052),(.327,-.041),(.51,-.021),(.51,.013),(.297,.055),(.025,.066)],side*.05,.023,brushed,.0045)
            taper('Dark channel',[(.115,-.016),(.345,-.013),(.437,.002),(.297,.024),(.115,.027)],side*.063,.004,black,.0016)
        drawbar(finger,s)
        yoke(lower)
        for i,(x,r,w,m) in enumerate([(.484,.059,.089,brass),(.511,.061,.009,gold),(.532,.047,.036,bronze),
                                       (.568,.045,.065,ceramic),(.611,.044,.045,gold),(.638,.031,.041,steel)]):
            cyl('Chuck',(x,0,0),r,w,m,.003,finger,'X')
        for k in range(6):
            cyl('Fine knurl',(.458+k*.006,0,0),.0605,.0022,bronze,.0005,finger,'X')
        for q in (-1,1):
            rod('Lens tine',(.62,q*.031,0),(.692,q*.045,0),.008,brass,.002,finger)

        facet('Contact diamond',(0,0,0),.054,.122,tip,8)
        ann('Lens band',(0,0,-.0045),.054,.005,.008,gold,.0009,tip,n=32)
        flash,knob=luminous('White-gold relay spark',(1,.59,.174),.01,True)
        sphere('Optical pulse',(0,0,.003),.0082,flash,tip,10)
        animsocket(knob,[sum(32*VELOCITY[k,i]*bell(f,k,1.14) for k,i in HANDS if (i<8)==(s<0)) for f in MOTION_CLOCK],frames=MOTION_CLOCK)
        elbow=[];lst=[];fst=[];pos=[];tang=[]
        for f in MOTION_CLOCK:
            q=manual_position(s,f);v=q-base;d=v.length
            j=(h*h-h2*h2+d*d)/(2*d)
            normal=V((0,0,1))-v.normalized()*v.normalized().z
            e=base+v.normalized()*j+normal.normalized()*sqrt(max(0,h*h-j*j))
            def along(v):
                x=v.normalized();z=x.cross(V((0,1,0))).normalized()
                return Matrix((x,z.cross(x),z)).transposed().to_quaternion()
            elbow.append(e);lst.append(along(e-base));fst.append(along(q-e));pos.append(q)
            tang.append(.20*sin(f*.031)+sum(.59*bell(f,k,3.3) for k,i in HANDS if (i<8)==(s<0)))
        def angle(q):
            x=q@V((1,0,0))
            return atan2(-x.z,x.x)
        def unwrap(a):
            for k in range(1,len(a)):a[k]=a[k-1]+(a[k]-a[k-1]+pi)%tau-pi
            return a
        bearing(shoulder,.140,.155,unwrap([angle(q) for q in lst]))
        bearing(finger,.110,.125,unwrap([angle(a)-angle(b) for a,b in zip(lst,fst)]))
        if s>0:
            arm_track.extend([(tuple(elbow[i]),tuple(pos[i])) for i in range(0,FRAMES,RATE)])
        for part,loc,quats in [(lower,[base],lst),(finger,elbow,fst)]:
            part.rotation_mode='QUATERNION'
            for k in range(1,FRAMES):
                if quats[k].dot(quats[k-1])<0:quats[k].negate()
            animate(part,'location',loc,frames=MOTION_CLOCK);animate(part,'rotation_quaternion',quats,frames=MOTION_CLOCK)
        animate(tip,'location',pos,frames=MOTION_CLOCK);animate(tip,'rotation_euler',tang,idx=1,frames=MOTION_CLOCK)
link_arm()

def beam(name,p,q,r,mat,sections=1,inner=1.,par=None,knot=None):
    v=V(q)-V(p);y=v.normalized().cross(V((1,0,0))).normalized();x=y.cross(v.normalized())
    vs=[];fs=[];sides=8
    for j in range(sections+1):
        t=knot if knot is not None and j==round(knot*sections) else j/sections
        a=V(p)+v*t
        radius=r*(inner+(1-inner)*t)
        for k in range(sides):
            vs.append(a+radius*(x*cos(tau*k/sides)+y*sin(tau*k/sides)))
            if j<sections:
                b=j*sides+k;c=j*sides+(k+1)%sides
                fs.append((b,c,c+sides,b+sides))
    o=mesh(name,vs,fs,mat,par=par,sm=True)
    o.visible_shadow=False;o.visible_diffuse=False
    return o
def beams():
    section('05    /    Spectrum • sixteen strings')
    white,core=luminous('Broadband • arc core',(1,.96,.9),20)
    aura,scatter=luminous('Broadband • scatter',(.69,.85,1),1.65,True)
    beam('Incident white • collimated',(0,0,1.728),S+V((0,0,.041)),.0051,white,inner=2.46)
    beam('Silvery corona',(0,0,1.728),S+V((0,0,.061)),.017,aura,inner=1.26)
    sphere('White heart',S,.0069,white)
    for i,(p,col) in enumerate(zip(targets,colors)):
        m,knob=luminous('λ %02d • ion core'%i,col,6.)
        energy=(7.3 if i<4 or i>10 else 5.7)
        fs=MOTION_CLOCK
        animsocket(knob,[energy*(1+2.50*pulse(f,i,a=2,d=3.95)+.35*closure(f,i)) for f in fs],frames=fs)
        skin=luminous('λ %02d • forward scatter'%i,col,.089,True)[0]
        long=48;ratio=contact(i)/(p.z-S.z)
        direction=V((p.z-S.z,0,-p.x)).normalized()
        for layer,r in [(m,.0053),(skin,.0101)]:
            ob=beam('Spectral line | %02d'%(i+1),S,p,r,layer,long,.64,knot=ratio)
            ob.shape_key_add(name='Taut')
            for k in range(3):
                key=ob.shape_key_add(name=['Pluck','Fundamental','Overtone'][k],from_mix=False)
                key.slider_min=-1.
                for j in range(long+1):
                    t=ratio if j==round(ratio*long) else j/long
                    if k==0: delta=V((.108*min(t/ratio,(1-t)/(1-ratio)),0,0))
                    elif k==1:delta=direction*.097*sin(pi*5*t)
                    else:delta=V((0,.058,0))*sin(pi*7*t)
                    for a in range(8):key.data[j*8+a].co+=delta
                def amplitude(f):
                    if k==0:return bend(f,i)/.108
                    if any(n==i and -5<=f-u<=1 for u,n in HANDS):return 0.
                    return sum(.235*VELOCITY[u,n]*exp(-(f-u-1)/5.5)*sin((f-u-1)*(.79 if k==1 else 1.12)) for u,n in NOTES if n==i and 1<=f-u<34)
                animate(key.id_data,key.path_from_id('value'),[amplitude(f) for f in fs],frames=fs)
        fs=list(range(N))
        # Optical harmonics converge on the return optics below the equator.
        end=C+polar(pi+rad(-74+i*148/15),2.75,.055)
        harp,ctr=luminous('Resonance %02d'%i,col,0,True)
        animsocket(ctr,[closure(f,i)*(1.-.377*smooth((RAIL[f]-664)/40))*(.51+.32*smooth((RAIL[f]-640)/20)+.72*pulse(f,i)+.084*sin(f*.16+i)+.28*bell(f,LOCK+1,7)) for f in fs],frames=fs)
        beam('Chord • return',p,end,.0064,harp,inner=.78)
        other,ctr2=luminous('Counterpoint %02d'%i,col,0,True)
        animsocket(ctr2,[smooth((RAIL[f]-598-abs(i-7.5)*5)/18)*(1.-.57*smooth((RAIL[f]-663)/44))*(.235+.148*smooth((RAIL[f]-641)/18)+.305*bell(f,LOCK+1,7)) for f in fs],frames=fs)
        q=C+polar(pi+rad(-74+((i+8)%16)*148/15),2.75,.055)
        beam('Chord • crossecho',p,q,.0055,other)
        # The momentary return paths are real triangles seen edge-on and in reflection.
        m2,ctrl=luminous('Overtone %02d'%i,col,0,True)
        animsocket(ctrl,[(5.25+2.2*pulse(f,i,SHUTTERS,1,2.4))*escapement(f,i,2,5.15) for f in fs],frames=fs)
        fork=raypos(i,.841)+V((.178,-.41,.01) if i==7 else (0,-.365,.015))
        j_adj=i-1 if i>7 else i+1
        adjacent=targets[j_adj]-unit(angles[j_adj])*.02+V((0,-.018,0))
        # A folding mirror returns the harmonic to the neighbouring shutter.
        lateral=unit(angles[i]+pi*.5)
        if i==8:
            # Keep the support to the outside of the returning optical path.
            lateral*=-1
            fork+=V((.053,.026,0))
        knuckle=fork-lateral*.103+V((0,.035,0))
        drivepost=p-lateral*.122+V((0,.054,.042))
        link_start=len(COL.objects)
        rod('Return • carbon stay',drivepost,knuckle,.012 if i!=7 else .019,bronze,.002)
        rod('Return • nickel rim',drivepost-lateral*.014,knuckle-lateral*.014,.0045,gold,.0008)
        rod('Return • cross pin',knuckle,fork,.011,brass,.002)
        cyl('Arm pivot',knuckle,.024,.046,brass,.003,None,'Y',32)
        screw(knuckle+V((0,-.025,0)),.012,None)
        swing=obj('Return gimbal',None,fork)
        facet('Return prism',(0,0,0),.036 if i!=7 else .062,.076 if i!=7 else .136,swing,6)
        ann('Edge band',(0,0,-.002),.035 if i!=7 else .061,.004,.008,brass,.0008,swing,n=24)
        animate(swing,'rotation_euler',[.21+.68*escapement(f,i,4,6) for f in fs],frames=fs,idx=1)
        if i==7:
            # The middle escapement swings its return optic into the split beam.
            # Its stationary bearing, sector and counterweight share the same axle.
            axis=knuckle-drivepost
            off=V((.016,-.026,.008))
            rod('Latch • nickel land',drivepost+axis*.089+off,knuckle+off,.009,gold,.0014)
            rod('Latch • hydraulic slide',drivepost+axis*.31+off,drivepost+axis*.64+off,.015,ceramic,.0013)
            for a in (.296,.334,.64):
                rod('Latch • collar',drivepost+axis*a+off,drivepost+axis*(a+.014)+off,.017,brass,.0015)
            ann('Latch • bezel',knuckle+V((0,-.033,0)),.026,.008,.013,gold,.001,None,'Y',n=40)
            cyl('Latch • journal',knuckle+V((0,-.021,0)),.028,.014,black,.0017,None,'Y',n=40)
            point_of_rotation=obj('Interception • sector',None,drivepost)
            for ob in list(COL.objects)[link_start:]:
                if ob!=point_of_rotation and ob.parent is None:
                    ob.parent=point_of_rotation;ob.location-=drivepost
            keyframes=[0]+list(range(SOLO-24,SOLO+40))+[N-1]
            animate(point_of_rotation,'rotation_euler',[.554*(1-latch(f)) for f in keyframes],frames=keyframes,idx=1)
            axle=drivepost+V((0,-.06,.013))
            cyl('Bearing • shoulder',axle,.059,.14,bronze,.005,None,'Y')
            gear('Engaged sector',(0,-.131,.013),.072,.009,.023,26,brass,point_of_rotation)
            cyl('Bearing • key',axle+V((0,-.088,0)),.041,.024,black,.003,None,'Y')
            screw(axle+V((0,-.103,0)),.022,None)
            leaf=obj('Counterweight',None,(0,0,0),point_of_rotation)
            box('Tungsten shoe',(-.026,-.027,.073),(.056,.071,.126),brass,.008,leaf)
            for z in (.096,.106,.116):box('Latch • inlay',(-.026,-.066,z),(.056,.008,.004),ink,.0008,leaf)
            return_lamp,cue=luminous('Index jewel • return',(1,.678,.279),.02,True)
            sphere('Prism glint',(0,0,0),.0093,return_lamp,swing)
            # On the inbound stroke a green reflection travels with the return lens.
            # The relay settles into a white-gold lock on the following downbeat.
            enter,depart=CROSSING
            def pilot(f):
                # Let the lens fill with green continuously from the first
                # contact. Only the completed triangle receives a white accent.
                charge=.52*smooth((f-enter+2.55)/3.35)+.48*smooth((f-enter+1)/5.5)
                return (charge*(1-smooth((f-SOLO+3)/3))+
                        .48*smooth((f-SOLO-16)/4)*(1-smooth((f-depart)/2)))
            def catch(f):
                tint=.12*smooth((f-enter+2)/6.)*(1.-smooth((f-SOLO+2)/2.))
                return tint+.56*bell(f,depart,1.04)
            dye=node(return_lamp.node_tree,'ShaderNodeMixRGB')
            dye.inputs[1].default_value=(1,.678,.279,1)
            dye.inputs[2].default_value=(.173,1,.154,1)
            animsocket(dye.inputs[0],[min(1.,1.85*pilot(f)+catch(f)) for f in keyframes],frames=keyframes)
            link(return_lamp.node_tree,dye,cue.node,0,0)
            animsocket(cue,[24*catch(f)+4.15*pilot(f)+32*bell(f,SOLO,1.66)+2*bell(f,SOLO+17,1.7) for f in keyframes],frames=keyframes)
            pilotglass,strength=luminous('Green • tracking reflection',col,0,True)
            animsocket(strength,[(5.25+2.2*pulse(f,7,SHUTTERS,1,2.4))*escapement(f,7,2,5.15)
                        +2.34*pilot(f)+1.7*catch(f) for f in keyframes],frames=keyframes)
            def tip_delta(f):
                return (Matrix.Rotation(.554*(1.-latch(f)),3,'Y')@(fork-drivepost))-(fork-drivepost)


        lip=p-unit(angles[i])*.02+V((0,-.018,0))
        # Each segment reaches the body of an optic. Only the path outside the
        # crystal is seen in air; the surface and its internal image remain visible.
        for j,(a,b) in enumerate(((lip,fork),(fork,adjacent),(adjacent,lip))):
            if i==7:
                # The long central return uses offset entrance and exit faces. Route
                # the crossbeam below the two steel pivots and clear the girdles.
                if j==0:a=a+V((-.022,.006,-.052))
                if j==0:b=b+V((.004,0,.027))
                if j==1:a=a+V((.004,0,.027))
                if j==2:
                    a=a+V((0,-.009,-.076))
                    b=b+V((.002,.009,-.064))
            ob=beam('Harmonic',a,b,[.00465,.00412,.00375][j],pilotglass if i==7 and j==0 else m2,inner=.87)
            ob.visible_transmission=False
            if i==7:
                # Extinguish the return paths at the object level. The fixed
                # diagonal and crossbar only exist while the lens is seated.
                # The moving pilot follows the lens before and after the chord.
                first,last=(2*(enter-2),2*(depart+2)) if j==0 else (2*(SOLO-2),2*(SOLO+20))
                animate(ob,'hide_render',[1,1,0,0,1,1],
                        frames=[0,first/2,(first+1)/2,(last-1)/2,last/2,N-1])
            if i==7 and j==0:
                ob.shape_key_add(name='Latched')
                for dim in (0,2):
                    key=ob.shape_key_add(name=('Traverse' if dim==0 else 'Lift'),from_mix=False)
                    key.slider_min=-1.
                    for v in key.data[8:]:v.co[dim]+=1.
                    animate(key.id_data,key.path_from_id('value'),[tip_delta(f)[dim] for f in keyframes],frames=keyframes)
        if i==7:
            for j,(pos,color) in enumerate([(lip,(.29,1.,.28)),(adjacent,(.12,1.,.59)),(fork,(.64,1.,.42))]):
                d=bpy.data.lights.new('Internal return','POINT');d.color=color;d.shadow_soft_size=.009
                pt=obj('Facet spill',d,pos+V((.002,-.008,.003)))
                anim=[.004*escapement(f,7,2,4)+.015*bell(f,SOLO+j*.41,1.3) for f in fs]
                if j==2:
                    animate(pt,'location',[pos+V((.002,-.008,.003))+tip_delta(f) for f in keyframes],frames=keyframes)
                    animate(d,'energy',[.004*escapement(f,7,2,4)+.015*bell(f,SOLO+.82,1.3)
                                        +.034*catch(f)+.003*pilot(f) for f in keyframes],frames=keyframes)
                else:animate(d,'energy',anim,frames=fs)
beams()


def point(name,p,color,power,r):
    data=bpy.data.lights.new(name,'POINT');data.color=color;data.energy=power;data.shadow_soft_size=r
    return obj(name,data,p)
def soft(name,p,target,w,h,power,color,spread=145):
    data=bpy.data.lights.new(name,'AREA');data.shape='RECTANGLE';data.size=w;data.size_y=h;data.energy=power
    data.color=color;data.spread=rad(spread)
    o=obj(name,data,p);o.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler();return o
def gallery():
    section('06    /    Anechoic hall • cast concrete')
    floor=box('Still water finish',(0,1,-.091),(40,44,.18),obsidian,.016)
    # As the register approaches the crown the centre house lights dim.
    house,dimmer=luminous('Recess • apse',(.70,.86,1.),.26)
    animsocket(dimmer,[.26-.254*smooth((RAIL[f]-511)/103.) for f in range(N)])
    for s in (-1,1):
        for k in range(9):
            y=6.6-1.95*k
            box('Gallery wall',(s*7.45,y,6),(.7,1.933,12),stone,.01)
            box('Acoustic blade',(s*6.83,y-.94,5.9),(.92,.38,11.8),stone,.015)
            box('Floor reveal',(s*6.51,y-.08,.125),(.035,1.42,.045),milky,.004)
        for k in range(5):
            p=(s*(1.24+k*1.45),6.6-k*.39,6)
            box('Monolithic pier',p,(1.396,1.96,12),stone,.025)
            box('Coffered mullion',(p[0]-s*.61,p[1]-1.01,5.96),(.15,.21,11.92),stone,.014)
            if k==2:
                box('Recess light',(p[0]+s*.69,p[1]-1.,6.75),(.029,.035,5.9),sky)
            for n in range(8):
                box('Formwork joint',(p[0],p[1]-.981,.7+n*1.56),(1.39,.008,.009),shadow)
                for x in (-.423,.423):
                    cyl('Form tie',(p[0]+x,p[1]-.985,.5+n*1.56),.028,.007,shadow,0,None,'Y',12)
        for i in range(3):
            box('Choir step',(s*5.75,2.1+i*.66,.073+.144*i),(3.35,.65,.15),black,.01)
        box('Recessed cornice',(s*.49,7.09,6),(.18,2.4,12),stone,.017)
        box('Skylight',(s*.339,7.66,10.2),(.072,.04,3.6),house)
        soft('Grazing clerestory',(s*4.5,3.79,7.6),(s*3.6,5.7,3.4),1.15,3.9,146,(.61,.75,1),52)
    box('Apse',(0,8.1,6),(15,.4,12),stone)
    box('Ceiling',(0,0,12),(16,25,.35),stone)
    for y in (-5,-2,1,4,7):
        box('Coffer',(0,y,11.55),(14,.66,.64),stone,.022)
    soft('Daylight • silk',(-3.9,-4.4,7.6),S,3.1,1.32,680,(1,.829,.652))
    soft('Vault • east edge',(4.9,.92,6.46),S,1.1,4.4,1250,(.72,.84,1))
    soft('Warm steel • rim',(-4.,1.12,3.7),(0,0,3),.67,4.8,310,(1.,.60,.29),76)
    soft('North window',(.22,2.2,9.6),(0,0,2.35),3.9,2.1,1050,(.74,.855,1),105)
    soft('Kick strip',(2.41,-3.82,3.),S,.114,2.06,22,(1,.84,.67))
    soft('Table strip',(-.38,-.73,3.12),S,.78,.093,12,(.83,.94,1))
    soft('Front face',(-1.7,-6.5,4.15),(0,0,4),.53,5.1,260,(.79,.88,1))
    cards=bpy.data.collections.new('Flagged • instrument light')
    for part in list(scene.collection.children):
        if not part.name.startswith(('06','03')): cards.children.link(part)
        elif part.name.startswith('03'):
            for surface in part.objects:
                if not surface.name.startswith('Obsidian slab'):cards.objects.link(surface)
    for thing in list(COL.objects):
        if thing!=floor and thing.type=='MESH': cards.objects.link(thing)
    baffles=bpy.data.collections.new('Barn doors • bright cards')
    for part in cards.children:baffles.children.link(part)
    for item in cards.objects:
        if item.name!='The splitter':baffles.objects.link(item)
    # Lower the brightest direct reflections on the splitter, keeping the rail highlights.
    crystal_only=bpy.data.collections.new('Split key • crystal')
    crystal_only.objects.link(bpy.data.objects['The splitter'])
    for thing in list(COL.objects):
        if thing.type=='LIGHT' and thing.name.startswith(('Warm','Daylight','Vault')):
            thing.light_linking.receiver_collection=baffles
            fill=thing.copy();fill.data=thing.data.copy();COL.objects.link(fill)
            fill.data.energy*=.108 if thing.name.startswith('Warm') else .026 if thing.name.startswith('Vault') else .085
            if thing.name.startswith('Vault'):fill.name='Vault diffused'
            fill.light_linking.receiver_collection=crystal_only
        elif thing.type=='LIGHT' and thing.name.startswith(('Warm','Table strip','Kick','Front','Daylight','Vault','North')):
            thing.light_linking.receiver_collection=cards
    # A dim return from the gallery grazes the feet, leaving a contact line at floor level.
    for s in (-1,1):
        bounce=soft('Gallery return',(s*3.72,-3.9,1.01),(s*2.51,.39,.77),2.68,.748,0,(.86,.913,1.),69)
        bounce.light_linking.receiver_collection=cards
        animate(bounce.data,'energy',[smooth((RAIL[f]-390)/75)*(3.50+smooth((RAIL[f]-538)/98)*3.25) for f in range(N)])
        uplight=soft('Apse • uplighter',(s*3.77,3.02,.22),(s*3.9,4.98,3.3),.498,.249,0,(.88,.664,.41),63)
        uplight.visible_glossy=False;uplight.visible_transmission=False
        animate(uplight.data,'energy',[smooth((RAIL[f]-463)/139)*(33+smooth((RAIL[f]-578)/71)*30) for f in range(N)])
        # The thin seam is a reflection on the brushed kickplate, not a luminous overlay.
        for i,(u,v,w,d) in enumerate([(.02,.72,.632,.004),(.871,.72,1.21,.004)]):
            box('Footing • nickel reveal',(s*(3.44-u),-.588 if not i else -.426,.13),(w,d,.032),nickel,.002)
        box('Inset stainless foot',(s*2.67,-.415,.235),(1.50,.025,.021),brass,.004)
        for k in (-1,1):
            cyl('Locating rivet',(s*(3.44+k*.242),-.594,.229),.024,.013,nickel,.001,None,'Y',n=24)
    # Fold light from the gallery floor up onto the shoulders and polished lip.
    # Link each return to its receiving surfaces to leave a black mirror under them.
    basework=bpy.data.collections.new('Obsidian • lower return')
    casing=bpy.data.collections.new('Feet • kick strip')
    for part in scene.objects:
        if part.name.startswith(('White-light source','Spider','Reinforcement','Brace','Obsidian slab')):
            basework.objects.link(part)
        if part.name.startswith(('Footing','Plinth return','Pedestal','Gear bridge','Pivot pedestal','Inset stainless foot','Locating rivet','Drive pinion','Drive • oil pocket','Recessed oil','Pivot cap','Flutes','Axle')):
            casing.objects.link(part)
    coda=list(range(790,N))
    def bank(f):
        return smooth((RAIL[f]-487)/76.)*(.72+.26*smooth((RAIL[f]-594)/61.)+.14*bell(f,LOCK,8))
    def returned(name,linkset,p,q,width,height,gain,tint,spread=110):
        lamp=soft(name,p,q,width,height,0.,tint,spread)
        lamp.light_linking.receiver_collection=linkset
        animate(lamp.data,'energy',[gain*bank(f) for f in coda],frames=coda)
        return lamp
    reflected=returned('Apron • reflected silk',basework,(-.704,-4.21,1.035),(.66,-.35,1.42),2.98,1.74,9.4,(.734,.853,1.))
    reflected.data.shape='ELLIPSE'
    returned('Apron • strip',basework,(-2.9,-1.73,2.27),(0,-.47,1.6),.59,1.52,19.,(1.,.795,.624),90)
    returned('Apron • soft fill',basework,(.07,-5.6,1.31),(0,-.47,1.62),7.45,2.54,8.8,(.853,.934,1.),83)
    for side in (-1,1):
        returned('Floor • return',casing,(side*3.53,-3.16,1.46),(side*2.86,-.26,.46),2.46,1.31,16.7,(.762,.868,1.))
        returned('Rear • arris',casing,(side*4.03,1.6,2.3),(side*2.93,-.07,.42),1.03,1.9,19.,(1.,.767,.512))
    # The final lock raises the fire in the stone with the last sustained note.
    lamp=soft('Splitter • closing key',(.94,-1.61,2.85),S,.59,.286,0.,(.754,.904,1.))
    lamp.light_linking.receiver_collection=crystal_only
    animate(lamp.data,'energy',[smooth((RAIL[f]-570)/86)*(3.75+7.2*bell(f,LOCK,4.1)) for f in coda],frames=coda)


    # The index is lit on its approach to the fixed detent.
    marklamp=point('Moving enamel',C,(1,.53,.19),0,.108)
    marklamp.visible_glossy=False;marklamp.visible_transmission=False
    animate(marklamp,'location',[C+polar(-pi*.25*(1.-turn(f)),3.157,-.534) for f in range(N)])
    animate(marklamp.data,'energy',[smooth((RAIL[f]-543)/26)*(9.7+13*bell(f,LOCK,4))*(1.-smooth((RAIL[f]-662)/33)) for f in range(N)])


    # Two narrow soft boxes bring out the chased marks on the arm.
    brasswork=bpy.data.collections.new('Linkage • flags')
    brasswork.children.link(next(q for q in scene.collection.children if q.name.startswith('04 ')))
    for title,pos,w,h,rgb,gain in [('Pivot • edge',(-.864,-1.71,3.48),.283,1.91,(1.,.878,.688),19.),
             ('Journal • return',(1.88,-2.42,2.87),1.28,.514,(.82,.909,1.),26.)]:
        lamp=soft(title,pos,(.79,-.098,2.68),w,h,0,rgb,105)
        lamp.light_linking.receiver_collection=brasswork
        animate(lamp.data,'energy',[gain*smooth((f-123)/85.)*(1-smooth((f-372)/73.)) for f in range(N)])
    # The front flag protects the small pivot. A second strip grazes the upper
    # train from the side, putting a bright edge on the bevel of each passing tooth.
    rail=bpy.data.collections.new('Upper train • soft return')
    wheels=bpy.data.collections.new('Upper train • edge return')
    for part in scene.collection.children:
        if part.name.startswith(('01    /','02    /')):rail.children.link(part)
    for gearpart in list(scene.objects):
        if gearpart.name.startswith(('Engaged sector','Bearing • key','Bearing • shoulder','Tungsten shoe')):
            rail.objects.link(gearpart)
        if gearpart.name.startswith(('Escapement','Engaged sector','Spring • retaining ring','Machined ring','Gear counterbore','Backplate','Bushing','Bearing • key','Rotary table','Bearing • shoulder')):
            wheels.objects.link(gearpart)
    times=list(range(SOLO-58,SOLO+59))
    def gate_at(f):return smooth((RAIL[f]-334)/21.)*(1.-smooth((RAIL[f]-379)/24.))
    bounce=soft('Rail return',(-1.41,-5.9,4.28),(-.071,-.042,6.22),.91,3.86,0,(.92,.959,1.0))
    bounce.light_linking.receiver_collection=rail
    animate(bounce.data,'energy',[103.*smooth((RAIL[f]-341)/17.)*(1.-smooth((RAIL[f]-366)/18.)) for f in times],frames=times)
    edge=soft('Tooth line',(-1.36,-.576,6.014),(-.077,.012,6.283),.154,.834,0,(1.0,.833,.632),72)
    edge.light_linking.receiver_collection=wheels
    animate(edge.data,'energy',[44.*gate_at(f) for f in times],frames=times)
    # Optical pins light the surrounding hardware at the beat, including its back faces.
    lamp=point('Stray white light',S+V((0,-.016,.028)),(.87,.94,1),4,.04)
    lamp.visible_glossy=False;lamp.visible_transmission=False
    animate(lamp.data,'energy',[.0052+sum(.011*bell(f,k,2) for k,i in NOTES) for f in range(N)])
    for s in (-1,1):
        lamp=point('Plectrum kick',S,(1,.54,.145),.1,.052)
        animate(lamp,'location',[manual_position(s,f)+V((0,-.035,0)) for f in MOTION_CLOCK],frames=MOTION_CLOCK)
        animate(lamp.data,'energy',[sum(.32*VELOCITY[k,i]*bell(f,k,1.31) for k,i in HANDS if (i<8)==(s<0)) for f in MOTION_CLOCK],frames=MOTION_CLOCK)
    for i,(p,c) in enumerate(zip(targets,colors)):
        lamp=point('Chromatic bounce',p+V((0,-.063,-.03)),c,1,.075)
        lamp.visible_transmission=False;lamp.visible_glossy=False
        fs=list(range(N))
        animate(lamp.data,'energy',[.046+.38*pulse(f,i)+.31*closure(f,i) for f in fs],frames=fs)
    # A single scattering medium spans the instrument. Forward lighting stays restricted.
    air,g,out=material('Trace haze')
    scatter=node(g,'ShaderNodeVolumeScatter');scatter.inputs['Density'].default_value=.00060
    scatter.inputs['Color'].default_value=(.62,.74,.91,1);scatter.inputs['Anisotropy'].default_value=.46
    link(g,scatter,out,0,'Volume')
    box('Air',(0,0,5.9),(14,16,11.78),air)
gallery()
def light_tents():
    section('06B   /   Reflected silk and flags')
    # Curved photographic backlights for the refracting surfaces. Do not fill
    # the shadows in the rest of the room. Local UNORM coordinates travel with each flag.
    def silk(name,center,w,h,energy,angle,color,kind):
        m,g,end=material(name)
        src=node(g,'ShaderNodeTexCoord')
        xy=node(g,'ShaderNodeSeparateXYZ')
        link(g,src,xy,'Generated')
        ramp=node(g,'ShaderNodeValToRGB')
        def gradient(n,stops):
            grad=n.color_ramp;grad.interpolation='EASE'
            grad.elements.remove(grad.elements[1])
            for k,(position,amt) in enumerate(stops):
                point=grad.elements.new(position) if k else grad.elements[0];point.position=position
                point.color=(amt,amt,amt,1)
        if kind==0:
            gradient(ramp,[(0,.0),(.15,.22),(.34,.6),(.57,1.),(.73,.8),(.88,.22),(1.,0)])
        else:
            gradient(ramp,[(0,.0),(.22,.23),(.425,.53),(.51,.01),(.59,.05),(.8,1.),(.92,.74),(1.,0.)])
        link(g,xy,ramp,0,0)
        tall=node(g,'ShaderNodeValToRGB')
        gradient(tall,[(0,.0),(.18,.36),(.49,1.),(.87,.77),(1.,0.)])
        link(g,xy,tall,2,0)
        edge=node(g,'ShaderNodeMath',operation='MULTIPLY')
        link(g,tall,edge);link(g,ramp,edge,0,1)
        emission=node(g,'ShaderNodeEmission')
        emission.inputs[0].default_value=(*color,1)
        scale=node(g,'ShaderNodeMath',operation='MULTIPLY')
        scale.inputs[1].default_value=energy
        link(g,edge,scale);link(g,scale,emission,0,'Strength')
        link(g,emission,end)
        m.cycles.emission_sampling='NONE';layout(g)
        vs=[(x,0,z) for x,z in [(-w*.5,-h*.5),(w*.5,-h*.5),(w*.5,h*.5),(-w*.5,h*.5)]]
        panel=mesh(name,vs,[(0,1,2,3)],m,center)
        panel.rotation_euler.z=angle
        panel.visible_camera=False;panel.visible_diffuse=False;panel.visible_glossy=False
        panel.visible_shadow=False;panel.visible_volume_scatter=False
    silk('Softbox • broad',(.1,2.38,2.22),3.45,2.55,.645,0,(.61,.802,1.),1)
    silk('Softbox • mullion',(-2.95,.4,2.63),1.19,3.88,3.6,1.35,(1.,.86,.671),1)
    silk('Softbox • strip',(2.54,1.31,2.24),.76,3.88,4.8,-1.15,(.82,.94,1.),1)
    silk('Softbox • reflector',(.3,-3.85,2.35),2.96,3.41,.59,0,(.76,.85,1.),0)
light_tents()

def dust():
    section('07    /    Suspended dust')
    for layer in range(6):
        vs=[];fs=[]
        for j in range(480):
            if layer<=2:
                p=V((rng.uniform(-1.49,1.49),rng.uniform(-.92,.92),rng.uniform(1.71,4.8)))
            else:p=V((rng.uniform(-3.2,3.2),rng.uniform(-1.25,1.35),rng.uniform(1.8,6.22)))
            r=rng.uniform(.00034,.00168)*(1.53 if layer>2 else 1)
            k=len(vs)
            vs.extend([p+V(x)*r for x in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]])
            fs.extend([tuple(k+j for j in f) for f in ((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))])
        mote=luminous('Mica %d'%layer,[(1,.71,.4),(.66,.84,1),(1,.9,.78)][layer%3],[.87,2.8,.42,1.1,3.1,.31][layer])[0]
        o=mesh('Mica drift',vs,fs,mote);o.visible_shadow=False
        fx=list(range(0,N+1,15))
        animate(o,'location',[(.117*sin(f*.008+layer),.098*cos(f*.011+layer),-.0005*f+.084*cos(f*.016+layer)) for f in fx],frames=fx)
        animate(o,'rotation_euler',[.061*sin(f*.01+layer) for f in fx],frames=fx,idx=2)
dust()
def illuminated():
    section('07B    /    Scattering • motes at the strings')
    jitter=random.Random(611)
    for i,(p,c) in enumerate(zip(targets,colors)):
        axis=(p-S).normalized()
        right=axis.cross(V((0,1,0))).normalized()
        for k in range(3):
            vs=[];fs=[]
            for j in range(80):
                t=jitter.uniform(.13,.92)
                offset=right*jitter.gauss(0,.045+.028*k)+V((0,jitter.gauss(0,.046),0))
                v=raypos(i,t)+offset
                r=jitter.uniform(.00041,.00143)*(1.8 if j%11==0 else 1.125)
                for b in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]:
                    vs.append(v+V(b)*r)
                fs.extend([tuple(6*j+n for n in face) for face in ((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))])
            light,ctrl=luminous('Dust • %02d / %d'%(i+1,k),tuple(.12+.88*x for x in c),1.)
            ob=mesh('In the beam',vs,fs,light);ob.visible_shadow=False;ob.visible_diffuse=False
            ff=list(range(0,N,3))
            phase=1.25*i+2.15*k
            animate(ob,'location',[(.051*sin(.024*f+phase),.036*cos(.033*f+phase),.031*cos(.017*f+phase)-.00042*(RAIL[f]-400)) for f in ff],frames=ff)
            animsocket(ctrl,[.38+(2.55+1.28*sin(.075*f+phase)+16.3*pulse(f,i,GLIDE,3,8))*smooth((RAIL[f]-323)/15)*(1-smooth((RAIL[f]-506)/24))+.26*pulse(f,i) for f in ff],frames=ff)
illuminated()


def refract_pavilion(w,h):
    """Project bundles leaving the pavilion onto the bench, once in linear light.
    Each exit facet sees small, tilted images of the slit reflected by the crown.
    Integrate the spectral bands separately and refocus at the glass/air interface.
    """
    import numpy as np
    from math import cos,sin,pi
    rand=np.random.default_rng(80073)
    straight=np.zeros((h,w,3),dtype=np.float32)
    # approximate spectral distribution of the light and the RGB film response
    bands=[(1.736,(.81,.015,0)),(1.740,(1.,.05,0)),(1.746,(1.,.38,.01)),(1.752,(.67,.82,.005)),
           (1.760,(.16,.98,.04)),(1.768,(.005,.85,.44)),(1.776,(.006,.43,.99)),(1.784,(.05,.056,1.)),(1.792,(.27,.02,.875))]
    for n in range(10):
        # Broad lower facet between consecutive kite junctions. Spin in local coordinates.
        angle=2*pi*n/10
        ax,ay=sin(angle),-cos(angle)
        # distance from centreline and elevation of the two pavilion rings
        tip=.302*.054; edge=.302*.795*cos(pi/10)
        foot=.4195-.53*.516; top=.4195-.165*.516
        norm=(top-foot)/np.hypot(edge-tip,top-foot)
        down=np.sqrt(1.-norm**2)
        for j in range(3):
            count=45000 if j==0 else 23000
            t=rand.uniform(.06,.98,count)
            spread=rand.uniform(-1.,1.,count)
            x=tip+(edge-tip)*t
            z=foot+(top-foot)*t
            y=.302*.795*sin(pi/10)*t*spread
            # Radiant image of the emitter, narrowed on one axis by the collimator.
            a=rand.uniform(.016,.26);b=rand.uniform(-.17,.17)
            margin=rand.uniform(.43,.97)
            tilt=rand.uniform(-.034,.058)
            c=rand.uniform(.12,.37)
            lat=rand.uniform(-.105,.105)
            length=rand.uniform(.18,.61)
            illum=np.exp(-((spread-b)/margin)**4-((t-c-.24)/length)**6)
            phase=rand.uniform(0,6.284)
            illum*=(.85+.13*np.cos(phase+t*15+spread*5))*(.5+t)
            tx=a+tilt*spread+.34*(.69-t)+rand.normal(0,.0018,count)
            ty=lat-y*(2.2+rand.uniform(-.45,.9))+.045*spread**2+.052*(t-.5)+rand.normal(0,.002,count)
            ci=np.sqrt(np.maximum(0.,1.-tx*tx-ty*ty))
            gain=[1.,.47,.27][j]*rand.uniform(.24,1.44)*(.022,.73,.036,1.51,.024,.021,.176,1.44,.033,.41)[n]
            prism_tilt=rand.uniform(-.72,.84)
            wedge=rand.choice((-1.,1.))*rand.uniform(.51,1.69)
            for index,rgb in bands:
                # Tangent components scale by index. Reject total internal reflection.
                tang=index*(tx+prism_tilt*(index-1.76)); across=index*(ty+wedge*(index-1.76))
                cs=1.-tang*tang-across*across
                refr=np.sqrt(np.maximum(0.,cs))
                rx=norm*refr+down*tang
                rz=down*refr-norm*tang
                d=z/np.maximum(.01,rz)
                xx=x+rx*d
                yy=y+across*d
                px=((.5+(ax*xx-ay*yy)/2.35)*w).astype('i')
                py=((.5+(ay*xx+ax*yy)/1.35)*h).astype('i')
                ok=(cs>.004)&(rz>.012)&(px>=0)&(py>=0)&(px<w)&(py<h)
                en=(gain*illum[ok]*ci[ok]*np.minimum(1.,2.*refr[ok]))[:,None]
                np.add.at(straight,(py[ok],px[ok]),en*np.asarray(rgb,'f')[None,:])
    # A narrow emitter has a sharp core and a defocused secondary pupil.
    def blur(p,n):
        for i in range(n):
            for axis in (0,1):
                p=.25*(np.roll(p,1,axis)+np.roll(p,-1,axis)+2.*p)
        return p
    fine=blur(straight,4)
    soft=blur(fine[::4,::4].copy(),5).repeat(4,axis=0).repeat(4,axis=1)
    # Stop down the exit cone with the ten facets of the pavilion. The bevels
    # create narrow rays of concentrated energy alongside the broader folds.
    iy,ix=np.ogrid[:h,:w]
    X=(ix/w-.5)*2.72;Y=(iy/h-.5)*1.735
    az=np.arctan2(X,-Y)
    radius=np.hypot(X,Y)
    cell=az*(5/pi)
    sector=np.floor(cell+.5)
    u=cell-sector
    v=u+.187*np.sin(sector*1.14)+(.28+.12*np.sin(2.*sector))*(radius-.6)
    k=.41+.13*np.cos(sector*2.3)
    aperture=np.clip((k-np.abs(v))/.018+.51,0,1)
    seam=np.exp(-np.abs(v-k+.054)*177.)+.55*np.exp(-np.abs(v+k-.103)*125.)
    seam+=np.exp(-np.abs(v-.097)*234.)*(.84+.8*np.cos(sector*1.66))
    grain=.61+.27*np.cos(56.*v+sector)+.119*np.sin(113.*v-6*radius)
    profile=(.024+aperture*grain+seam*3.55).astype('f')
    light=profile[:,:,None]*fine*.124+soft*.0025
    mx=light.max(axis=2)
    return light/(1.+mx[:,:,None]*.084)



def caustics():
    """Analytic projected irradiance for the slab and back wall.
    Generate spectrum and folded pupil in linear light. Projection is evaluated
    in scene space on the actual stone, so it also appears in polished surfaces.
    """
    import numpy as np
    section('08    /    Chromatic field')
    def pupil(w,h,slab):
        rand=random.Random(304 if slab else 149)
        q=rand.uniform
        pixels=np.zeros((h,w,4),dtype=np.float32)
        pixels[:,:,3]=1.
        def streak(x,y,length,r,a,bow,disperse,gain,white):
            # caustic fold with tip blur, a second surface and a dispersed seam
            co,si=cos(a),sin(a)
            pl=abs(bow)+r+abs(disperse)
            x0=max(0,int(x+min(0,length*co)-pl-1));x1=min(w,int(x+max(0,length*co)+pl+2))
            y0=max(0,int(y+min(0,length*si)-pl-1));y1=min(h,int(y+max(0,length*si)+pl+2))
            if x0>=x1 or y0>=y1:return
            iy,ix=np.ogrid[y0:y1,x0:x1]
            ix=ix.astype('f')-x;iy=iy.astype('f')-y
            u=(ix*co+iy*si)/length
            n=iy*co-ix*si
            t=np.clip(u,0.,1.)
            shape=(np.sin(t*np.float32(pi)).clip(0)**.52)*(1.24-.71*t)
            width=r*(.116+.91*t)*(1.28-.56*t)+.83
            drift=disperse*(.118+.79*t)
            d=n-bow*t*(1-t)*4
            fold=(np.exp(-((d/width)**2)*.94)*.27+np.exp(-np.abs(d/width)*8.2)*.77)
            wrinkle=.98+.10*np.cos(t*22+d*.19)+.06*np.cos(t*88+.4*d)
            for k,b in enumerate([-.46,.018,.53]):
                at=(d-b*drift)/(width+abs(drift)*.126)
                spectral=np.exp(-at*at*2.)*.27+np.exp(-np.abs(at)*3.8)*.80
                pixels[y0:y1,x0:x1,k]+=gain*shape*(white*fold+spectral*(1-white))*wrinkle
        if slab:
            pixels[:,:,:3]+=refract_pavilion(w,h)
        else:
            for k in range(19):
                x=q(.09,.91)*w;y=q(.08,.74)*h
                a=q(.88,2.41)
                if abs(x/w-.5)<.17 and k%3:x+=.21*w*rand.choice([-1,1])
                for j in range(rand.randint(3,7)):
                    l=q(.065,.345)*h
                    streak(x+q(-38,38),y+q(-52,44),l,q(3.,19.),a+q(-.32,.32),
                           l*q(-.084,.084),q(14,49)*rand.choice([-1,1]),q(.21,1.32),q(.04,.27))
                if k%2==1:streak(x,y,q(.05,.17)*h,q(3,9),a+q(1.15,1.61),q(2,22),16,.77,.11)
        mask=np.minimum(np.arange(w),np.arange(w-1,-1,-1))/w
        vert=np.minimum(np.arange(h),np.arange(h-1,-1,-1))/h
        pixels[:,:,:3]*=np.clip(mask*13.,0,1)[None,:,None]
        pixels[:,:,:3]*=np.clip(vert*12.,0,1)[:,None,None]
        image=bpy.data.images.new('Pupil • '+('bench' if slab else 'vault'),width=w,height=h,alpha=False,float_buffer=True)
        image.colorspace_settings.name='Non-Color'
        image.pixels.foreach_set(pixels.ravel());image.update();image.pack()
        return image
    for slab,surface in ((True,mirror),(False,stone)):
        g=surface.node_tree
        out=next(n for n in g.nodes if n.type=='OUTPUT_MATERIAL')
        bsdf=out.inputs['Surface'].links[0].from_node
        light=node(g,'ShaderNodeEmission');add=node(g,'ShaderNodeAddShader')
        link(g,bsdf,add);link(g,light,add,0,1);link(g,add,out)
        surface.cycles.emission_sampling='NONE'
        src=node(g,'ShaderNodeNewGeometry')
        mp=node(g,'ShaderNodeMapping',vector_type='POINT')
        if slab:
            # Stay registered with the main spindle throughout the performance.
            phase=node(g,'ShaderNodeVectorRotate',rotation_type='Z_AXIS')
            link(g,src,phase,'Position')
            link(g,phase,mp)
            animsocket(phase.inputs['Angle'],[-spindle(f) for f in range(N)])
        else:link(g,src,mp,'Position')
        if slab:
            mp.inputs['Scale'].default_value=(1/2.72,1/1.735,1)
        else:
            mp.inputs['Scale'].default_value=(1/14,1/14,1/9.2)
        img=node(g,'ShaderNodeTexImage',image=pupil(1344,768,slab),extension='CLIP',interpolation='Linear')
        link(g,mp,img)
        coords=node(g,'ShaderNodeSeparateXYZ')
        link(g,src,coords,'Position')
        weigh=node(g,'ShaderNodeMapRange')
        weigh.inputs[1].default_value=-.24 if slab else -1.75
        weigh.inputs[2].default_value=.24 if slab else 1.75
        link(g,coords,weigh,'X')
        blend=node(g,'ShaderNodeMixRGB')
        link(g,weigh,blend)
        for idx,side in enumerate((-1,1)):
            pulses=[]
            for f in range(N):
                strike=sum(VELOCITY[k,i]*bell(f,k,3.8)*(1 if (i<8)==(side<0) else .127) for k,i in HANDS)
                chord=smooth((RAIL[f]-549)/105)
                if slab:strength=.225+strike*.91+.205*chord+.693*bell(f,42,5)
                else:strength=.011+strike*.49+.35*chord+.31*bell(f,LOCK+1,8)+.046*chord*sin(f*.104)
                pulses.append((strength,strength,strength,1.))
            animsocket(blend.inputs[idx+1],pulses)
        mult=node(g,'ShaderNodeMixRGB',blend_type='MULTIPLY')
        mult.inputs[0].default_value=1.;link(g,img,mult,0,1);link(g,blend,mult,0,2)
        if slab:
            normal=node(g,'ShaderNodeSeparateXYZ')
            link(g,src,normal,'Normal')
            upper=node(g,'ShaderNodeMapRange')
            upper.inputs[1].default_value=.7;upper.inputs[2].default_value=.995
            link(g,normal,upper,'Z')
            on_top=node(g,'ShaderNodeMixRGB',blend_type='MULTIPLY')
            on_top.inputs[0].default_value=1.
            link(g,mult,on_top,0,1);link(g,upper,on_top,0,2)
            # The aperture moves across the facets. The brightest caustics come and go
            # as each kite catches the white source at a different angle.
            field=node(g,'ShaderNodeTexNoise',noise_dimensions='4D')
            field.inputs['Scale'].default_value=1.91
            field.inputs['Detail'].default_value=2.3
            field.inputs['Roughness'].default_value=.442
            link(g,src,field,'Position')
            animsocket(field.inputs['W'],[.147+.0162*f+.185*sin(.061*f) for f in range(N)])
            mask=node(g,'ShaderNodeMapRange',interpolation_type='SMOOTHSTEP')
            mask.inputs[1].default_value=.378;mask.inputs[2].default_value=.661
            mask.inputs[3].default_value=.024;mask.inputs[4].default_value=1.426
            link(g,field,mask,'Fac')
            gates=node(g,'ShaderNodeMixRGB',blend_type='MULTIPLY')
            gates.inputs[0].default_value=1.
            link(g,on_top,gates,0,1);link(g,mask,gates,0,2)
            mult=gates
        if not slab:
            mod=node(g,'ShaderNodeMixRGB',blend_type='MULTIPLY')
            mod.inputs[0].default_value=.98
            link(g,mult,mod,0,1)
            noise=next(n for n in g.nodes if n.type=='TEX_NOISE')
            link(g,noise,mod,0,2);mult=mod
        link(g,mult,light,0,'Color')
        shifts=[];spins=[]
        for f in range(N):
            w=sum((1 if n<8 else -1)*struck(f,k,3,5) for k,n in HANDS if -4<=f-k<=24)
            if slab:
                shifts.append((.5+.019*sin(.030*f),.50+.027*sin(.030*f),0))
                spins.append((0,0,.013*w+.006*sin(.064*f)))
            else:
                shifts.append((.5+.071*sin(.017*f)+.027*w,.047+.03*cos(.041*f)+.037*w+.089*smooth((RAIL[f]-540)/108),0))
                spins.append((-pi*.5,0,.104*sin(.022*f)+.036*w))
        animsocket(mp.inputs['Location'],shifts);animsocket(mp.inputs['Rotation'],spins)
        layout(g)
    # Soft secondary light pools graze the concrete at the alignment.
    for i in range(6):
        side=-1 if i<3 else 1
        j=2-i if i<3 else i-3
        x=side*(1.27+j*1.45)
        c=[(1,.08,.019),(1.,.335,.047),(.77,.9,.17),(.012,.82,1),(.067,.235,1),(.58,.068,1)][i]
        lamp=point('Prism spill',(x,4.68-.39*j,2.3),c,12.,.785)
        lamp.visible_glossy=False
        lamp.visible_transmission=False
        lamp.data.specular_factor=0.
        fs=list(range(N))
        animate(lamp.data,'energy',[(4.1+sum(112*VELOCITY[k,n]*bell(f,k,3.3) for k,n in HANDS if abs(n/3-i)<1.39)
                +smooth((RAIL[f]-553-6*j)/88)*(128+32*cos(.074*f+i*.53))+147*bell(f,LOCK+1,7)) for f in fs])
        animate(lamp,'location',[(x+.26*sin(.034*f+i),4.68-.39*j,
                 1.77+.58*cos(.061*f+2*i)+1.7*smooth((RAIL[f]-557)/97)) for f in range(N)])
caustics()


def power_on():
    # Blackout, contactor, edge lights, white source, spectral lock, music.
    def rise(x,delay,d):return smooth((x-delay)/d)
    launch=list(range(0,86))
    for light in [o for o in scene.objects if o.type=='LIGHT' and o.data.type=='AREA']:
        if light.data.animation_data is not None:continue
        late=light.name.startswith(('Daylight','Front','Kick','Table','North','Vault diffused'))
        e=light.data.energy
        if light.name=='Front face':
            light_keys=range(N)
            # Flag the softbox when its image would coincide with the small pivot
            # on the moving return. Leave a narrow rim on the bronze bearing.
            edge=lambda f:1.-.948*rise(f,342,16)*(1-rise(f,366,17))
            animate(light.data,'energy',[e*rise(f,23,30)*(.139+.861*rise(RAIL[f],158,102))*(1.-.91*rise(RAIL[f],420,137))*edge(RAIL[f]) for f in light_keys],frames=light_keys)
        elif light.name=='Daylight • silk':
            # The tracking flag cuts the direct reflection on the green escapement.
            light_keys=range(N)
            animate(light.data,'energy',[e*rise(f,23,30)*(1.-.87*bell(RAIL[f],374,29.)) for f in light_keys],frames=light_keys)
        else:animate(light.data,'energy',[e*rise(f,23 if late else 9,30 if late else 17) for f in launch])
    animsocket(W.node_tree.nodes['Background'].inputs[1],[.20*rise(f,9,21) for f in launch])
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        g=m.node_tree
        for lamp in list(g.nodes):
            if lamp.type!='EMISSION':continue
            # This extra switch is independent of the notes' light envelopes.
            src=lamp.inputs['Color']
            mult=node(g,'ShaderNodeMixRGB',blend_type='MULTIPLY')
            mult.inputs[0].default_value=1
            if src.is_linked:g.links.new(src.links[0].from_socket,mult.inputs[1])
            else:mult.inputs[1].default_value=src.default_value
            link(g,mult,lamp,0,'Color')
            if m==mirror or m==stone:offset,d=36,20
            elif m.name.startswith('Indicator'):offset,d=38,18
            elif m.name.startswith('Broadband'):offset,d=28,5
            elif m.name.startswith('λ'):offset,d=33,2
            elif m.name.startswith('Dust'):offset,d=42,16
            elif m.name.startswith('Index jewel'):offset,d=11,7
            else:offset,d=13,26
            vals=[]
            for f in launch:
                factor=rise(f,offset,d)
                if m.name.startswith('Broadband'):factor*=1+1.8*bell(f,35,2.3)
                vals.append((factor,factor,factor,1))
            animsocket(mult.inputs[2],vals)
    for i in range(16):
        onset=34+abs(i-7.5)*1.65
        values=[smooth((f-onset)/6.5) for f in launch]
        prefix='Spectral line | %02d'%(i+1)
        for obj_line in (bpy.data.objects[prefix],bpy.data.objects[prefix+'.001']):
            animate(obj_line,'scale',[(v,v,v) for v in values])
            animate(obj_line,'location',[S*(1-v) for v in values])
    for label in ('Incident white • collimated','Silvery corona'):
        ray=bpy.data.objects[label]
        values=[rise(f,28,6) for f in launch]
        animate(ray,'scale',[(1.,1.,v) for v in values])
        animate(ray,'location',[(0.,0.,1.728*(1-v)) for v in values])
power_on()

def camera():
    section('09    /    Motion control • continuous exposure')
    data=bpy.data.cameras.new('Floating head • 36 mm gate')
    data.sensor_fit='VERTICAL';data.sensor_height=36
    data.dof.use_dof=True;data.dof.aperture_blades=9;data.dof.aperture_ratio=1.06
    data.clip_start=.018;data.clip_end=150
    cam=obj('Motion control',data);scene.camera=cam
    # Frame, camera, optical target, focal length, iris, focus trim, roll in degrees.
    keys=[
        (0,   -.99,-2.16,2.40,    0,0,2.152, 49,1.55,-.08, 0),
        (62,  -.48,-2.32,2.48,    0,0,2.185, 47,1.70,-.08, 0),
        (122,  .29,-2.53,2.61,   .01,0,2.23, 46,1.80,-.04, 0),
        (176, 1.58,-2.91,2.72,   .08,0,2.43, 45,2.08,-.06, .65),
        (221, 3.02,-3.18,3.27,   .40,0,3.05, 41,2.45,-.26,1.25),
        (263, 3.52,-2.78,4.24,  1.26,0,4.28, 38,2.55,-.27,2.10),
        (301, 2.42,-2.18,5.28,  1.04,0,5.37, 38,2.55,-.07,2.29),
        (334, .81,-1.67,5.68,    .138,-.07,5.93, 40,2.52,-.022,1.1),
        (349, .34,-1.526,5.80,   -.04,-.08,5.99, 40,2.7,-.035,.34),
        (370,-.09,-1.47,5.925,   -.046,-.075,5.963, 40,2.94,-.072,0),
        (389,-.49,-1.59,5.934,   -.089,-.06,5.960, 41,2.83,-.041,-.54),
        (410,-1.33,-2.25,5.63, -.257,0,5.61, 40,2.85,-.01,-1.55),
        (439,-2.96,-3.91,4.97, -.35,0,4.545, 38,3.05,-.07,-1.9),
        (471,-4.8,-5.59,4.13,  -.231,0,3.83, 37,3.18,-.16,-1.19),
        (509,-5.76,-7.95,3.10,   .04,0,3.57, 38,3.50,-.055,-.24),
        (550,-4.9,-10.68,2.65,     0,0,3.47, 42,3.85,0.,0),
        (607,-2.14,-12.86,2.74,    0,0,3.36, 47,3.90,0.,0),
        (663,   0,-14.15,3.05,     0,0,3.21, 50,4.0,0.,0),
        (716,   0,-15.89,2.84,     0,0,2.99, 50,4.0,0.,0),
        (749,   0,-16.46,2.72,     0,0,2.90, 50,4.0,0.,0)]
    import numpy as np
    # Piecewise cubic motion. Each extremum has zero speed on its own axis.
    vals=np.array(keys,dtype=np.float64)
    marks=vals[:,0];values=vals[:,1:]
    slopes=np.diff(values,axis=0)/np.diff(marks)[:,None]
    d=np.zeros_like(values)
    for j in range(1,len(keys)-1):
        left,right=slopes[j-1],slopes[j]
        valid=left*right>0
        d[j,valid]=2*left[valid]*right[valid]/(left[valid]+right[valid])
    d[0]=slopes[0]*.56
    def pose(f):
        j=min(len(keys)-2,int(np.searchsorted(marks,f,side='right')-1))
        w=marks[j+1]-marks[j];u=(f-marks[j])/w
        return ((2*u+1)*(1-u)**2*values[j]+(3-2*u)*u*u*values[j+1]+
                u*(1-u)**2*w*d[j]+(u-1)*u*u*w*d[j+1])
    # The head and lens carriage coast through intermediate marks.
    # Convolve physical controls before aiming. The optical centre stays on the subject.
    samples=np.array([pose(f) for f in range(750)])
    delta=np.arange(-31,32)
    kern=np.exp(-.5*(delta/12.0)**2);kern/=kern.sum()
    steady=np.stack([np.convolve(np.pad(ch,(31,31),mode='edge'),kern,mode='valid') for ch in samples.T],axis=1)
    # Ease out of the shutter demo over the full length of the dolly run.
    # The camera's speed on the track is decoupled from the score.
    rolling=np.arange(-30,750+30)
    travel=np.interp(rolling,[-30,170,241,285,310,337,367,381,400,422,461,483,507,541,568,597,780],
                     [-30,170,246,292,314,336,367,381,398,411,437,453,478,522,563,597,780])
    k2=np.exp(-.5*(np.arange(-30,31)/10.7)**2);k2/=k2.sum()
    travel=np.convolve(travel,k2,mode='valid')
    # Lead the first violet interception and follow the mechanisms around the rail.
    # Pan in sensor coordinates so the tracking move stays smooth across changes of lens.
    drift=np.interp(rolling,[-30,168,194,225,248,274,299,320,349,378,395,423,443,465,493,519,780],
                            [0,0,.048,.209,.32,.256,.16,.088,0,0,-.015,-.143,-.228,-.181,-.048,0,0])
    drift=np.convolve(drift,k2,mode='valid')
    # Build the established move as a track in world units. Retain the final
    # composition and give the first third a separate macro dolly and focus pull.
    road=[]
    for f in range(750):
        ease=smooth((f-89)/53)*(1.-smooth((f-560)/80))
        tm=travel[f]-.16*(f-370)*exp(-((f-370)/48.)**2)
        left=int(tm);right=min(left+1,749)
        held=steady[left]+(tm-left)*(steady[right]-steady[left])
        a=samples[f]*(1-ease)+held*ease
        a[5]-=.463*smooth((f-608)/141)
        road.append(np.append(a,drift[f]))
    road=np.array(road)
    #     Frame   dx    dy    dz     aim x  y     z     focal  iris focus     roll
    detail=np.array([
        [0,     .00, .39, .022,    0,  0, -.047,    6., .85, .016,    0.],
        [23,    .00, .36, .022,    0,  0, -.054,    6., .86, .016,    0.],
        [44,    .00, .19, .012, -.063, 0, -.021,    2., .39, .012,    0.],
        [60,    .00,-.157, .00,  -.132, 0,  .012,    0., .12, .000,    0.],
        [90,    .01, .04, .00,  -.038, 0,  .015,   1.2, .12,-.015,    0.],
        [132,   .03, .21, .018,  .016, 0,  .027,   3.5, .20,-.010,   -.4],
        [165,   .05, .47, .043,  .043, 0,  .101,   6.5, .52, .013,   -.8],
        [198,   .10, .78, .081,  .171, 0,  .216,   9.0,1.84, .015,  -1.2],
        [224,   .16, .94, .084,  .257, 0,  .267,  11.5,2.6,  .00,  -1.5],
        [257,   .18,1.00, .118,  .267, 0,  .277,  13.6,3.0,-.019, -1.62],
        [286,   .21, .98, .122,  .365, 0,  .310,  13.3,2.9,-.016, -1.35],
        [313,   .27, .90, .084,  .479, 0,  .314,  12.6,2.4,-.036,  -.93],
        [342,   .27, .62, .009,  .596, 0,  .294,  10.8,1.8,-.055,  -.06],
        [367,   .14, .48,-.056,  .531, 0,  .155,   8.4,1.1,-.030,   .21],
        [391,   .07, .27,-.081,  .202, 0,  .006,   4.0, .8,-.028,   .36],
        [418,   .01, .10,-.084,  .036, 0, -.083,   1.6, .2,-.022,   .18],
        [454,    0., 0.,   0.,      0, 0,     0,    0., 0.,    0.,    0.],
        [1199,   0., 0.,   0.,      0, 0,     0,    0., 0.,    0.,    0.]
    ])
    clock=np.arange(-36,N+36)
    weight=np.exp(-.5*(np.arange(-36,37)/11.8)**2);weight/=weight.sum()
    curve=np.stack([np.convolve(np.interp(clock,detail[:,0],ds),weight,mode='valid') for ds in detail[:,1:].T],axis=1)
    # Slide along the loaded tip, then let focus travel to the moving index.
    # Aim follows the slow component only. The camera does not chase each note.
    linkage=np.array(arm_track)
    follow=np.zeros_like(linkage)
    sm=np.exp(-.5*(np.arange(-48,49)/14.5)**2);sm/=sm.sum()
    for col in range(2):
        for axis in range(3):
            follow[:,col,axis]=np.convolve(np.pad(linkage[:,col,axis],(48,48),mode='edge'),sm,mode='valid')
    loc=[];quat=[];lens=[];focus=[];stop=[]
    for f in range(N):
        t=RAIL[f]
        k=int(t);a=road[k]+(t-k)*(road[min(k+1,749)]-road[k])
        a[:-1]+=curve[f]
        p=V(a[:3]);q=V(a[3:6])
        mm,ap,trim,roll,offset=map(float,a[6:])
        offset+=.076*exp(-((f-539)/34)**2)+.075*exp(-((f-619)/17)**2)
        arm=smooth((f-175)/72.)*(1.-smooth((f-360)/66.))
        swivel=smooth((f-262)/77.)
        show=arm*(.45+.46*swivel)
        centre=follow[f,1]*(.87-.69*swivel)+follow[f,0]*(.13+.69*swivel)
        centre+=np.array([.038*swivel,-.091,-.035*swivel])
        q=q.lerp(V(centre),show)
        mm+=arm*(8.3+34.*swivel)
        ap+=arm*(1.3+2.8*swivel)
        trim*=(1.-show)
        offset*=(1.-show)
        ori=(q-p).to_track_quat('-Z','Y')@Quaternion((0,0,1),rad(roll))
        ori=ori@Quaternion((0,1,0),-math.atan(offset*28.8/mm))
        if quat and ori.dot(quat[-1])<0:ori.negate()
        loc.append(p);quat.append(ori);lens.append(mm);focus.append((q-p).length+trim);stop.append(ap)

    # Sample the complete motion path with continuous velocity at 60 Hz.
    def camera_curve(block,path,keys):
        samples=np.asarray(keys,dtype=np.float64)
        slopes=np.gradient(samples,axis=0)
        poses=np.empty((FRAMES,)+samples.shape[1:],dtype=np.float64)
        poses[::2]=samples
        poses[1:-1:2]=.5*(samples[1:]+samples[:-1])+.125*(slopes[:-1]-slopes[1:])
        poses[-1]=samples[-1]+.5*slopes[-1]
        if path=='rotation_quaternion':
            poses/=np.linalg.norm(poses,axis=1,keepdims=True)
        animate(block,path,poses.tolist(),frames=MOTION_CLOCK)
    cam.rotation_mode='QUATERNION';camera_curve(cam,'location',loc);camera_curve(cam,'rotation_quaternion',quat)
    camera_curve(data,'lens',lens);camera_curve(data,'dof.focus_distance',focus);camera_curve(data,'dof.aperture_fstop',stop)
    for f,name in [(0,'Blackout'),(10,'Contact'),(28,'Source'),(34,'Dispersion'),(FIRST,'First note'),
                   (275,'Plectrum'),(484,'Shutters'),(SOLO,'Escapement'),(839,'Orbit'),(TURN,'Alignment'),(LOCK,'Coda')]:
        scene.timeline_markers.new(name,frame=f*RATE)
    return cam
cam=camera()


def optics():
    g=bpy.data.node_groups.new('Optical finishing','CompositorNodeTree')
    scene.compositing_node_group=g
    g.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    src=node(g,'CompositorNodeRLayers');src.location=(-600,0)
    out=node(g,'NodeGroupOutput');out.location=(460,0)
    def glare(typ,strength,thresh,size,src,x):
        a=node(g,'CompositorNodeGlare');a.location=(x,0)
        a.inputs['Type'].default_value=typ
        a.inputs['Quality'].default_value='High'
        a.inputs['Threshold'].default_value=thresh;a.inputs['Smoothness'].default_value=.54
        a.inputs['Strength'].default_value=strength;a.inputs['Size'].default_value=size
        if typ=='Streaks':
            a.inputs['Streaks'].default_value=6;a.inputs['Streaks Angle'].default_value=.20
            a.inputs['Iterations'].default_value=3;a.inputs['Fade'].default_value=.88
            a.inputs['Color Modulation'].default_value=.23
        link(g,src,a);return a
    x=glare('Streaks',.15,5.5,.25,src,-300)
    x=glare('Fog Glow',.82,.68,.46,x,0)
    iris=node(g,'ShaderNodeMix',data_type='RGBA')
    iris.location=(280,0);out.location=(600,0)
    iris.inputs[6].default_value=(0,0,0,1)
    link(g,x,iris,0,7);link(g,iris,out,2)
    animsocket(iris.inputs[0],[smooth((f-9)/12) for f in range(25)])
optics()
scene.frame_set(0)
scene.render.filepath='//frames/'
print('SCENE READY',len(bpy.data.objects),'objects',round(time.monotonic()-t0,2),'s',flush=True)
if args.save:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'final.blend'),compress=True)
if args.frames:
    for f in map(int,args.frames.split(',')):
        scene.frame_set(f)
        scene.render.filepath=str(OUT/f'{f:04d}.png')
        bpy.ops.render.render(write_still=True)
        print('FRAME',f,round(time.monotonic()-t0,2),'s',flush=True)
if args.render:
    # Use fresh Cycles data through the green shutter close-up. A cached
    # shader can turn a fading emissive path into a solid black silhouette.
    scene.render.filepath=str(OUT/'')+os.sep
    scene.frame_step=args.step
    for lo,hi,reuse in ((0,1287,True),(1288,1449,False),(1450,FRAMES-1,True)):
        begin=max(lo,args.start)
        begin+=(args.start-begin)%args.step
        end=min(hi,args.end)
        if begin>end:continue
        scene.frame_start=begin;scene.frame_end=end
        scene.render.use_persistent_data=reuse
        bpy.ops.render.render(animation=True)
