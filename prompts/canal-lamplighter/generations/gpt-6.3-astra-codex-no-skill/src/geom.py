import bpy, os,sys,math,random
from math import pi,sin,cos,sqrt,atan2,acos,radians,exp
from mathutils import Vector as V, Matrix,Quaternion
from collections import defaultdict
random.seed(5)
bpy.ops.wm.read_factory_settings(use_empty=True)
C=bpy.context
sc=C.scene
sc.render.fps=24
sc.frame_start=1
sc.frame_end=25
sc.render.engine='CYCLES'
sc.cycles.samples=5
sc.cycles.max_bounces=2
sc.cycles.use_denoising=True
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.render.image_settings.file_format='PNG'
sc.world=bpy.data.worlds.new('Pearl studio')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.82,.82,.83,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=1.
sc.render.resolution_percentage=100
S=.00231
def world(p):return V((p[0],p[1],793-p[2]))*S
def clamp(a,lo=0,hi=1):return max(lo,min(a,hi))
def sstep(t):
    t=clamp(t);return (3-2*t)*t*t
def hexlin(h):
    if type(h)!=str:return h
    return tuple(((int(h[k:k+2],16)/255+.055)/1.055)**2.4 for k in [0,2,4])
def mul(co,f):
    return tuple(max(0,min(1,k*f)) for k in hexlin(co))
def mix(a,b,t):return tuple(k+(l-k)*t for k,l in zip(hexlin(a),hexlin(b)))
def blend(a,b,t):
    t=clamp(t);return a if t<=0 else b if t>=1 else {a:1-t,b:t}
def weigh(keys,h):
    if h<keys[0][0]:return keys[0][1]
    for (v,a),(u,b) in zip(keys,keys[1:]):
        if h<=u:
            if a==b:return a
            return blend(a,b,(h-v)/(u-v))
    return keys[-1][1]
white='ffffff';ink='281519';gold='f7bf5d';goldlt='ffda83';brass='aa6d32';wood='784737'
skin='ffd7bb';peach='f6b795';skind='b86952';nail='f9b6a1'
navy='383b5c';navyd='21213a';navyl='44486b';seam='161526';wine='84342b';red='ba4c41';redlt='db6653'
trouser='49404c';boot='714536';hide='4b2920';copper='be5e42'
tex=bpy.data.images.load(os.path.join(os.getcwd(),'checks/paint.png'));tex.name='Vesper • Handpaint 2K';tex.pack()
def make_mat(name,glow=False,unlit=False):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.use_backface_culling=True
    nt=m.node_tree;n=nt.nodes;l=nt.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');out.location=(470,0)
    im=n.new('ShaderNodeTexImage');im.image=tex;im.location=(-660,160)
    vc=n.new('ShaderNodeVertexColor');vc.layer_name='Tint';vc.location=(-620,-210)
    mx=n.new('ShaderNodeMixRGB');mx.blend_type='MULTIPLY';mx.location=(-280,40);mx.inputs[0].default_value=1
    l.new(im.outputs[0],mx.inputs[1]);l.new(vc.outputs[0],mx.inputs[2])
    if unlit:
        l.new(mx.outputs[0],out.inputs[0])
    else:
        sh=n.new('ShaderNodeBsdfPrincipled');sh.location=(0,50)
        sh.inputs['Roughness'].default_value=.92;sh.inputs['Specular IOR Level'].default_value=.055
        l.new(mx.outputs[0],sh.inputs['Base Color'])
        sh.inputs['Emission Strength'].default_value=.34 if glow else 0.
        if glow:l.new(im.outputs[0],sh.inputs['Emission Color'])
        l.new(sh.outputs[0],out.inputs[0])
    return m
mat=make_mat('01 • Gouache');lightmat=make_mat('02 • Hearth',True)
def uv(x,y):return x/2048,1-y/2048
def panel(i,u,v):return uv(10+1004*u,1030+i*141+5+v*128)
blank=uv(490,2035)
def lockuv(j,u,v):return uv(1024+j%4*256+5+246*u,1024*(j//4)+6+1012*v)
def portrait(p):
    return uv(512+3.4*3.57*p[0],500+3.4*3.57*(p[2]-99.85))
groups={}
class Geo:
    def __init__(self,name,material):
        self.name=name;self.material=material;self.pts=[];self.uvs=[];self.colors=[];self.faces=[];self.weights=[]
    def point(self,p,c,w,uv=blank):
        self.pts.append(world(p));self.colors.append((*hexlin(c),1));self.uvs.append(uv)
        if callable(w):w=w(V(p))
        self.weights.append(w if type(w)==dict else {w:1.})
        return len(self.pts)-1
    def face(self,idx,out=None,flip=False):
        # supplied outward vector in drawing coordinates
        if out is not None:
            a,b,c=(self.pts[i] for i in idx[:3]);n=(b-a).cross(c-a)
            flip=n.dot(V((out[0],out[1],-out[2])))<0
        self.faces.append(tuple(reversed(idx)) if flip else tuple(idx))
    def make(self):
        if not self.pts:return
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.pts,[],self.faces)
        mesh.update()
        obj=bpy.data.objects.new(self.name,mesh)
        C.collection.objects.link(obj)
        mesh.materials.append(self.material)
        UV=mesh.uv_layers.new(name='Paint')
        UV.data.foreach_set('uv',[v for p in mesh.loops for v in self.uvs[p.vertex_index]])
        if self.name.startswith("04"):
            # seam at the wearer's right underarm
            for poly in mesh.polygons:
                U=[self.uvs[i][0] for i in poly.vertices]
                if max(U)-min(U)>.25:
                    for li in poly.loop_indices:
                        if UV.data[li].uv.x<.05:UV.data[li].uv.x=668/2048
        colors=mesh.color_attributes.new(name='Tint',type='BYTE_COLOR',domain='POINT')
        colors.data.foreach_set('color',[v for q in self.colors for v in q])
        mesh.color_attributes.active_color=colors
        mesh.polygons.foreach_set('use_smooth',[True]*len(mesh.polygons))
        bybone=defaultdict(lambda:defaultdict(list))
        for i,wp in enumerate(self.weights):
            if len(wp)>4 or abs(sum(wp.values())-1)>.001:raise ValueError(wp)
            for k,v in wp.items():
                if v>.00001:bybone[k][round(v,6)].append(i)
        for k,vs in bybone.items():
            g=obj.vertex_groups.new(name=k)
            for value,ix in vs.items():g.add(ix,value,'REPLACE')
        self.obj=obj
        print(self.name,len(mesh.vertices),'v',sum(len(f)-2 for f in self.faces),'tris')
        return obj
def group(name,m=mat):
    global G
    if name not in groups:groups[name]=Geo(name,m)
    G=groups[name]
def spline(rows,steps=2):
    if steps==1:return rows
    out=[]
    for i in range(len(rows)-1):
        a,b,c,d=[rows[int(clamp(x,0,len(rows)-1))] for x in [i-1,i,i+1,i+2]]
        for j in range(steps):
            t=j/steps
            out.append(tuple(y+.5*t*(z-x+t*(2*x-5*y+4*z-r+t*(3*(y-z)+r-x))) for x,y,z,r in zip(a,b,c,d)))
    return out+[rows[-1]]
def bridge(A,B,rev=False,closed=True):
    for j in range(len(A) if closed else len(A)-1):
        k=(j+1)%len(A)
        G.face([A[j],A[k],B[k],B[j]],flip=not rev)
def cap(R,bottom=False):
    G.face(R,flip=bottom)
def tube(rows,col,w,n=10,steps=1,axis=(1,0,0),style=None,caps=True,shade=.23,twist=None,callback=None,stretch=None):
    rows=[tuple(q)+(q[-1],) if len(q)==4 else tuple(q) for q in rows]
    rows=spline(rows,steps)
    cen=[V(r[:3]) for r in rows];A=None;R=None;last=None;outer=[]
    for i,(p,r) in enumerate(zip(cen,rows)):
        u=i/(len(rows)-1);D=(cen[min(i+1,len(cen)-1)]-cen[max(i-1,0)]).normalized()
        if axis is None or axis=='auto':
            if A is None:A=min([V((1,0,0)),V((0,1,0)),V((0,0,1))],key=lambda x:abs(D.dot(x)))
        else:A=V(axis(u) if callable(axis) else axis)
        A=(A-D*A.dot(D)).normalized()
        if A.length<.01:A=D.orthogonal().normalized()
        if last is not None and A.dot(last)<0:A=-A
        last=A;B=D.cross(A)
        a=max(r[3],.012);b=max(r[4],.012)
        prev=R;R=[]
        for j in range(n):
            t=2*pi*j/n
            if twist:t+=twist(u)
            offset=A*(a*sin(t))-B*(b*cos(t))
            po=p+offset
            color=col(u,t,po) if callable(col) else col
            texuv=blank
            if type(style)==int:texuv=panel(style,u,(1-cos(t))*.5)
            if callable(style):texuv=style(u,t,po)
            if callback:po=callback(po,u,t)
            f=(.60+.40*cos(t-.42)) if style is None else 1
            color=mul(color,1-shade*(1-f))
            R.append(G.point(po,color,w,texuv))
        if prev:bridge(prev,R)
        elif caps:cap(R)
        outer.append(R)
    if caps:cap(R,True)
    return outer
def ball(p,rad,col,w,n=10,m=6,axis=(1,0,0),up=(0,0,1),shade=.25):
    a,b,d=rad if type(rad) in (tuple,list) else (rad,rad,rad)
    return tube([(*tuple(V(p)+V(up)*(-d*cos(t))),a*sin(t),b*sin(t)) for t in [.13+(pi-.26)*i/(m-1) for i in range(m)]],col,w,n,1,axis,shade=shade)
def stroke(points,r,col,w,n=5,steps=1):
    return tube([(*p,r) if len(p)==3 else p for p in points],col,w,n,steps,'auto',shade=.12)
def bandpath(pts,r,col,w,n=6,steps=2):
    pts=[tuple(q) for q in pts]
    rr=spline([pts[-1]]+pts+pts[:2],steps)[steps:-steps]
    return stroke(rr,r,col,w,n)
def stack(rows,col,w,n=20,steps=1,style=None,fun=None,caps=True,powr=1,shade=.32,phase=0):
    # rings are height, x, y, width radius, depth radius
    rows=spline(rows,steps);R=None;output=[]
    for i,r in enumerate(rows):
        h,x,y,a,b=r[:5];u=i/(len(rows)-1)
        prev=R;R=[]
        for j in range(n):
            t=(j+phase)*2*pi/n
            def pw(v):return math.copysign(abs(v)**powr,v)
            p=V((x+a*pw(sin(t)),y-b*pw(cos(t)),h))
            if fun:p=V(fun(p,u,t,r))
            color=col(u,t,p) if callable(col) else col
            texuv=panel(style,j/n,u) if type(style)==int else style(u,t,p) if callable(style) else blank
            fac=1-shade*(.51-.36*cos(t-.45)-.14*cos(3*t+.4))
            R.append(G.point(p,mul(color,fac),w,texuv))
        if prev:bridge(prev,R)
        elif caps:cap(R)
        output.append(R)
    if caps:cap(R,True)
    return output
def sheet(rows,co,w,reverse=False,style=None):
    # rows of xyz
    last=None;result=[]
    for i,row in enumerate(rows):
        R=[];u=i/(len(rows)-1)
        for j,p in enumerate(row):
            t=j/(len(row)-1);c=co(u,t,p) if callable(co) else co
            R.append(G.point(p,c,w,style(u,t,p) if style else blank))
        if last:bridge(last,R,reverse,False)
        result.append(R);last=R
    return result
def mirror(start):
    startp,startf=start
    for i in range(startp,len(G.pts)):
        p=G.pts[i].copy();p.x=-p.x
        G.pts.append(p);G.colors.append(G.colors[i]);G.uvs.append(G.uvs[i])
        G.weights.append({k.replace('.L','.R'):v for k,v in G.weights[i].items()})
    offset=(len(G.pts)-startp)//2
    for face in G.faces[startf:]:G.face([i+offset for i in face],flip=True)
def mark():return len(G.pts),len(G.faces)
def piece(points,col,w,rev=False):
    G.face([G.point(p,col,w) for p in points],flip=rev)
def linept(a,b,t):return V(a).lerp(V(b),t)
def findrow(rows,h):
    if h<=rows[0][0]:return rows[0]
    for a,b in zip(rows,rows[1:]):
        if a[0]<=h<=b[0]:return [x+(y-x)*((h-a[0])/(b[0]-a[0])) for x,y in zip(a,b)]
    return rows[-1]
