import bpy, mathutils, math, random, os, sys, time
from mathutils import Vector as V, Matrix as M, Euler, Quaternion
from math import *
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
root=Path(__file__).resolve().parent
scene=bpy.context.scene
def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global scene
    scene=bpy.context.scene
    scene.frame_start=1;scene.frame_end=900;scene.render.fps=30
    scene.render.engine='CYCLES'
    bpy.context.preferences.filepaths.save_version=0
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    w=scene.world=bpy.data.worlds.new('Reflected daylight')
    w.use_nodes=True
    n=w.node_tree.nodes;l=w.node_tree.links
    b=n['Background']
    mix=n.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value=(.32,.44,.69,1)
    mix.inputs[2].default_value=(.0009,.0013,.0028,1)
    l.new(n.new('ShaderNodeLightPath').outputs[0],mix.inputs[0])
    l.new(mix.outputs[0],b.inputs[0])
    b.inputs[1].default_value=.48
    t=scene.compositing_node_group=bpy.data.node_groups.new('Optical diffusion','CompositorNodeTree')
    t.interface.new_socket(name='Image', in_out='OUTPUT',socket_type='NodeSocketColor')
    out=t.nodes.new('NodeGroupOutput')
    g=t.nodes.new('CompositorNodeGlare')
    g.inputs['Type'].default_value='Fog Glow'
    g.inputs['Quality'].default_value='Medium'
    g.inputs['Size'].default_value=.45
    g.inputs['Strength'].default_value=.46
    g.inputs['Threshold'].default_value=1.3
    t.links.new(t.nodes.new('CompositorNodeRLayers').outputs['Image'],g.inputs[0])
    t.links.new(g.outputs[0],out.inputs[0])
batches={}
materials={}
trans=M.Identity(4)
col=None
parent=None
rnd=random.Random(9)
def group(name):
    global col
    flush()
    col=bpy.data.collections.new(name)
    scene.collection.children.link(col)
    rnd.seed(590+sum(map(ord,name)))
def link(name,dat):
    ob=bpy.data.objects.new(name,dat)
    (col if col else scene.collection).objects.link(ob)
    if parent:ob.parent=parent
    return ob
def empty(name):
    return link(name,None)
@contextmanager
def node(ob):
    global parent
    flush()
    last=parent;parent=ob
    yield
    flush();parent=last
@contextmanager
def space(xyz=(0,0,0),rot=(0,0,0),scale=(1,1,1)):
    global trans
    last=trans
    r=Euler(rot).to_matrix() if type(rot) in (tuple,list) else rot
    trans=trans@M.Translation(V(xyz))@r.to_4x4()@M.Diagonal(V(scale).to_4d())
    yield
    trans=last
def axes(x,z):
    z=V(z).normalized();y=z.cross(V(x)).normalized()
    return M((y.cross(z),y,z)).transposed()
def color(s):
    if not isinstance(s,str):return (*s,1) if len(s)==3 else s
    return tuple((int(s[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
def mat(k,c,m=.32,r=.43,glow=0):
    a=materials[k]=bpy.data.materials.new(k)
    a.diffuse_color=color(c)
    a.use_nodes=True
    t=a.node_tree
    p=t.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=color(c)
    p.inputs['Metallic'].default_value=m
    p.inputs['Roughness'].default_value=r
    if glow:
        p.inputs['Emission Color'].default_value=color(c)
        p.inputs['Emission Strength'].default_value=glow
        a.cycles.emission_sampling='NONE'
    return a
def palette():
    for v in [('navy','384457'),('blue','414D5F'),('pale','565F6C'),('slate','232F42'),('gun','30343A',.64),('titan','555860',.69),('metal','949494',.81,.33),('bright','C3C1BB',.79,.29),('ink','13151A',.34),('black','090C11',.14),('white','C3C0B5'),('bone','9F9D96'),('gold','C3822A'),('brass','93724A',.65),('copper','945B44',.79,.31),('red','A14932'),('rubber','19191B',.07,.71),('fabric','292932',.05,.75),('glass','0C1621',.65,.115),('light','FFD2A1',0,.25,8),('led','FFAD49',0,.3,5),('cold','B2DFFF',0,.2,8),('drive','86C8FF',.1,.22,27)]:
        mat(*v)
def batch(pts,faces,k,b=0,s=False):
    key=round(b,5)
    if key not in batches:batches[key]=([],[],[],{},[])
    vs,fs,ms,ks,sm=batches[key]
    i=len(vs)
    vs.extend(trans@V(v) for v in pts)
    rev=trans.determinant()<0
    for j,f in enumerate(faces):
        fs.append(tuple(i+h for h in (reversed(f) if rev else f)))
        m=k if isinstance(k,str) else k[j]
        ms.append(ks.setdefault(m,len(ks)))
        sm.append(s if type(s)==bool else s[j])
def flush():
    for b,(vs,fs,ms,ks,sm) in batches.items():
        me=bpy.data.meshes.new(col.name+' • '+str(len(vs)))
        me.from_pydata(vs,[],fs)
        for k in ks:me.materials.append(materials[k])
        me.polygons.foreach_set('material_index',ms)
        me.polygons.foreach_set('use_smooth',sm)
        # Unit square edge coordinates reconstructed on flat plates, before edge rolling.
        if b>0 and len(fs)>0:
            from array import array
            mask=array('f')
            for f,smooth in zip(fs,sm):
                if smooth or len(f)<4:
                    mask.extend([0.0]*(len(f)*2))
                elif len(f)==4:
                    mask.extend((-1.,-1.,1.,-1.,1.,1.,-1.,1.))
                else:
                    vec=[vs[idx] for idx in f]
                    dims=[(min(v[i] for v in vec),max(v[i] for v in vec),i) for i in range(3)]
                    dims.sort(key=lambda x:x[0]-x[1])
                    mask.extend((2*(v[i]-low)/max(high-low,.0001)-1) for v in vec for low,high,i in dims[:2])
            attr=me.uv_layers.new(name='Seam')
            attr.uv.foreach_set('vector',mask)
        me.update()
        obj=link(me.name,me)
        if b:
            mod=obj.modifiers.new('Rolled edges','BEVEL')
            mod.width=b;mod.segments=2;mod.limit_method='ANGLE';mod.angle_limit=.395
            mod.use_clamp_overlap=False;mod.harden_normals=True
    batches.clear()
def loft(rows,k,b=0,s=False,closed=True,caps=True):
    n=len(rows[0]);fs=[];sm=[];m=[]
    for i in range(len(rows)-1):
        for j in range(n if closed else n-1):
            a=i*n+j;d=i*n+(j+1)%n
            fs.append((a,d,d+n,a+n));sm.append(s);m.append(k[j%len(k)] if type(k)!=str else k)
    if caps:
        fs.extend([tuple(reversed(range(n))),tuple(range((len(rows)-1)*n,len(rows)*n))])
        sm.extend([False]*2);m.extend([m[0]]*2)
    batch([v for row in rows for v in row],fs,m,b,sm)
def box(p,d,k,b=0,rot=None):
    if rot is not None:
        with space(p,rot): box((0,0,0),d,k,b)
        return
    x,y,z=p;u,v,w=[t*.5 for t in d]
    batch([(x+i*u,y+j*v,z+a*w) for a in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],k,b)
def ringpts(w,h,c=0,N=1):
    if not c:return [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
    return [(a*(w/2-c)+c*cos(t),d*(h/2-c)+c*sin(t)) for i,(a,d) in enumerate(((1,-1),(1,1),(-1,1),(-1,-1))) for j in range(N+1) for t in [(i-1+j/N)*pi/2]]
def slab(xyz,points,dep,k,b=0,ax='Y'):
    x,y,z=xyz
    def point(u,v,h):
        if ax=='Y':return (x+u,y-h,z+v)
        if ax=='X':return (x+h,y+u,z+v)
        return (x+u,y+v,z+h)
    loft([[point(u,v,h) for u,v in points] for h in (-dep/2,dep/2)],k,b)
def panel(xyz,w,h,d,c,k,b=0,ax='Y',N=1):
    slab(xyz,ringpts(w,h,c,N),d,k,b,ax)
def rim(p,w,h,d,c,t,k,b=0,ax='Y',N=1):
    x,y,z=p
    def row(a,f):
        return [(x+u,y-f,z+v) if ax=='Y' else (x+f,y+u,z+v) if ax=='X' else (x+u,y+v,z+f) for u,v in ringpts(w-2*a,h-2*a,max(.001,c-a*.57),N)]
    loft([row(a,f*d) for a,f in ((0,-.5),(0,.5),(t,.5),(t,-.5),(0,-.5))],k,b,caps=False)
def cyl(a,end,r,k,b=0,n=16,r2=None,s=True):
    a=V(a);end=V(end);axis=(end-a).normalized()
    basis=axes(axis.orthogonal(),axis)
    vv=[basis@V((cos(j*tau/n),sin(j*tau/n),0)) for j in range(n)]
    loft([[o+t*u for u in vv] for o,t in ((a,r),(end,r if r2==None else r2))],k,b,s)
def beam(a,end,w,h,k,b=0):
    a=V(a);end=V(end);z=end-a
    x=(1,0,0) if abs(z.normalized().x)<.998 else (0,1,0)
    box((a+end)*.5,(w,h,z.length),k,b,axes(x,z))
def orb(p,r,k,n=24):
    with space(p):
        loft([[(r[0]*cos(t)*cos(a),r[1]*sin(t)*cos(a),r[2]*sin(a)) for j in range(n) for t in [j*tau/n]] for i in range(n//2+1) for a in [(i*2/n-.5)*(pi-.001)]],k,s=True)
def pipe(points,r,k,rad=0,n=12,steps=6,loop=False):
    pts=list(map(V,points));p=[pts[0]]
    for a,c,d in zip(pts,pts[1:],pts[2:]):
        l=min((c-a).length*.49,(d-c).length*.49,rad)
        if l==0:p.append(c);continue
        f=c+(a-c).normalized()*l;g=c+(d-c).normalized()*l
        for i in range(steps+1):
            t=i/steps;p.append(f*((1-t)**2)+2*c*t*(1-t)+g*t*t)
    p.append(pts[-1])
    rows=[];x=None
    for i,u in enumerate(p):
        tangent=(p[min(i+1,len(p)-1)]-p[max(0,i-1)]).normalized()
        if x is None:x=tangent.orthogonal()
        bas=axes(x,tangent)
        x=bas.col[0].copy()
        rows.append([u+bas@V((r*cos(t),r*sin(t),0)) for j in range(n) for t in [j*tau/n]])
    loft(rows,k,0,True,caps=not loop)
def light(p,target,power,size,c=(1,.7,.45),typ='AREA',width=None):
    dat=bpy.data.lights.new('Practical',typ)
    dat.energy=power;dat.color=c
    if typ=='AREA':
        dat.size=size
        if width:dat.shape='RECTANGLE';dat.size_y=width
    if typ=='SUN':dat.angle=size
    if typ=='POINT':dat.shadow_soft_size=size
    ob=link('Practical',dat);ob.location=trans@V(p)
    ob.rotation_euler=(trans@V(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
def camera(name='Voyage'):
    dat=bpy.data.cameras.new(name)
    dat.clip_end=90000;dat.clip_start=.045
    dat.sensor_fit='HORIZONTAL'
    ob=bpy.data.objects.new(name,dat);scene.collection.objects.link(ob)
    ob.rotation_mode='QUATERNION'
    return ob
def pose(ob,p,target,lens=35,roll=0,sx=0,sy=0,focus=None,stop=4):
    ob.location=p;ob.rotation_quaternion=(V(target)-V(p)).to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(roll))
    d=ob.data;d.lens=lens;d.shift_x=sx;d.shift_y=sy
    d.dof.use_dof=bool(focus)
    if focus:d.dof.focus_distance=focus;d.dof.aperture_fstop=stop
def uv(a,b,c,d,u,v):
    return V(a).lerp(V(b),u).lerp(V(d).lerp(V(c),u),v)
def patch(q,x0=0,x1=1,y0=0,y1=1):
    return [uv(*q,u,v) for u,v in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
def skin(q,k,t,b=0,lift=0):
    q=list(map(V,q));n=(q[2]-q[0]).cross(q[3]-q[1]).normalized()
    loft([[pt+n*h for pt in q] for h in (lift-t,lift)],k,b)
    return n
def mark(p,h,k='ink',depth=.002,rot=(0,0,0),wide=1):
    # Stencilled ship number, on the local -Y face
    with space(p,rot,(h*wide,depth,h)):
        for x in (-.337,.337):
            for side in (-1,1):
                outline=[(.019,-.5),(.155,-.5),(.285,-.37),(.285,.37),(.155,.5),(.019,.5),(.019,.335),(.067,.335),(.101,.295),(.101,-.295),(.067,-.335),(.019,-.335)]
                if x>0 and side<0:outline=[(.019,-.5),(.155,-.5),(.285,-.37),(.285,-.225),(.101,-.225),(.101,-.295),(.067,-.335),(.019,-.335)]
                with space((x,0,0),scale=(side,1,1)):
                    slab((0,0,0),outline,1,k)
            if x>0:
                slab((x,0,0),[(-.135,-.153),(.125,-.153),(.125,.003),(-.063,.003),(-.1,.038),(-.1,.295),(-.067,.335),(-.019,.335),(-.019,.5),(-.155,.5),(-.285,.37),(-.285,-.034)],1,k)
def label(p,text,h,k='white',rot=(0,0,0),align='CENTER'):
    d=bpy.data.curves.new(text,'FONT')
    d.body=text;d.size=h;d.align_x=align;d.align_y='CENTER'
    d.materials.append(materials[k])
    ob=link(text,d)
    ob.matrix_basis=trans@M.Translation(p)@Euler(rot).to_matrix().to_4x4()@M.Rotation(pi/2,4,'X')
    return ob
def bolt(p,r=.012,ax='Y',k='metal',deep=False):
    a=V(p);d={'Y':V((0,-1,0)),'X':V((1,0,0)),'Z':V((0,0,1))}[ax]*r
    cyl(a-.14*d,a+.11*d,r*1.36,'ink',n=10)
    cyl(a+.08*d,a+.42*d,r,k,n=8,s=False)
    if deep:cyl(a+.407*d,a+.44*d,r*.45,'black',n=6,s=False)
