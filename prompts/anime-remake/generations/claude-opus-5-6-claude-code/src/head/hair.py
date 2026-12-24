"""hair.py - locks, bone chains, goggles. pose(rig,'awake',a) lifts all chains like flames (a 0..1)."""
import bpy,math,json,random
import numpy as np
from mathutils import Vector,Quaternion,Matrix
CEN=np.array([0,-.050,1.668])
def D(az,el):
    a,e=math.radians(az),math.radians(el);return np.array([math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)])
def slerp(a,b,u):
    w=math.acos(np.clip(a@b,-1,1));return (math.sin((1-u)*w)*a+math.sin(u*w)*b)/math.sin(w) if w>1e-4 else a
# name, root(az,el), tip(az,el), distance of the tip from the scalp, belly, width, sideways bow, chain bones, awake tip (az,el,distance)
G='front';F='fringe';T='top';B='back';N='nape';S='small'
LOCKS=[
 (F,(-6,54),(-12,-1),.030,.040,.030,-6,2,(-20,72,.13)),
 (F,(-34,50),(-58,2),.032,.036,.040,-10,2,(-66,68,.14)),
 (F,(28,54),(44,14),.046,.042,.034,12,2,(40,74,.14)),
 (F,(58,46),(94,0),.036,.024,.038,8,2,(92,56,.11)),
 (F,(-58,46),(-96,-3),.036,.024,.040,-8,2,(-94,54,.11)),
 (G,(3,26),(10,2),.012,.011,.026,7,2,(20,-2,.052)),
 (G,(-9,26),(-19,-1),.014,.012,.036,-7,2,(-32,26,.070)),
 (G,(-25,25),(-41,-7),.014,.012,.042,-7,2,(-52,-6,.056)),
 (G,(18,26),(31,3),.014,.012,.036,7,2,(40,6,.054)),
 (G,(34,24),(53,-4),.014,.012,.040,7,2,(62,28,.070)),
 (G,(-43,23),(-63,-16),.014,.010,.038,-5,2,(-78,18,.070)),
 (G,(51,22),(70,-12),.014,.010,.036,5,2,(84,-8,.056)),
 (F,(76,30),(68,-44),.008,.008,.020,6,2,(84,-20,.02)),
 (F,(-76,30),(-68,-46),.008,.008,.020,-6,2,(-84,-20,.02)),
 (T,(9,53),(150,79),.092,.030,.050,8,3,(174,84,.16)),
 (T,(-10,53),(-164,76),.084,.030,.048,-8,3,(-170,82,.17)),
 (T,(24,50),(124,72),.088,.026,.050,10,3,(120,78,.15)),
 (T,(-26,50),(-126,69),.092,.026,.052,-10,3,(-120,76,.16)),
 (T,(46,46),(114,55),.078,.024,.052,10,3,(112,62,.13)),
 (T,(-46,46),(-114,52),.082,.024,.052,-10,3,(-112,60,.14)),
 (T,(90,82),(150,56),.118,.028,.058,6,3,(150,66,.16)),
 (T,(-90,82),(-154,52),.122,.028,.058,-6,3,(-150,64,.16)),
 (T,(180,86),(180,48),.126,.030,.064,0,3,(178,66,.17)),
 (T,(18,70),(146,74),.098,.022,.044,12,3,(90,88,.18)),
 (T,(-13,72),(-160,76),.086,.022,.036,-12,3,(-120,87,.18)),
 (T,(66,50),(116,30),.066,.018,.048,8,3,(108,44,.12)),
 (T,(-66,50),(-116,27),.068,.018,.048,-8,3,(-108,42,.12)),
 (T,(60,68),(140,42),.080,.024,.050,8,3,(134,60,.14)),
 (T,(-60,68),(-142,39),.084,.024,.050,-8,3,(-134,58,.15)),
 (T,(96,62),(134,24),.074,.020,.046,8,3,(130,42,.12)),
 (T,(-96,62),(-135,21),.076,.020,.046,-8,3,(-130,40,.12)),
 (B,(180,72),(176,16),.092,.026,.058,6,3,(178,46,.15)),
 (B,(140,64),(152,14),.084,.024,.054,8,3,(148,36,.13)),
 (B,(-140,64),(-154,10),.088,.024,.054,-8,3,(-150,34,.13)),
 (B,(108,54),(130,8),.070,.020,.048,8,3,(122,24,.11)),
 (B,(-108,54),(-130,5),.072,.020,.048,-8,3,(-122,22,.11)),
 (B,(180,46),(-176,-12),.066,.020,.052,4,3,(180,16,.10)),
 (B,(152,40),(158,-20),.054,.018,.046,4,3,(158,6,.08)),
 (B,(-152,40),(-160,-22),.054,.018,.046,-4,3,(-158,4,.08)),
 (B,(88,32),(106,-12),.034,.014,.040,5,3,(108,2,.06)),
 (B,(-88,32),(-106,-14),.034,.014,.040,-5,3,(-108,0,.06)),
 (N,(180,2),(178,-50),.014,.010,.040,3,0,None),(N,(156,4),(158,-50),.014,.010,.038,3,0,None),(N,(-156,4),(-160,-51),.014,.010,.038,-3,0,None),
 (N,(134,6),(134,-46),.012,.010,.034,3,0,None),(N,(-134,6),(-136,-47),.012,.010,.034,-3,0,None),(N,(114,10),(116,-40),.010,.008,.028,2,0,None),(N,(-114,10),(-116,-41),.010,.008,.028,-2,0,None),
]
def small():
    r=random.Random(7);O=[]
    for i,(g,a,b,l,be,w,bow,ch,aw) in enumerate(LOCKS):
        if g==N or abs(a[0])==76: continue
        s=1 if r.random()<.5 else -1
        O.append((S,(a[0]+s*7,a[1]-3),(b[0]+s*r.uniform(9,17),b[1]+r.uniform(-7,7)),l+r.uniform(-.012,.014),be+.003,w*r.uniform(.34,.5),bow+s*r.uniform(4,12)*(.4 if g==G else 1),i,None))
    return O
SEG,RING=22,8
def make(k):
    COL,rig,mesh,attr,SUB,BV,H,awake=[k[x] for x in('COL','rig','mesh','attr','SUB','BV','H','awake')]
    import look;from look import NT,lin,PAL
    # distance of the scalp from the centre
    from mathutils.bvhtree import BVHTree
    def skull(d):
        h=BV[''].ray_cast(Vector(CEN+d*.4),Vector(-d))[0];r=np.linalg.norm(np.array(h)-CEN) if h else .1
        return min(r,.122)                                   # ears and neck do not count
    def path(L,u,aw=None):
        g,a,b,lift,belly,w,bow,ch,_=L
        if aw: b,lift=(aw[0],aw[1]),aw[2]
        A,Bq=D(*a),D(*b);ax=np.cross(A,Bq);ax/=np.linalg.norm(ax)+1e-9;O=[]
        for t in np.atleast_1d(u):
            d=slerp(A,Bq,t**.92);q=math.radians(bow)*math.sin(math.pi*t);d=d+ax*q;d/=np.linalg.norm(d)
            s=(1-t)**2*0+2*t*(1-t)*belly*1.5+t**2*lift if lift>belly else belly*math.sin(math.pi*min(t*1.15,1))**.8*(1-t)+lift*t
            O.append(CEN+d*(skull(d)-.002+s))
        return np.array(O)
    V=[];Q=[];band=[];tipu=[];grp=[];lw=[];mat=[];WT=[];chains={};dyn={};n0=0
    ALL=LOCKS+small();spine={}
    for li,L in enumerate(ALL):
        g,a,b,lift,belly,w,bow,ch,aw=L;u=np.linspace(0,1,SEG);C=path(L,u)
        for _ in range(4): C[1:-1]=(C[:-2]+2*C[1:-1]+C[2:])/4
        T_=np.gradient(C,axis=0);T_/=np.linalg.norm(T_,axis=1)[:,None]
        out=C-CEN;out/=np.linalg.norm(out,axis=1)[:,None]
        ax=np.cross(D(*a),D(*b));ax/=np.linalg.norm(ax);W=np.cross(T_,out);q=np.linalg.norm(W,axis=1);W/=q[:,None]+1e-9
        W*=np.sign((W@-ax)[:,None]+1e-9);k_=np.clip((q-.25)/.4,0,1)[:,None];W=W*k_-ax*(1-k_);W-=T_*(W*T_).sum(1)[:,None];W/=np.linalg.norm(W,axis=1)[:,None]
        # keep the width direction steady near the tip
        for i in range(1,SEG):
            if W[i]@W[i-1]<0: W[i]*=-1
            W[i]=W[i]*.5+W[i-1]*.5;W[i]/=np.linalg.norm(W[i])
        U=np.cross(W,T_);U*=np.sign((U*out).sum(1))[:,None]
        pr=np.clip(u/.30,0,1)**.55*(.45+.55*1) ;pr=np.minimum(.42+.58*np.clip(u/.34,0,1)**.8,1)*np.clip((1-u)/.66,.004,1)**.78
        th={F:.27,G:.27,S:.42}.get(g,.33)
        ub={F:.30,G:.34,T:.36,B:.34,N:.2,S:.33}[g]
        base=len(V)
        for i in range(SEG):
            for r in range(RING):
                t=2*math.pi*r/RING;x,y=math.cos(t),math.sin(t);y=(abs(y)**1.15)*(1 if y>0 else -.45)
                V.append(C[i]+W[i]*x*w/2*pr[i]+U[i]*(y*w*th*pr[i]-.10*w*x*x*pr[i]))
                q=u[i]-(ub+.085*(1-abs(x))-.02);band.append(np.clip(1-abs(q)/.080,0,1)*(y>-.05)*(g!=N));tipu.append(u[i]);lw.append((1.15 if g!=S else .8)*min(1,max(.04,(1-u[i])*4)))
                WT.append((li,u[i]));grp.append(g)
        for i in range(SEG-1):
            for r in range(RING): Q.append((base+i*RING+r,base+(i+1)*RING+r,base+(i+1)*RING+(r+1)%RING,base+i*RING+(r+1)%RING));mat.append(1 if g==N else 0)
        spine[li]=C
        if g not in(N,S):
            J=np.linspace(.10,1,ch+1);chains[li]=(J,np.array([[np.interp(t,u,C[:,c]) for c in range(3)] for t in J]))
            if aw:
                CA=path(L,u,aw);chains[li]+=(np.array([[np.interp(t,u,CA[:,c]) for c in range(3)] for t in J]),)
    # chains
    bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT');eb=rig.data.edit_bones;name={}
    for n,(li,c) in enumerate(chains.items()):
        par=eb['head']
        for j in range(len(c[0])-1):
            e=eb.new(f'dyn_hair_{n:02d}_{j}');e.head,e.tail=Vector(c[1][j]),Vector(c[1][j+1]);e.parent=par;e.use_connect=False;par=e
        name[li]=n
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones: pb.rotation_mode='QUATERNION'
    # colours
    def col(lit,awk):
        def fn(t):
            a=t.n('ShaderNodeAttribute',attribute_name='tipu').outputs['Fac'];aw=t.n('ShaderNodeGroup',node_tree=awake()).outputs[0]
            c=lin(lit[1]);r=t.step(a,.16,.16);c=t.mix(r,lin(lit[0]),c);c=t.mix(t.step(a,.80,.22),c,lin(lit[2]))
            m=t.m('MULTIPLY',aw,t.step(a,.50,.42));return t.mix(m,c,lin(awk))
        return fn
    def glow(t,c,fac):
        aw=t.n('ShaderNodeGroup',node_tree=awake()).outputs[0];a=t.n('ShaderNodeAttribute',attribute_name='tipu').outputs['Fac']
        return t.mix(t.m('MULTIPLY',aw,t.m('MULTIPLY',t.step(a,.62,.38),.75)),c,lin('#c9ffe9'))
    HAIR=look.toon('HAIR',col(('#36b9ac','#55dcbf','#86f0d2'),'#a8ffe4'),col(('#187485','#1f8f97','#2ba6a6'),'#58d8cc'),col(('#124e69','#155a74','#1b6a80'),'#2aa3a8'),edge=.10,rim_w=.34,band='#dcfff2',tex=glow,cast_bias=.004)
    DARK=look.toon('HAIR_DARK',col(('#1f8391','#238f98','#2a9ba0'),'#7ceed8'),col(('#12546c','#145d75','#17677d'),'#2f9fa6'),col(('#0d3a55','#0e405a','#114a62'),'#1b6f83'),edge=.10,rim_w=.30,cast_bias=.004)
    ob=mesh('HAIR',V,Q,[HAIR,DARK],bone=None)
    ob.data.polygons.foreach_set('material_index',mat)
    attr(ob,'band',band);attr(ob,'tipu',tipu);attr(ob,'lw',lw)
    vg={b.name:ob.vertex_groups.new(name=b.name) for b in rig.data.bones if b.name=='head' or b.name.startswith('dyn_hair')}
    for vi,(li,u) in enumerate(WT):
        o=li;L=ALL[li]
        if L[0]==S: o=L[7]
        if o not in chains: vg['head'].add([vi],1,'REPLACE');continue
        J=chains[o][0];n=name[o];m=len(J)-1;x=(u-J[0])/(J[1]-J[0])    # position in bones
        w={}
        for j in range(-1,m):
            # tent around the middle of each bone
            d=x-(j+.5);v=max(0,1-abs(d))
            if j==-1 and d<0: v=1
            if j==m-1 and d>0: v=1
            if v>0: w['head' if j<0 else f'dyn_hair_{n:02d}_{j}']=v
        s=sum(w.values())
        for b,v in w.items(): vg[b].add([vi],v/s,'REPLACE')
    md=ob.modifiers.new('rig','ARMATURE');md.object=rig;ob.parent=rig
    sm=ob.modifiers.new('sub','SUBSURF');sm.levels=sm.render_levels=1
    look.outline(ob,2.4,blur=0,face=1)
    # scalp under the locks
    S0=SUB[''];face=k['face'];pts=np.array([v.co for v in face.data.vertices]);d=pts-CEN;r=np.linalg.norm(d,axis=1);d/=r[:,None]
    az=np.degrees(np.arctan2(d[:,0],-d[:,1]));el=np.degrees(np.arcsin(d[:,2]))
    line=np.interp(np.abs(az),[0,30,55,72,84,100,125,180],[17,17,14,6,-1,-5,-38,-48])
    ok=(el>line)&(r<.13);fs=[tuple(p.vertices) for p in face.data.polygons if all(ok[i] for i in p.vertices)]
    used=sorted({i for q in fs for i in q});bk={i:n for n,i in enumerate(used)}
    print('CAP',len(used),len(fs));cap=mesh('SCALP',pts[used]+d[used]*.0050,[[bk[i] for i in q] for q in fs],DARK);attr(cap,'tipu',np.full(len(used),.3));sm=cap.modifiers.new('sub','SUBSURF');sm.levels=sm.render_levels=1
    dyn={}
    for li,n in name.items():
        g=LOCKS[li][0];dyn[f'hair_{n:02d}']=dict(kind=g,stiffness={F:.55,G:.75,T:.62,B:.50}[g],damping={F:.35,G:.45,T:.30,B:.28}[g],gravity={F:.25,G:.20,T:.10,B:.22}[g],radius=.012)
    rig['dyn']=json.dumps(dyn)
    aw={}
    for li,c in chains.items():
        if len(c)<3: continue
        n=name[li];acc=Matrix.Identity(3)
        for j in range(len(c[0])-1):
            bn=f'dyn_hair_{n:02d}_{j}';b=rig.data.bones[bn];rest=b.matrix_local.to_3x3()
            want=Vector(c[2][j+1]-c[2][j]).normalized();now=(acc@rest).col[1].normalized();R=now.rotation_difference(want).to_matrix()
            world=R@acc@rest;loc=(acc@rest).inverted()@world;q=loc.to_quaternion();aw[bn]=[round(x,5) for x in q];acc=R@acc
    rig['hair_awake']=json.dumps(aw)
    goggles(k,skull)
def pose(rig,state='awake',a=1.,frame=None):
    for b,q in json.loads(rig['hair_awake']).items():
        pb=rig.pose.bones[b];pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion().slerp(Quaternion(q),a if state=='awake' else 0)
        if frame is not None: pb.keyframe_insert('rotation_quaternion',frame=frame)
def goggles(k,skull):
    import look;from look import NT,lin,PAL
    mesh,attr=k['mesh'],k['attr']
    BR=look.toon('BRASS',PAL['brass'],PAL['brass_s'],PAL['brass_d'],spec='#fff3c8',spec_pow=.93,normal='',rim_w=.35)
    LE=look.toon('STRAP',PAL['leather'],PAL['leather_s'],PAL['leather_d'],normal='')
    def glass(t):
        uv=t.n('ShaderNodeUVMap',uv_map='UVMap');s=t.n('ShaderNodeSeparateXYZ');t.l(uv.outputs[0],s.inputs[0]);x,y=s.outputs[0],s.outputs[1]
        c=t.mix(t.step(y,.55,.30),lin('#ffb02e'),lin('#8a2f1c'));c=t.mix(t.step(y,.18,.02),lin('#ffd766'),c)
        d=t.m('ADD',x,t.m('MULTIPLY',y,.75));a=t.m('MULTIPLY',t.step(d,.62,.01),t.m('SUBTRACT',1.,t.step(d,.84,.01)));b=t.m('MULTIPLY',t.step(d,.90,.01),t.m('SUBTRACT',1.,t.step(d,.96,.01)))
        return t.mix(t.m('MULTIPLY',t.m('ADD',a,b),.85),c,lin('#fff6d8'))
    GL=look.flat('GOGGLE_GLASS',glass)
    for side,sg in(('l',1),('r',-1)):
        d=D(sg*19.5,33);c=CEN+d*(skull(d)+.011);n=D(sg*15,22);x=np.cross([0,0,1],n);x/=np.linalg.norm(x);z=np.cross(n,x)
        prof=[(.0265,-.010),(.0265,.001),(.0250,.0050),(.0225,.0058),(.0205,.0040),(.0200,-.001)];V=[];m=36
        for i in range(m):
            t=2*math.pi*i/m
            for r,h in prof: V.append(c+(x*math.cos(t)+z*math.sin(t)*.92)*r+n*h)
        p=len(prof);ob=mesh('GOGGLE_FRAME_'+side,V,[(i*p+j,((i+1)%m)*p+j,((i+1)%m)*p+j+1,i*p+j+1) for i in range(m) for j in range(p-1)],BR);look.outline(ob,1.9)
        V=[c+n*.0035];uv=[(.5,.5)]
        for q in(.5,1):
            for i in range(m): t=2*math.pi*i/m;V.append(c+(x*math.cos(t)+z*math.sin(t)*.92)*.0208*q+n*(.0035-.003*q*q));uv.append((.5+.5*q*math.cos(t),.5+.5*q*math.sin(t)))
        Q=[(0,1+i,1+(i+1)%m) for i in range(m)]+[(1+i,1+m+i,1+m+(i+1)%m,1+(i+1)%m) for i in range(m)]
        mesh('GOGGLE_GLASS_'+side,V,Q,GL,uv=uv)
    V=[];m=72
    for i in range(m):
        a=360*i/m;e=lambda s:21+12*math.cos(math.radians(a))+s;d0,d1=D(a,e(-4.4)),D(a,e(4.4));o=.0085
        for dd,oo in((d0,o-.002),(d0,o+.0012),(d1,o+.0012),(d1,o-.002)): V.append(CEN+dd*(skull(dd)+oo))
    ob=mesh('GOGGLE_STRAP',V,[(i*4+j,i*4+(j+1)%4,((i+1)%m)*4+(j+1)%4,((i+1)%m)*4+j) for i in range(m) for j in range(4)],LE);look.outline(ob,1.8)
