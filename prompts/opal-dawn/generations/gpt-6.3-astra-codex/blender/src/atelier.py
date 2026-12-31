"""Modelling vocabulary shared by the Opal Dawn atelier. Distances in mm until emission."""
from math import sin, cos, pi, exp, atan2, radians, sqrt, hypot, floor, acos, tan, copysign
from functools import lru_cache
import numpy as np
import bpy, bmesh
from mathutils import Vector as V, Matrix, Quaternion, Euler

X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
TAU=2*pi
SIDES=((1,'L'),(-1,'R'))
def clamp(t,a=0.,b=1.): return min(b,max(a,t))
def smooth(a,b,t):
    x=clamp((t-a)/(b-a))
    return x*x*(3-2*x)
def gauss(x,s): return exp(-(x/s)**2)
def mix(a,b,t): return a+(b-a)*t
def unit(q):
    v=V(q)
    return v.normalized() if v.length>.000001 else X.copy()
def reject(v,n): return v-v.dot(n)*n
def perp(v, hint=Y):
    q=reject(hint,v)
    if q.length<.0001: q=reject(Z if abs(v.z)<.8 else X,v)
    return unit(q)
def sample(n,loop=False):
    return (k/n for k in range(n+int(not loop)))
def spline(values,t):
    """Cardinal interpolation with endpoint tangents."""
    n=len(values)-1
    p=clamp(t)*n
    i=min(n-1,int(p)); u=p-i
    a,b,c,d=values[max(i-1,0)],values[i],values[i+1],values[min(i+2,n)]
    m=(c-a)*.5 if i else c-b
    l=(d-b)*.5 if i+2<=n else c-b
    return b+(m+((3*(c-b)-2*m-l)+(m+l-2*(c-b))*u)*u)*u
def table(values,x):
    """Nonuniform cubic through (coordinate, value, ...) tuples."""
    if x<=values[0][0]: return values[0][1:]
    if x>=values[-1][0]: return values[-1][1:]
    for i in range(len(values)-1):
        if x<=values[i+1][0]: break
    a,b,c,d=values[max(i-1,0)],values[i],values[i+1],values[min(i+2,len(values)-1)]
    k=c[0]-b[0]; u=(x-b[0])/k
    return tuple(j+(m+((3*(h-j)-2*m-l)+(m+l-2*(h-j))*u)*u)*u
                for w,j,h,e in zip(a[1:],b[1:],c[1:],d[1:])
                for m,l in [((h-w)*k/(c[0]-a[0]),(e-j)*k/(d[0]-b[0]))])
def path(points,n):
    p=list(map(V,points))
    return [spline(p,t) for t in sample(n)]
def linear(v):
    return v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4
@lru_cache(None)
def rgb(s):
    return tuple(linear(int(s[k:k+2],16)/255.) for k in (0,2,4))
def col(c): return rgb(c) if isinstance(c,str) else c
def tint(a,b,t):
    t=clamp(t)
    a,b=col(a),col(b)
    return tuple(mix(i,j,t) for i,j in zip(a,b))
def ramp(stops,v):
    if v<stops[0][0]: return col(stops[0][1])
    for (i,a),(j,b) in zip(stops,stops[1:]):
        if v<j: return tint(a,b,(v-i)/(j-i))
    return col(stops[-1][1])
def wt(w):
    if type(w)==str: return {w:1.}
    return w
def weights(a,b,t):
    if t<.0001: return a
    if t>.9999: return b
    s={n:k*(1-t) for n,k in wt(a).items()}
    for n,k in wt(b).items(): s[n]=s.get(n,0)+k*t
    return s
def on(f,t): return f(t) if callable(f) else f
def numbered(i,stem='Lock'): return f'{stem}.{i:02d}'
def switch(ob,mode):
    if bpy.context.mode!='OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    if mode!='OBJECT': bpy.ops.object.mode_set(mode=mode)
def link(obj,folder):
    c=bpy.data.collections.get(folder)
    if c is None:
        c=bpy.data.collections.new(folder)
        bpy.context.scene.collection.children.link(c)
    c.objects.link(obj)
    return obj

PALETTE={
    'Skin':('Porcelain   /   apricot','fac7b2',.62,.0,.19),
    'Face':('Porcelain   /   soft blush','fbcab8',.62,.0,.19),
    'Line':('Liner   /   wine','31172c',.79,.0,.25),
    'Eye':('Iris   /   mauve','8061a3',.32,.0,.37),
    'Lip':('Petal lacquer','dc6a77',.30,.0,.21),
    'Silk':('Moon pearl   /   silk','bc9cdc',.28,.18,.36),
    'Lining':('Moon pearl   /   charmeuse','b090cf',.52,.07,.23),
    'Hair':('Moonstone   /   lavender','b494d7',.41,.1,.33),
    'Luster':('Satin   /   indigo','39223d',.4,.12,.17),
    'Gold':('Electrum   /   chased','fbb95a',.23,.55,.43),
    'Plume':('Daybreak   /   fire gold','ffb253',.32,.42,.54),
    'Gem':('Ametrine   /   cut','a52485',.2,.40,.42),
    'Neon':('Nail enamel   /   ultraviolet','fa54c4',.22,.15,.89),
    'Light':('Dew   /   glint','fff9ee',.2,.04,1.34),
    'Spark':('Aurora   /   fleck','fff6f2',.22,.1,2.8),
}
def make_material(key,pbr=False):
    name,base,rough,metal,em=PALETTE[key]
    if pbr: name='PBR   /   '+name
    if name in bpy.data.materials: return bpy.data.materials[name]
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.diffuse_color=(*rgb(base),1)
    mat.roughness=rough
    mat.metallic=metal
    nt=mat.node_tree
    nt.nodes.clear()
    def node(typ,x,y,title=''):
        n=nt.nodes.new('ShaderNode'+typ);n.location=x,y;n.label=title
        return n
    def setin(inp,v):
        if hasattr(v,'node'): nt.links.new(v,inp)
        else: inp.default_value=(*col(v),1) if type(v)==str else v
    out=node('OutputMaterial',1080,100)
    paint=node('VertexColor',-1040,440,'Hand-painted gradients')
    paint.layer_name='Opal'
    c=paint.outputs['Color']
    if pbr:
        bs=node('BsdfPrincipled',650,100)
        setin(bs.inputs['Base Color'],c)
        setin(bs.inputs['Roughness'],rough)
        setin(bs.inputs['Metallic'],metal)
        if key in ('Light','Spark','Neon'):
            setin(bs.inputs['Emission Color'],(*rgb(base),1))
            setin(bs.inputs['Emission Strength'],.12 if key=='Neon' else .65)
        setin(out.inputs[0],bs.outputs[0])
        return mat
    # Deterministic high-key toon look. The key and reflected sky respond to surface
    # normals in world space. Silhouettes and gloss follow the viewing direction.
    def vec(op,a,b,x,y,lab=''):
        n=node('VectorMath',x,y,lab);n.operation=op;setin(n.inputs[0],a);setin(n.inputs[1],b)
        return n.outputs['Value' if op=='DOT_PRODUCT' else 0]
    def grad(inp,stops,x,y,lab=''):
        n=node('ValToRGB',x,y,lab);r=n.color_ramp;r.interpolation='EASE'
        r.elements.remove(r.elements[1])
        for i,(p,co) in enumerate(stops):
            e=r.elements[0] if i==0 else r.elements.new(p)
            e.position=p;e.color=(*col(co),1)
        setin(n.inputs[0],inp);return n.outputs[0]
    def blend(mode,a,b,k,x,y):
        n=node('MixRGB',x,y);n.blend_type=mode
        setin(n.inputs[0],k);setin(n.inputs[1],a);setin(n.inputs[2],b);return n.outputs[0]
    g=node('NewGeometry',-1350,0)
    normal=g.outputs['Normal'];inc=g.outputs['Incoming']
    keydir=tuple(unit((.46,-.64,.80)))
    dot=vec('DOT_PRODUCT',normal,keydir,-1040,75,'Morning light')
    vdot=vec('DOT_PRODUCT',normal,inc,-1020,-180,'Incidence')
    # A second broad source keeps the reverse of a full turnaround model legible.
    fill=vec('DOT_PRODUCT',normal,tuple(unit((-.52,.82,.74))),-1070,-740,'Reflected sky')
    ratio=node('Math',-850,-760);ratio.operation='MULTIPLY'
    setin(ratio.inputs[0],fill);setin(ratio.inputs[1],.88)
    boxed=node('Math',-812,391);boxed.operation='MAXIMUM'
    setin(boxed.inputs[0],dot);setin(boxed.inputs[1],ratio.outputs[0]);dot=boxed.outputs[0]
    if key in ('Skin','Face'):
        d=grad(dot,[(0,'d59897'),(.115,'dca398'),(.16,'e7ae9f'),(.28,'efc2b3'),(.56,'ffede1'),(.88,'ffffff')],-800,130)
        c=blend('MULTIPLY',c,d,.46 if key=='Face' else .84,-450,310)
        rim=grad(vdot,[(0,'f0d3e4'),(.05,'f6c5ce'),(.16,'5a394b'),(.35,'170d18'),(.52,'000000')],-800,-180)
        c=blend('ADD',c,rim,.32,10,250)
        gl=grad(dot,[(0,'000000'),(.948,'000000'),(.99,'ffe0d1')],-400,-310)
        c=blend('ADD',c,gl,.14,270,300)
    elif key=='Plume':
        d=grad(dot,[(0,'983a15'),(.29,'cd6f31'),(.5,'ffe096'),(.6,'ffffff'),(.8,'ffcc87'),(1,'ffffff')],-565,110)
        c=blend('MULTIPLY',c,d,.45,-300,335)
        gold=grad(vdot,[(0,'fffad3'),(.16,'ffe08b'),(.41,'ea991e'),(.54,'77340b'),(.76,'0a0000'),(1,'020000')],-620,-216)
        c=blend('ADD',c,gold,.54,-15,215)
        rev=vec('REFLECT',inc,normal,-955,-483)
        gloss=vec('DOT_PRODUCT',rev,tuple(unit((.04,.62,-.70))),-730,-497)
        q=grad(gloss,[(0,'0a0200'),(.22,'2d0f03'),(.48,'aa5e25'),(.67,'491503'),(.77,'943e0a'),(.86,'ffe695'),(.93,'fff0ae'),(.96,'ba4714'),(1,'fffad9')],-452,-527)
        c=blend('ADD',c,q,.69,235,225)
        c=blend('ADD',c,'753021',.7,436,148)
    elif key in ('Line','Eye','Light','Spark','Neon','Lip'):
        if key in ('Lip','Neon'):
            d=grad(dot,[(0,'dd8bc3'),(.55,'ffffff')],-800,130)
            c=blend('MULTIPLY',c,d,.4,-430,310)
            if key=='Neon':
                q=grad(vdot,[(0,'ff80df'),(.7,'20081d'),(1,'000000')],-800,-170)
                c=blend('ADD',c,q,.33,10,250)
    else:
        d=grad(dot,[(0,'d6b5d4'),(.15,'c5addc'),(.58,'fae5f5'),(1,'ffffff')],-800,145)
        c=blend('MULTIPLY',c,d,.56 if key in ('Plume','Gold') else .75,-440,310)
        rev=vec('REFLECT',inc,normal,-1040,-440)
        if key in ('Silk','Hair','Luster'):
            split=node('SeparateXYZ',-1090,-1080);setin(split.inputs[0],rev)
            lateral=node('Math',-889,-1130);lateral.operation='ABSOLUTE';setin(lateral.inputs[0],split.outputs[1])
            merge=node('CombineXYZ',-681,-1150)
            for i in range(3): setin(merge.inputs[i],lateral.outputs[0] if i==1 else split.outputs[i])
            rev=merge.outputs[0]
        gloss=vec('DOT_PRODUCT',rev,tuple(unit((-.2,.44,-.76))),-830,-455,'Studio silk box')
        bands=key in ('Gold','Gem','Plume')
        stops=[(0,'100714'),(.42,'211022'),(.69,'402746'),(.76,'ffe7d7'),(.83,'70475f'),(.94,'412532'),(1,'fff9e1')] if bands else [(0,'090111'),(.14,'12061a'),(.62,'2b192e'),(.88,'6f526f'),(.964,'fee5ff'),(1,'fffefa')]
        q=grad(gloss,stops,-590,-480)
        k={'Silk':.44,'Lining':.018,'Hair':.19,'Luster':.045,'Gold':.64,'Plume':.34,'Gem':.06}[key]
        c=blend('ADD',c,q,k,0,305)
        if key in ('Silk','Hair'):
            streak=vec('DOT_PRODUCT',rev,tuple(unit((-.61,.68,.48))),-436,-776)
            glint=grad(streak,[(0,'060207'),(.40,'190b28'),(.61,'632e66'),(.76,'733e69'),(.86,'a578ab'),(.965,'fcdcf9'),(1,'ffeaff')],-182,-800)
            c=blend('ADD',c,glint,.51 if key=='Silk' else .22,64,-42)
        rim=grad(vdot,[(0,'f9e6ff'),(.12,'ac639a'),(.35,'261028'),(.55,'000000')],-515,-170)
        c=blend('ADD',c,rim,.13 if key in ('Luster','Gem') else (.64 if key in ('Silk','Hair') else .43),250,305)
    if key=='Gem': c=blend('MULTIPLY',c,'f1bfff',1.,543,35)
    if key in ('Skin','Silk','Hair','Luster','Gold'):
        k=grad(vdot,[(0,'743f56'),(.046,'794157'),(.148,'ffffff')],10,-120,'Ink · tangent')
        c=blend('MULTIPLY',c,k,.56 if key=='Skin' else .36,510,235)
    s=node('Emission',825,115)
    setin(s.inputs[0],c);setin(s.inputs[1],1.31 if key=='Light' else 2.3 if key=='Spark' else 1.0)
    setin(out.inputs[0],s.outputs[0])
    return mat

objects=[]
bones={}
def bone(name,p,q,par=None,up=None):
    bones[name]=(V(p),V(q),par,up)
    return name
class Mesh:
    def __init__(self,name,folder,mat='Skin',weight='Head'):
        self.name=name;self.folder=folder;self.mat=mat;self.weight=weight
        self.points=[];self.colors=[];self.weights=[];self.faces=[];self.mats=[];self.smooth=[]
        self.shapes={}
    def __len__(self): return len(self.points)
    def add(self,p,c,w=None):
        i=len(self)
        self.points.append(V(p));self.colors.append(col(c));self.weights.append(w or self.weight)
        return i
    def morph(self,i,name,p):
        self.shapes.setdefault(name,{})[i]=V(p)
    def face(self,f,m=None,sm=True):
        self.faces.append(tuple(f));self.mats.append(m or self.mat);self.smooth.append(sm)
    def join(self,r,s,m=None,loop=True,flip=False,sm=True):
        assert len(r)==len(s)
        n=len(r)
        for i in range(n-int(not loop)):
            j=(i+1)%n;f=(r[i],r[j],s[j],s[i])
            self.face(f[::-1] if flip else f,m,sm)
    def seal(self,r,m=None,flip=False,sm=True):
        self.face(r[::-1] if flip else r,m,sm)
    def create(self,fix=False):
        if not self.faces: return
        me=bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(p*.001) for p in self.points],[],self.faces)
        if fix:
            bm=bmesh.new();bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
            bm.to_mesh(me);bm.free()
        me.update()
        ob=link(bpy.data.objects.new(self.name,me),self.folder)
        mats=list(dict.fromkeys(self.mats))
        for key in mats: me.materials.append(make_material(key))
        me.polygons.foreach_set('material_index',np.array([mats.index(m) for m in self.mats],dtype=np.int32))
        me.polygons.foreach_set('use_smooth',np.asarray(self.smooth,dtype=bool))
        layer=me.color_attributes.new(name='Opal',type='FLOAT_COLOR',domain='POINT')
        a=np.ones((len(self.points),4),'f');a[:,:3]=self.colors
        layer.data.foreach_set('color',a.ravel())
        me.color_attributes.active_color=layer
        if self.weight!='Set':
            group={}
            for i,w in enumerate(self.weights):
                g=wt(w)
                pairs=sorted([(k,v) for k,v in g.items() if v>1e-5],key=lambda p:-p[1])[:4]
                tot=sum(v for _,v in pairs)
                for name,value in pairs:
                    group.setdefault(name,{}).setdefault(round(value/tot,6),[]).append(i)
            for name,rows in group.items():
                vg=ob.vertex_groups.new(name=name)
                for value,idx in rows.items(): vg.add(idx,value,'REPLACE')
            objects.append(ob)
        if self.shapes:
            ob.shape_key_add(name='Basis')
            a=np.array(self.points,dtype='f')*.001
            for name,ids in self.shapes.items():
                key=ob.shape_key_add(name=name,from_mix=False)
                key.value=0.
                b=a.copy()
                b[list(ids.keys())]=np.asarray(list(ids.values()),dtype='f')*.001
                key.data.foreach_set('co',b.ravel())
        return ob

def tube(mesh,points,radius,color,w=None,m=None,sides=6,up=Y,cap=True,loop=False,oval=1.,facets=False):
    p=list(map(V,points));n=len(p);old=None;prev=None
    for i,q in enumerate(p):
        t=i/(n-int(not loop))
        d=unit(p[(i+1)%n if loop else min(i+1,n-1)]-p[i-1 if i or loop else 0])
        x=perp(d,prev if prev is not None else up);y=d.cross(x);prev=x
        rr=max(.009,on(radius,t));co=on(color,t);bone=on(w,t)
        row=[mesh.add(q+rr*(x*cos(a*TAU)+y*(sin(a*TAU)*oval)),co,bone) for a in sample(sides,True)]
        if old: mesh.join(old,row,m,sm=not facets)
        else:
            first=row
            if cap and not loop: mesh.seal(row,m,True)
        old=row
    if loop: mesh.join(old,first,m,sm=not facets)
    elif cap: mesh.seal(old,m)
def strand(mesh,points,r,c,w=None,m=None,n=18,sides=5,profile=.55,**kw):
    tube(mesh,path(points,n),lambda t:r*max(.018,sin(pi*t)**profile),c,w,m,sides,**kw)
def bead(mesh,p,r,c,w=None,m=None,n=10,k=6,axes=None,facets=False):
    center=V(p);ex,ey,ez=axes or (X,Y,Z)
    a,b,h=(r,r,r) if isinstance(r,(int,float)) else r
    old=None
    for i in range(k+1):
        u=(i/k-.5)*(pi-.03)
        row=[]
        for t in sample(n,True):
            q=center+(a*cos(TAU*t)*ex+b*sin(TAU*t)*ey)*cos(u)+ez*(h*sin(u))
            row.append(mesh.add(q,on(c,i/k),w))
        if old: mesh.join(old,row,m,sm=not facets)
        else: mesh.seal(row,m,True)
        old=row
    mesh.seal(old,m)
def build_rig(hands):
    arm=link(bpy.data.objects.new('Opal Dawn   /   Pose',bpy.data.armatures.new('Dawn • controls')),'00   /   Performance')
    arm.show_in_front=False;arm.data.display_type='STICK'
    switch(arm,'EDIT')
    eb=arm.data.edit_bones
    for name,(h,t,parent,up) in bones.items():
        b=eb.new(name);b.head=h*.001;b.tail=t*.001
        if up is not None: b.align_roll(V(up))
    for name,(h,t,parent,_) in bones.items():
        if parent: eb[name].parent=eb[parent]
    switch(arm,'OBJECT')
    for s,side in SIDES:
        arm['hand_shape_'+side]=0.0
        hands.add_helpers(arm,side,'Hand.'+side,'Forearm.'+side)
    groups={}
    for b in arm.data.bones:
        name=b.name
        group='01   Frame'
        if name.startswith(('Wing','Quill')): group='05   Wings'
        if name.startswith(('Pony','Braid','Curl','Fringe','Ribbon')): group='04   Hair and bows'
        if name.startswith(('Thumb','Index','Middle','Ring','Little')): group='02   Fingers'
        if name.startswith(('Skirt','Train','Charm','Tie','Drop')): group='06   Silk and jewels'
        if name.startswith(('Eye','Lid','Jaw')): group='03   Face'
        if name.startswith(('ArmTurn','WristHalf','ElbowHalf')): group='09   Follow joints'
        if group not in groups: groups[group]=arm.data.collections.new(group)
        groups[group].assign(b)
        b.color.palette={'01':'THEME04','02':'THEME09','03':'THEME03','04':'THEME06','05':'THEME02','06':'THEME05','09':'THEME13'}[group[:2]]
        if group[:2]=='09': groups[group].is_visible=False
    for ob in objects:
        missing={g.name for g in ob.vertex_groups if not arm.data.bones.get(g.name)}
        assert not missing,(ob.name,missing)
        ob.parent=arm
        mod=ob.modifiers.new('Pose • Dawn','ARMATURE');mod.object=arm
    return arm
