"""Pip • a little marsh gecko. Run through ../blender.sh background."""
import os,sys,math,bpy,bmesh,numpy as np
from math import cos,sin,pi,radians,sqrt,exp,atan2
from mathutils import Vector as V, Matrix as M, Quaternion as Q
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,base+'/work')
args=sys.argv[sys.argv.index('--')+1:]
os.chdir(base)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=30
scene.frame_start=1
scene.frame_end=32
scene.unit_settings.system='METRIC'
U=.12
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
def norm(v): return V(v).normalized()
def clamp(v):return min(1,max(0,v))
def smooth(x):
    t=clamp(x)
    return t*t*(3-2*t)
def axes(n,up=Z):
    n=norm(n)
    a=norm(n.cross(up))
    return a,n.cross(a)
def weights(a,b,t):
    return {k:v for k,v in [(a,1-clamp(t)),(b,clamp(t))] if v>.00001}
def mixw(a,b,t):
    if type(a)==str:a={a:1}
    if type(b)==str:b={b:1}
    t=clamp(t)
    return {k:a.get(k,0)*(1-t)+b.get(k,0)*t for k in sorted(set(a)|set(b)) if a.get(k,0)*(1-t)+b.get(k,0)*t>.00001}
charts={}
mats={}
def chart(name,rect,color,shine=False):
    charts[name]=rect
    if not textured:
        if name in mats:return
        mat=bpy.data.materials.new(name)
        mat.use_backface_culling=True
        mat.diffuse_color=[*[(c/255)**2.2 for c in color],1]
        mat.use_nodes=True
        bs=mat.node_tree.nodes.get("Principled BSDF")
        bs.inputs['Base Color'].default_value=mat.diffuse_color
        bs.inputs['Roughness'].default_value=.24 if shine else .56
        mats[name]=mat
def uv(name,u,v):
    x,y,w,h=charts[name]
    return ((x+u*w)/1024.,1-(y+v*h)/1024.)
textured='paint' in args
if textured:
    if 'cache' not in args:exec(open('work/paint.py').read())
    img=bpy.data.images.load(base+'/work/'+('Pip.png' if '2k' in args else 'Pip1k.png'))
    img.name='Pip • Pigments'
    img.pack()
    for name,rough in [('Marsh | Skin',.55),('Nectar | Eyes',.205)]:
        mat=bpy.data.materials.new(name)
        mat.use_backface_culling=True
        mat.use_nodes=True
        tree=mat.node_tree
        pbr=tree.nodes.get('Principled BSDF')
        pbr.inputs['Roughness'].default_value=rough
        pbr.inputs['Specular IOR Level'].default_value=.24 if rough>.3 else .25
        node=tree.nodes.new('ShaderNodeTexImage')
        node.location=(-420,360)
        node.image=img
        tree.nodes.active=node
        tree.links.new(node.outputs['Color'],pbr.inputs['Base Color'])
        mats[name]=mat
class Form:
    def __init__(self,name,kind='Marsh | Skin'):
        self.name=name
        self.matname=kind
        self.pts=[];self.w=[];self.fs=[];self.uv=[];self.ms=[]
    def vert(self,co,w):
        self.pts.append(V(co))
        self.w.append({w:1.} if type(w)==str else w)
        return len(self.pts)-1
    def face(self,vs,uvs,material):
        if len(set(vs))!=len(vs):
            seen=set()
            z=[(v,tc) for v,tc in zip(vs,uvs) if not(v in seen or seen.add(v))]
            if len(z)<3:return
            vs,uvs=zip(*z)
        self.fs.append(tuple(vs));self.uv.extend(uvs);self.ms.append(material)
    def bridge(self,lo,hi,m,v0,v1,skip=(),offset=0):
        n=len(lo)
        for i in range(n):
            if i in skip:continue
            j=(i+1)%n;u0=(i+offset)/n;u1=(i+offset+1)/n
            self.face([lo[i],lo[j],hi[j],hi[i]],[uv(m,u0,v0),uv(m,u1,v0),uv(m,u1,v1),uv(m,u0,v1)],m)
    def ring(self,c,A,B,n,w,twist=0):
        return [self.vert(V(c)+cos(2*pi*i/n+twist)*A+sin(2*pi*i/n+twist)*B,w) for i in range(n)]
    def loft(self,loops,m,v=None):
        if v is None:v=np.linspace(0,1,len(loops))
        for i in range(len(loops)-1):self.bridge(loops[i],loops[i+1],m,v[i],v[i+1])
    def blob(self,c,A,B,C,w,m,n=10,ns=6,p=1):
        c=V(c);loops=[]
        for j in range(ns+1):
            a=pi*(j/ns-.5)
            if j in (0,ns):loops.append([self.vert(c+C*sin(a),w)]*n)
            else:loops.append(self.ring(c+C*math.copysign(abs(sin(a))**p,sin(a)),A*cos(a)**p,B*cos(a)**p,n,w))
        self.loft(loops,m)
    def finish(self):
        # Remove any unused vertices from the shoulder/hip openings
        used=sorted(set(v for f in self.fs for v in f))
        ix={v:i for i,v in enumerate(used)}
        self.ix=ix
        me=bpy.data.meshes.new(self.name)
        me.from_pydata([self.pts[i]*U for i in used],[],[[ix[v] for v in f] for f in self.fs])
        layer=me.uv_layers.new(name='Pigment')
        layer.data.foreach_set("uv",np.array(self.uv,dtype=np.float32).ravel())
        if textured:me.materials.append(mats[self.matname])
        else:
            palette=sorted(set(self.ms))
            for name in palette:me.materials.append(mats[name])
            for p,n in zip(me.polygons,self.ms):p.material_index=palette.index(n)
        bm=bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        print(self.name,'nonmanifold:',sum(1 for e in bm.edges if not e.is_manifold),'small faces:',sum(1 for f in bm.faces if f.calc_area()<1e-10))
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:p.use_smooth=True
        ob=bpy.data.objects.new(self.name,me)
        char.objects.link(ob)
        groups={}
        for i in used:
            for g,wt in self.w[i].items():
                if g not in groups:groups[g]=ob.vertex_groups.new(name=g)
                groups[g].add([ix[i]],float(wt),'REPLACE')
        me.calc_loop_triangles()
        print(self.name,len(me.vertices),len(me.loop_triangles))
        return ob
char=bpy.data.collections.new("PIP  /  Marsh gecko")
scene.collection.children.link(char)
skin=Form("Pip • Hide")
eye=Form("Pip • Eyes",'Nectar | Eyes')
lily=Form("Pip • Water lily")
mint=(56,191,144)
cream=(255,223,144)
sun=(255,174,60)
pine=(16,83,77)
plum=(82,20,40)
rose=(240,76,100)
chart('coat',(5,5,489,619),mint)
chart('face',(5,636,489,383),mint)
chart('fore',(506,5,185,301),mint)
chart('hind',(702,5,185,301),mint)
chart('iris',(506,319,281,281),sun,True)
chart('hood',(505,612,382,140),mint)
chart('palm',(900,5,119,110),mint)
chart('finger',(900,127,119,148),sun)
chart('bottom',(902,286,115,52),cream)
chart('tongue',(801,350,217,115),rose)
chart('throat',(802,475,215,50),plum)
chart('chin',(804,538,214,58),cream)
chart('rim',(900,608,118,66),pine)
chart('accent',(901,688,118,62),sun)
chart('nostril',(505,765,100,64),pine)
chart('beads',(614,765,115,65),cream)
chart('crest',(739,766,124,63),mint)
chart('leaf',(505,842,226,176),pine)
chart('petal',(742,844,155,175),rose)
chart('nectar',(907,843,112,80),sun)
chart('vein',(907,938,112,78),mint)
chart('dew',(879,765,140,64),cream)
for sn in ('fore','hind'):pass
exec(open('work/model.py').read())
objs=[s.finish() for s in [skin,eye,lily] if s.pts]
print('TOTAL triangles:',sum(len(o.data.loop_triangles) for o in objs))
if 'rig' in args:
    exec(open('work/rig.py').read())
if 'probe' in args:exec(open('work/probe_motion.py').read())
if 'audit' in args:exec(open('work/audit.py').read())
exec(open('work/studio.py').read())
if 'save' in args:exec(open('work/save.py').read())
