"""build.py - makes the head: face, eyes, lashes, brows, drawn lines, teeth, goggles, hair. Saves tmp/head/head.blend"""
import bpy,sys,os,math,time
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','src')]
import look,mh,numpy as np
from look import NT,lin,PAL
from face import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT='/root/work/anime/tmp/head/'
t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
COL=bpy.data.collections.new('HEAD');bpy.context.scene.collection.children.link(COL)
P,sc=mh.points(mh.HERO,1.76);F0=mh._obj()['faces']
raw=np.load(H+'/raw.npz')
f=Drawn(P,F0,raw['wh'],raw['wn'],np.load(H+'/tg.npz'));KEYS=f.keys()
rig=mh.skeleton('hero_rig',P,bpy.context.scene.collection)
INK='#2a1430'
# ---------- materials ----------
def image(n,data=True):
    im=bpy.data.images.load(os.path.join(H,n));im.pack()
    if data: im.colorspace_settings.name='Non-Color'
    return im
def awake():
    """one number for everything that changes when he awakens: hair tips, iris. Node AWAKE in group HEAD_STATE"""
    g=bpy.data.node_groups.get('HEAD_STATE')
    if not g:
        g=bpy.data.node_groups.new('HEAD_STATE','ShaderNodeTree');g.interface.new_socket('awake',in_out='OUTPUT',socket_type='NodeSocketFloat')
        v=g.nodes.new('ShaderNodeValue');v.name='AWAKE';v.outputs[0].default_value=0;o=g.nodes.new('NodeGroupOutput');g.links.new(v.outputs[0],o.inputs[0])
    return g
I1,I2,I3=image('tx_skin.png'),image('tx_marks.png'),image('tx_iris.png',False)
def skin_tex(t,c,fac):
    uv=t.n('ShaderNodeUVMap',uv_map='front');fr=t.n('ShaderNodeAttribute',attribute_name='frontw').outputs['Fac']
    a=t.n('ShaderNodeTexImage',image=I1,extension='CLIP');b=t.n('ShaderNodeTexImage',image=I2,extension='CLIP')
    t.l(uv.outputs[0],a.inputs[0]);t.l(uv.outputs[0],b.inputs[0])
    A=t.n('ShaderNodeSeparateColor');B=t.n('ShaderNodeSeparateColor');t.l(a.outputs[0],A.inputs[0]);t.l(b.outputs[0],B.inputs[0])
    m=lambda s,k:t.m('MULTIPLY',t.m('MULTIPLY',s,fr),k)
    c=t.mix(m(A.outputs[1],.75),c,lin('#ff5a4a'),'SOFT_LIGHT')
    # soft-edged shadow of hair, goggles, nose and chin while the sun is behind him
    ge=t.n('ShaderNodeNewGeometry');rc=t.n('ShaderNodeRaycast');t.l(t.v('ADD',ge.outputs['Position'],t.v('SCALE',ge.outputs['Normal'],s=.007)),rc.inputs['Position']);rc.inputs['Direction'].default_value=(-.10,-.30,.95);rc.inputs['Length'].default_value=.055
    c=t.mix(t.m('MULTIPLY',rc.outputs['Is Hit'],t.m('SUBTRACT',1.,fac)),c,lin('#82404c'))
    js=t.n('ShaderNodeAttribute',attribute_name='jawsd').outputs['Fac'];ns=t.n('ShaderNodeAttribute',attribute_name='necksd').outputs['Fac']
    c=t.mix(t.m('MULTIPLY',t.step(js,.0008,.0006),t.step(ns,0.,.0006)),c,t.mix(fac,lin('#7d3d4c'),lin('#a85c4c')))
    c=t.mix(m(A.outputs[0],1.),c,t.mix(1.,c,lin('#c98a92'),'MULTIPLY'))
    c=t.mix(m(B.outputs[0],1.),c,t.mix(fac,lin('#24182f'),lin('#3a2438')))
    c=t.mix(m(B.outputs[1],1.),c,t.mix(fac,lin('#d58a78'),lin('#ffd9bd')))
    c=t.mix(m(B.outputs[2],.55),c,t.mix(fac,lin('#c9806a'),lin('#ffe0bd')))
    c=t.mix(m(A.outputs[2],.9),c,lin('#4a1c2c'))
    return t.mix(ge.outputs['Backfacing'],c,lin('#5a1226'))
SKIN=look.toon('SKIN_HEAD',PAL['skin'],PAL['skin_s'],None,tex=skin_tex,edge=.06,soft=.007,ao=1.,deep_edge=-.90,cast=True,cast_bias=.006,rim_w=.30)
MOUTH=look.flat('MOUTH_IN','#5a1226')
def mk(n,c): return look.flat(n,c)
LINE=mk('FACE_LINE',INK);LASH=mk('LASH','#1e1028');LIPL=mk('LIP_LINE','#5a2030');CREASE=mk('CREASE','#6a2c3c')
BROW=look.toon('BROW','#1d6f7c','#12465a','#0c2c42',rim=0,cast=False,bounce=0)
WHITE=look.toon('EYE_WHITE','#fff6ee','#e4d4e4',None,rim=0,cast=False,bounce=0,normal='')
TEETH=look.toon('TEETH','#fffaf0','#e9dcea',None,rim=0,cast=False,bounce=0,normal='')
TONGUE=look.flat('TONGUE','#b8404e')
SPARK=look.flat('EYE_LIGHT','#fffdf6',1.15)
def iris_mat():
    m=bpy.data.materials.new('IRIS');m.use_nodes=True;m.node_tree.nodes.clear();t=NT(m.node_tree)
    im=t.n('ShaderNodeTexImage',image=I3);uv=t.n('ShaderNodeUVMap',uv_map='UVMap');t.l(uv.outputs[0],im.inputs[0])
    aw=t.n('ShaderNodeGroup',node_tree=awake()).outputs[0]
    L=t.n('ShaderNodeGroup',node_tree=look.lights())
    c=t.mix(.35,im.outputs[0],t.mix(1.,im.outputs[0],L.outputs['shade_tint'],'MULTIPLY'))
    c=t.mix(t.m('MULTIPLY',aw,.5),c,lin('#ffe58a'),'SCREEN')
    e=t.n('ShaderNodeEmission');t.l(c,e.inputs[0]);t.put(e.inputs[1],t.m('ADD',1.,t.m('MULTIPLY',aw,.6)));o=t.n('ShaderNodeOutputMaterial');t.l(e.outputs[0],o.inputs[0]);return m
IRISM=iris_mat()
def mult(n,c):
    m=bpy.data.materials.new(n);m.use_nodes=True;m.node_tree.nodes.clear();t=NT(m.node_tree);b=t.n('ShaderNodeBsdfTransparent');b.inputs[0].default_value=lin(c);o=t.n('ShaderNodeOutputMaterial');t.l(b.outputs[0],o.inputs[0]);return m
LIDSH=mult('LID_SHADE','#9c86bd')

# ---------- helpers ----------
def mesh(name,V,Fs,mats,bone='head',smooth=True,uv=None):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(int(i) for i in q) for q in Fs])
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    ob=bpy.data.objects.new(name,me);COL.objects.link(ob)
    if uv is not None:
        l=me.uv_layers.new(name='UVMap')
        for lp in me.loops: l.data[lp.index].uv=uv[lp.vertex_index]
    if bone:
        ob.vertex_groups.new(name=bone).add(range(len(V)),1.,'REPLACE');md=ob.modifiers.new('rig','ARMATURE');md.object=rig;ob.parent=rig
    return ob
def attr(ob,n,v,vec=False):
    a=ob.data.attributes.new(n,'FLOAT_VECTOR' if vec else 'FLOAT','POINT');a.data.foreach_set('vector' if vec else 'value',np.asarray(v,dtype=np.float32).ravel())
def addkey(ob,n,V):
    if not ob.data.shape_keys: ob.shape_key_add(name='Basis',from_mix=False)
    k=ob.shape_key_add(name=n,from_mix=False);k.data.foreach_set('co',np.asarray(V,dtype=np.float32).ravel());k.slider_min,k.slider_max=-1,1.5
    if n in DRV:
        fc=k.driver_add('value');d=fc.driver;d.type='AVERAGE';v=d.variables.new();v.targets[0].id_type='KEY';v.targets[0].id=face.data.shape_keys;v.targets[0].data_path=f'key_blocks["{n}"].value'
DRV=set()
# ---------- face mesh ----------
ids=f.keep;back={int(i):k for k,i in enumerate(ids)}
FS=[[back[i] for i in q] for q in F0 if all(i in back for i in q)]
face=mesh('FACE',f.rest[ids],FS,[SKIN,MOUTH],bone=None)
ins=f.inside
for p,q in zip(face.data.polygons,[q for q in F0 if all(i in back for i in q)]):
    if sum(i in ins for i in q)>=2: p.material_index=1
mh.weights(face,rig,index=ids)
a=face.data.attributes.new('mh_index','INT','POINT');a.data.foreach_set('value',ids.astype(np.int32))
X=f.rest[ids]
attr(face,'frontw',bump((-X[:,1]-.085)/.02))
l=face.data.uv_layers.new(name='front')
for lp in face.data.loops:
    v=X[lp.vertex_index];l.data[lp.index].uv=((v[0]+.1)/.2,(v[2]-1.50)/.2)
sub=face.modifiers.new('sub','SUBSURF');sub.levels=sub.render_levels=2;sub.uv_smooth='SMOOTH_ALL'
face.modifiers.move(1,0) if face.modifiers[0].type!='ARMATURE' else None
for n,D in KEYS.items():
    addkey(face,n,X+D[ids])
DRV=set(KEYS)
print('face',len(ids),'%.0fs'%(time.time()-t0))
X0_=X
def evald(key=None,v=1.):
    kb=face.data.shape_keys.key_blocks
    for k in kb: k.value=0
    if key: kb[key].value=v
    dg=bpy.context.evaluated_depsgraph_get();e=face.evaluated_get(dg);m=e.to_mesh();n=len(m.vertices);co=np.empty(n*3);m.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    if evald.f is None: evald.f=[tuple(p.vertices) for p in m.polygons if p.material_index==0]
    e.to_mesh_clear();return co
evald.f=None
SUB={'':evald()}
for n in KEYS: SUB[n]=SUB[''] if n.startswith('look') else evald(n)
evald();BV={n:BVHTree.FromPolygons([tuple(v) for v in S],evald.f) for n,S in SUB.items() if not n.startswith('look')}
for n in KEYS:
    if n.startswith('look'): BV[n]=BV['']
print('subdivided',len(SUB['']),'%.0fs'%(time.time()-t0))
loc=lambda i:back[int(i)]
def drape(key,XZ,off,limit=.0):
    """put points of the front view on the skin (or on the eye where the lids are open), `off` metres in front"""
    B=BV[key];O=[]
    for x,z in XZ:
        h=B.ray_cast(Vector((x,-.30,z)),Vector((0,1,0)))[0];e=eye_y(abs(x),z)-.0014
        y=min(h.y,e) if h is not None and h.y<-.05 else e
        O.append((x,y-off,z))
    return np.array(O)
def ribbon(A,B,mid=None):
    n=len(A);V=np.r_[A,B];return V,[(i,i+1,n+i+1,n+i) for i in range(n-1)]
def withkeys(name,fn,mat,keys=None,**kw):
    V,Q=fn('');ob=mesh(name,V,Q,mat,**kw)
    for n in KEYS:
        W=fn(n)[0]
        if np.abs(W-V).max()>2e-5: addkey(ob,n,W)
    return ob
def normals2(P):
    T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;return np.stack([-T[:,1],T[:,0]],1)
SIDES=(('l',1),('r',-1))
def lidcurve(key,side,which,u):
    R=f.ringL if side=='l' else f.ringR;L=f.up if which=='up' else f.lo
    q=SUB[key][[loc(R[1][k]) for k in L]];return crv(q[:,[0,2]],u)
def lash(side,sg):
    def fn(key):
        u=np.linspace(0,1,34);c=lidcurve(key,side,'up',u);c[:,0]*=sg
        N=normals2(c);N*=np.sign(N[:,1:2]+1e-9) if 0 else 1
        w=.0011+.0040*bump(u/.60)**1.1;lowr=.0005+.0006*u
        A=c-N*lowr[:,None];B=c+N*w[:,None]
        # flick beyond the outer corner
        e=c[-1];d=np.array([.0072,.0040]);k=np.linspace(0,1,9)[1:,None]
        top0,bot0=B[-1],A[-1];tip=e+d
        A=np.r_[A,bot0*(1-k)+tip*k+np.array([.0,-.0009])*np.sin(np.pi*k)];B=np.r_[B,top0*(1-k)+tip*k+np.array([0,-.0003])*np.sin(np.pi*k)]
        n=len(A);M=(A+B)/2;XZ=np.r_[A,M,B]*[sg,1];V=drape(key,XZ,.0009)
        Q=[(r*n+i,r*n+i+1,(r+1)*n+i+1,(r+1)*n+i) for r in range(2) for i in range(n-1)]
        return V,Q
    return fn
def lower(side,sg):
    def fn(key):
        u=np.linspace(.18,1,26);c=lidcurve(key,side,'lo',u);c[:,0]*=sg;N=normals2(c);v=(u-.18)/.82
        w=.0013*v**1.3+.00012
        A=c-N*w[:,None];B=c+N*.0002;V=drape(key,np.r_[A,B]*[sg,1],.0008);return ribbon(V[:26],V[26:])
    return fn
def crease(side,sg):
    def fn(key):
        u=np.linspace(.10,.93,24);c=lidcurve(key,side,'up',u);c[:,0]*=sg;N=normals2(c);v=np.linspace(0,1,24)
        o=.0032+.0030*np.sin(np.pi*v)**.8;w=.00045*np.sin(np.pi*v)**.6
        V=drape(key,np.r_[c+N*(o-w)[:,None],c+N*(o+w)[:,None]]*[sg,1],.0006);return ribbon(V[:24],V[24:])
    return fn
def lidshade(side,sg):
    def fn(key):
        u=np.linspace(0,1,24);c=lidcurve(key,side,'up',u);lo=lidcurve(key,side,'lo',u);c[:,0]*=sg;lo[:,0]*=sg
        d=np.minimum(.0056*np.sin(np.pi*np.clip(u*.9+.06,0,1))**.5,np.maximum(np.interp(c[:,0],lo[:,0],c[:,1]-np.interp(c[:,0],lo[:,0],lo[:,1])),0)*.8)
        A=c+[0,.004];B=c-np.stack([0*d,d],1);XZ=np.r_[A,B];V=np.stack([XZ[:,0]*sg,eye_y(XZ[:,0],XZ[:,1])-.00075,XZ[:,1]],1);return ribbon(V[:24],V[24:])
    return fn
LOOK={'look_l':(.0058,0),'look_r':(-.0058,0),'look_u':(0,.0048),'look_d':(0,-.0046)}
def disc(cx,cz,a,b,sg,off,move=1.,seg=48,rings=7,rot=0.):
    g=[(0,0)]+[(r/rings*math.cos(t),r/rings*math.sin(t)) for r in range(1,rings+1) for t in np.arange(seg)*2*math.pi/seg];g=np.array(g)
    Q=[(0,1+i,1+(i+1)%seg) for i in range(seg)]+[(1+(r-1)*seg+i,1+r*seg+i,1+r*seg+(i+1)%seg,1+(r-1)*seg+(i+1)%seg) for r in range(1,rings) for i in range(seg)]
    c,s=math.cos(rot),math.sin(rot);G=np.stack([g[:,0]*a*c-g[:,1]*b*s,g[:,0]*a*s+g[:,1]*b*c],1)
    def fn(key):
        d=np.array(LOOK.get(key,(0,0)))*move;x=cx+d[0]+G[:,0];z=cz+d[1]+G[:,1]
        return np.stack([x,eye_y(np.abs(x),z)-off,z],1),Q
    return fn,(g+1)/2
EYES=[]
for side,sg in SIDES:
    # white: the opening and a margin behind the lids
    c=np.r_[crv(UP,np.linspace(0,1,20)),crv(LO,np.linspace(1,0,20))[1:-1]];m=c.mean(0);o=c-m;o*=1+.0042/np.linalg.norm(o,axis=1)[:,None]
    V=[m]+[m+p*k for k in (.33,.66,1.) for p in o];V=np.array(V);n=len(o)
    Q=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+r*n+i,1+(r+1)*n+i,1+(r+1)*n+(i+1)%n,1+r*n+(i+1)%n) for r in range(2) for i in range(n)]
    mesh('EYE_WHITE_'+side,np.stack([V[:,0]*sg,eye_y(V[:,0],V[:,1]),V[:,1]],1),Q,WHITE)
    x,z,a,b=IRIS;fn,uv=disc(x*sg,z,a,b,sg,.0004);withkeys('IRIS_'+side,fn,IRISM,uv=uv)
    withkeys('LID_SHADE_'+side,lidshade(side,sg),LIDSH)
    fn,_=disc(x*sg-.0036,z+.0038,.0030,.0040,sg,.0010,.3,28,2,.25);withkeys('EYE_LIGHT_A_'+side,fn,SPARK)
    fn,_=disc(x*sg+.0046,z-.0056,.0016,.0016,sg,.0010,.3,16,1);withkeys('EYE_LIGHT_B_'+side,fn,SPARK)
    withkeys('LASH_UP_'+side,lash(side,sg),LASH);withkeys('LASH_LOW_'+side,lower(side,sg),LASH);withkeys('CREASE_'+side,crease(side,sg),CREASE)
# ---------- strokes bound to the skin ----------
def bound(XZ,off):
    """points of the front view fixed to the skin: returns key -> places"""
    S=SUB[''];B=BV[''];rec=[]
    for x,z in XZ:
        h,nn,i,d=B.ray_cast(Vector((x,-.3,z)),Vector((0,1,0)));q=list(evald.f[i])
        T=S[q];A=np.array([T[:,0],T[:,2],np.ones(len(q))]);w=np.linalg.lstsq(A,np.array([x,z,1]),rcond=None)[0];rec.append((q,w))
    def at(key):
        s=SUB[key];O=[]
        for q,w in rec: O.append(w@s[q])
        O=np.array(O);O[:,1]-=off;return O
    return at
def brow(sg):
    top=crv([(.0098,1.6580),(.0120,1.6632),(.0225,1.6678),(.0360,1.6722),(.0485,1.6744),(.0555,1.6714),(.0635,1.6640)],np.linspace(0,1,30))
    bot=crv([(.0098,1.6580),(.0118,1.6558),(.0225,1.6594),(.0350,1.6644),(.0470,1.6682),(.0545,1.6676),(.0635,1.6640)],np.linspace(0,1,30))
    at=bound(np.r_[top,(top+bot)/2,bot]*[sg,1],.0011)
    return lambda key:(at(key),[(r*30+i,r*30+i+1,(r+1)*30+i+1,(r+1)*30+i) for r in range(2) for i in range(29)])
for side,sg in SIDES: withkeys('BROW_'+side,brow(sg),BROW)
def lipline(which):
    L=f.lip;n=len(L);X0=f.rest
    order=sorted(range(n),key=lambda k:X0[L[k]][0]);hi=[L[k] for k in range(n) if k<=n//4 or k>=n-n//4];lo=[L[k] for k in range(n) if n//4<=k<=n-n//4]
    a=min(L,key=lambda i:X0[i][0]);b=max(L,key=lambda i:X0[i][0])
    s=[i for i in (hi if which=='up' else lo) if i not in(a,b)];s=[a]+sorted(s,key=lambda i:X0[i][0])+[b]
    def fn(key):
        q=SUB[key][[loc(i) for i in s]];u=np.linspace(0,1,40);xz=crv(q[:,[0,2]],u);y=np.interp(u,np.linspace(0,1,len(q)),q[:,1]);N=normals2(xz)
        w=(.00075 if which=='up' else .00035)*(np.sin(np.pi*u)**.45*(1-.35*np.exp(-((u-.5)/.07)**2)) if which=='up' else np.sin(np.pi*u)**.6)+.00004
        A=xz+N*w[:,None];B=xz-N*w[:,None];V=np.r_[np.stack([A[:,0],y-.0008,A[:,1]],1),np.stack([B[:,0],y-.0008,B[:,1]],1)];return ribbon(V[:40],V[40:])
    return fn
withkeys('LIP_UP',lipline('up'),LIPL);withkeys('LIP_LOW',lipline('lo'),LIPL)
# ---------- teeth and tongue ----------
lowmid=[loc(i) for i in (493,7242,487)];LOWK={n:(S[lowmid].mean(0)-SUB[''][lowmid].mean(0)) for n,S in SUB.items()}
TK={'grit':.12,'snarl':.4}
def teeth(z0,z1,k):
    u=np.linspace(-1,1,21);x=u*.0200;y=-.1562+.0095*u**2+(.0012 if k else 0);yb=y+.0005
    ta=np.clip((1-np.abs(u))/.16,0,1)**.6;V=np.r_[np.stack([x,y,0*x+z0],1),np.stack([x*.97,yb,z0+(z1-z0)*ta],1)]
    # open mouth: only the upper part of the lower row stays, a little further back, so the chin covers it
    low=np.r_[np.ones(21),1-ta][:,None]*[0,.0030,.0082]+V*[-.24,0,0]
    return lambda key:(V+low*{'shout':1,'jaw':1,'pant':1}.get(key,0)*bool(k)+k*TK.get(key,1.)*LOWK[key]+(0,.0035*bool(k and key in('shout','jaw','pant')),.0030*bool(k and key=='shout')-.0050*bool(k and key in('pant','jaw'))),ribbon(V[:21],V[21:])[1])
withkeys('TEETH_UP',teeth(1.5835,1.5733,0.),TEETH);withkeys('TEETH_LOW',teeth(1.5590,1.5729,.90),TEETH)
bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=10);tg=bpy.context.object;TV=np.array([v.co for v in tg.data.vertices])*[.0135,.020,.0050]+[0,-.130,1.5650];TF=[tuple(p.vertices) for p in tg.data.polygons];bpy.data.objects.remove(tg)
withkeys('TONGUE',lambda key:(TV+LOWK[key]*.85,TF),TONGUE)
bg=[(x*.027,-.104+y*.028,1.5668+z*.018) for x,y,z in ((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)) for e in np.linspace(-1.5,1.5,9) for a in np.linspace(0,2*math.pi,24,endpoint=False))];bg=np.array(bg)
bw=np.clip((1.5742-bg[:,2])/.02,0,1)[:,None]
withkeys('MOUTH_BAG',lambda key:(bg+bw*LOWK[key]*1.02,[(r*24+i,r*24+(i+1)%24,(r+1)*24+(i+1)%24,(r+1)*24+i) for r in range(8) for i in range(24)]),MOUTH)
# jaw: signed distances for two clean shadow edges (under the jaw line; the end of the neck shadow)
Y,Z_=X0_[:,1],X0_[:,2];J=np.interp(Y,[-.165,-.150,-.120,-.092,-.066,-.050,-.040],[1.5385,1.5388,1.5440,1.5545,1.5690,1.5900,1.6040])
attr(face,'jawsd',np.where(Y<-.036,J-Z_,-.02));ax_=np.abs(X0_[:,0])
attr(face,'necksd',Z_-(1.4990+.10*np.maximum(ax_-.02,0)+.012*np.sin(X0_[:,0]*90))+0*Y)
def ease(V,n,it=6):
    # calm the small steps between the faces of the skin
    V=V.reshape(-1,n,3).copy()
    for _ in range(it): V[:,1:-1]=(V[:,:-2]+2*V[:,1:-1]+V[:,2:])/4
    return V.reshape(-1,3)
def sidebound(YZ,off,sg):
    S=SUB[''];B=BV[''];rec=[]
    for y,z in YZ:
        h,nn,i,d=B.ray_cast(Vector((sg*.3,y,z)),Vector((-sg,0,0)));q=list(evald.f[i]);T=S[q];A=np.array([T[:,1],T[:,2],np.ones(len(q))]);w=np.linalg.lstsq(A,np.array([y,z,1]),rcond=None)[0];rec.append((q,w,np.array(nn)*(1 if nn.x*sg>0 else -1)))
    return lambda key:np.array([w@SUB[key][q]+n*off for q,w,n in rec])
def jawline(sg):
    c=crv([(-.0480,1.5930),(-.0560,1.5800),(-.0680,1.5675),(-.0900,1.5570),(-.1130,1.5480)],np.linspace(0,1,40));N=normals2(c);u=np.linspace(0,1,40);w=(.0007*np.sin(np.pi*u)**.6)[:,None]
    at=sidebound(np.r_[c+N*w,c-N*w],.0014,sg)
    def fn(key): v=ease(at(key),40);return ribbon(v[:40],v[40:])
    return fn
for side,sg in SIDES: withkeys('JAW_LINE_'+side,jawline(sg),CREASE)
def chinline():
    c=crv([(-.0062,1.5622),(0,1.5608),(.0066,1.5620)],np.linspace(0,1,24));N=normals2(c);w=(.00055*np.sin(np.pi*np.linspace(0,1,24))**.7)[:,None];at=bound(np.r_[c+N*w,c-N*w],.0008);return lambda key:ribbon(at(key)[:24],at(key)[24:])
withkeys('LINE_UNDER_LIP',chinline(),LIPL)
def neckline(sg):
    c=crv([(.0430,1.5400),(.0360,1.5180),(.0240,1.4940),(.0130,1.4740)],np.linspace(0,1,30));N=normals2(c);u=np.linspace(0,1,30);w=(.0019*np.sin(np.pi*u)**.8*(1-.5*u))[:,None];at=bound(np.r_[c+N*w,c-N*w]*[sg,1],.0018)
    def fn(key): v=ease(at(key),30);return ribbon(v[:30],v[30:])
    return fn
NECKSH=mult('NECK_SHADE','#c69ca8')
for side,sg in SIDES: withkeys('NECK_SHADE_'+side,neckline(sg),NECKSH)
# strokes that lie on the neck and jaw move with the skin below them
from mathutils.kdtree import KDTree
kd=KDTree(len(ids));[kd.insert(Vector(p),i) for i,p in enumerate(X0_)];kd.balance();gn=[g.name for g in face.vertex_groups]
for o_ in [o for o in COL.objects if o.name.startswith(('NECK_SHADE','JAW_LINE'))]:
    o_.vertex_groups.clear()
    for v in o_.data.vertices:
        ac={};hits=kd.find_n(v.co,4);tot=sum(1/(h[2]+1e-4) for h in hits)
        for _,i,d_ in hits:
            for g in face.data.vertices[i].groups: ac[gn[g.group]]=ac.get(gn[g.group],0)+g.weight/(d_+1e-4)/tot
        for n_,w_ in ac.items(): (o_.vertex_groups.get(n_) or o_.vertex_groups.new(name=n_)).add([v.index],w_,'REPLACE')
# line weight: thin in the face, none on lids, lips and at the cut of the neck
X=f.rest[ids];lw=np.ones(len(ids))
fr=bump((-X[:,1]-.10)/.03);lw=1.1-.35*fr
for R in (f.ringL,f.ringR):
    for r in range(5):
        for i in R[r]: lw[back[i]]=min(lw[back[i]],[0,0,0,.15,.3][r])
near=np.linalg.norm(X[:,None]-f.rest[f.lip][None],axis=2).min(1);lw*=bump((near-.0045)/.008)
for i in ins:
    if i in back: lw[back[i]]=0
attr(face,'lw',np.maximum(lw,.03))
nb=np.ones(len(ids));ear=(np.abs(X[:,0])>.070)&(X[:,1]>-.075)&(X[:,1]<-.01)&(X[:,2]<1.68)&(X[:,2]>1.58);nb[ear]=.25
attr(face,'nb',nb)
# the cheek keeps one clean tone: a little more light there, so no loose spot of shade
attr(face,'occ',-.17*bump(1.25*(1-np.sqrt(((np.abs(X[:,0])-.041)/.026)**2+((X[:,2]-1.617)/.020)**2)))*(X[:,1]<-.08))
look.outline(face,2.7,blur=1,face=26)
print('parts %.0fs'%(time.time()-t0))
awake().use_fake_user=True
np.savez(OUT+'base.npz',co=SUB[''],fa=np.array(evald.f))
bpy.ops.wm.save_as_mainfile(filepath=OUT+'face.blend',compress=True)
print('face saved %.0fs'%(time.time()-t0))
