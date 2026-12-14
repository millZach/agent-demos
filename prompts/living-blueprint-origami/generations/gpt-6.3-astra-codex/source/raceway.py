"""Aurora GP. Extend the workshop stage on the same 60 Hz exposure clock."""
import bpy,sys,random,math
from mathutils import Vector as V, Quaternion
from math import pi,tau,sin,cos,sqrt,atan2,radians
from pathlib import Path
from collections import defaultdict
import numpy as np
from racecourse import travel,pose,at,steer,road,tangent,station,smooth,TEAMS,FINISH,hermite,race_time

s=bpy.context.scene
base=Path(__file__).resolve().parent
fps=s.render.fps
def F(t):return round(t*fps)+1
start=F(25)
end=F(40)
RNG=random.Random(327689)
R=RNG.uniform
def collection(name):
    global col
    col=bpy.data.collections.new(name)
    s.collection.children.link(col)
def link(name,data=None,parent=None,loc=(0,0,0)):
    ob=bpy.data.objects.new(name,data);col.objects.link(ob)
    if parent:ob.parent=parent
    ob.location=loc
    return ob
def curves(ob):
    owner=ob.id_data
    if not owner.animation_data or not owner.animation_data.action:return []
    return owner.animation_data.action.layers[0].strips[0].channelbag(owner.animation_data.action_slot).fcurves
def keys(ob,path,vals,kind='LINEAR'):
    for f,v in vals:
        setattr(ob,path,v);ob.keyframe_insert(data_path=path,frame=f)
    path=ob.path_from_id(path)
    for fc in curves(ob):
        if fc.data_path!=path:continue
        for p in fc.keyframe_points:
            if p.co[0]>=vals[0][0]:p.interpolation=kind
def visible(ob,f=start,last=None):
    if ob.type in ('CAMERA','EMPTY'):return
    vals=[(f-1,True),(f,False)]
    if last:vals.extend([(last-1,False),(last,True)])
    keys(ob,'hide_render',vals,'CONSTANT')
def surface(name,vs,faces,m,uv=None,when=start):
    me=bpy.data.meshes.new(name)
    me.from_pydata(vs,[],faces)
    me.materials.append(m)
    if uv is not None:
        layer=me.uv_layers.new(name='Race')
        layer.data.foreach_set('uv',np.asarray(uv,'f').flatten())
    ob=link(name,me)
    visible(ob,when)
    return ob
def feed(n,k,x):
    if isinstance(x,bpy.types.NodeSocket):n.id_data.links.new(x,n.inputs[k])
    else:n.inputs[k].default_value=x
    return n
def graph(m):
    global nt
    nt=m.node_tree
def node(name,*args,**vals):
    n=nt.nodes.new('ShaderNode'+name)
    for k,v in vals.items():setattr(n,k,v)
    for k,v in enumerate(args):
        if v is not None:feed(n,k,v)
    return n
def calc(op,a,b=0):return node('Math',a,b,operation=op).outputs[0]
def add(a,b):return calc('ADD',a,b)
def mul(a,b):return calc('MULTIPLY',a,b)
def sub(a,b):return calc('SUBTRACT',a,b)
def ab(a):return calc('ABSOLUTE',a)
def clamp(a,b,c):return node('MapRange',a,b,c,0,1,clamp=True).outputs[0]
def vec(a,b):return node('VectorMath',a,b,operation='MULTIPLY').outputs[0]
def mix(f,a,b):return node('MixRGB',f,a,b).outputs[0]
def noise(p,k,d=3,r=.609):
    n=node('TexNoise',p)
    for name,v in [('Scale',k),('Detail',d),('Roughness',r)]:feed(n,name,v)
    return n.outputs[0]
def bump(h,amp,depth):return node('Bump',amp,depth,h).outputs[0]
def cue(name,points):
    k=node('Value',label=name).outputs[0]
    keys(k,'default_value',[(F(t),v) for t,v in points])
    return k
def simple(name,c,met=0,rough=.49,em=0):
    m=bpy.data.materials.new('Circuit   /   '+name)
    m.use_nodes=True;graph(m)
    b=nt.nodes.get('Principled BSDF')
    feed(b,'Base Color',(*c,1));feed(b,'Metallic',met);feed(b,'Roughness',rough)
    if em:feed(b,'Emission Color',(*c,1));feed(b,'Emission Strength',em)
    return m
def image(stem):
    return bpy.data.images.load(str(base/'plates'/(stem+'.png')),check_existing=True)

def bake_car(ride,spindles):
    # Merge chassis parts in chassis coordinates and rims in spindle coordinates.
    # Keep UVs, face slots and the final split normals across creases and bevels.
    deform=[m for o in ride.children_recursive for m in o.modifiers if m.name=='Loaded contact patch']
    for m in deform:m.show_viewport=False
    s.frame_set(start-1);dg=bpy.context.evaluated_depsgraph_get()
    groups=defaultdict(list)
    for o in ride.children_recursive:
        if o.type!='MESH' or o.hide_render:continue
        par=o.parent
        while par!=ride and par not in spindles:par=par.parent
        groups[par,tuple(m.material for m in o.material_slots)].append(o)
    merged=[]
    for (root,mats),parts in groups.items():
        verts=[];faces=[];norm=[];uvs={};slots=[];smooths=[]
        inv=root.matrix_world.inverted()
        for o in parts:
            src=o.evaluated_get(dg)
            me=src.data
            nv,nl,npf=len(me.vertices),len(me.loops),len(me.polygons)
            if not nl:continue
            transform=inv@src.matrix_world
            M=np.asarray(transform,dtype=float)
            def take(seq,prop,k=1,typ=np.float32):
                arr=np.empty(len(seq)*k,dtype=typ);seq.foreach_get(prop,arr)
                return arr.reshape(-1,k) if k!=1 else arr
            ix=take(me.loops,'vertex_index',1,np.int32)+len(verts)
            indices=take(me.polygons,'loop_start',1,np.int32)
            verts.extend((take(me.vertices,'co',3)@M[:3,:3].T+M[:3,3]).tolist())
            faces.extend(ix[i:j].tolist() for i,j in zip(indices,[*indices[1:],nl]))
            slots.extend(take(me.polygons,'material_index',1,np.int32))
            smooths.extend(take(me.polygons,'use_smooth',1,bool))
            for attr in me.uv_layers:
                old=uvs.setdefault(attr.name,[])
                if len(old)<len(norm):old.extend([(0.,0.)]*(len(norm)-len(old)))
                old.extend(take(attr.data,'uv',2).tolist())
            normals=take(me.corner_normals,'vector',3)@np.linalg.inv(M[:3,:3])
            normals/=np.maximum(1.e-12,np.linalg.norm(normals,axis=1))[:,None]
            norm.extend(normals.tolist())
        if not faces:continue
        name='Grid   /   '+mats[0].name.split('   /   ')[-1]
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],faces)
        for m in mats:mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',np.array(slots,np.int32))
        mesh.polygons.foreach_set('use_smooth',np.array(smooths,bool))
        for name,uv in uvs.items():
            uv.extend([(0.,0.)]*(len(norm)-len(uv)))
            mesh.uv_layers.new(name=name).data.foreach_set('uv',np.array(uv,'f').flatten())
        mesh.normals_split_custom_set(norm)
        mesh.update()
        merged.append((mesh,root))
    for m in deform:m.show_viewport=True
    print('Grid assembled',len(merged),sum(len(me.vertices) for me,k in merged),'vertices',flush=True)
    return merged

def repaint(team,root,merged):
    name,num=TEAMS[team]
    paint=[None,(.011,.167,1.04),(.005,.786,.57),(1.36,.309,.004)][team]
    secondary=[None,(.0022,.014,.151),(.002,.082,.072),(.31,.041,.001)][team]
    mats={}
    src=bpy.data.node_groups['02   uTransmuteWave  |  front to rear']
    paper=bpy.data.node_groups['01   Cotton rag  |   intaglio']
    gs={}
    for old in (src,paper):
        g=old.copy();g.name=name+'   /   '+old.name
        for n in g.nodes:
            if n.type=='TEX_COORD' and n.object:n.object=root
        gs[old]=g
    for m in {m for me,k in merged for m in me.materials}:
        tag=m.name.split('   /   ')[-1]
        r=m.copy();r.name=name+'   /   '+tag
        graph(r)
        for n in list(nt.nodes):
            if n.type=='GROUP' and n.node_tree in gs:n.node_tree=gs[n.node_tree]
            if n.type=='TEX_COORD' and n.object:n.object=root
            if tag in ('name','team','number','spec','mark') and n.type=='TEX_IMAGE' and n.image.name.startswith(tag+'.'):
                n.image=image(name+tag)
            if n.type=='BSDF_PRINCIPLED' and tag in ('vermilion','wine'):
                target=paint if tag=='vermilion' else secondary
                rgb=n.inputs['Base Color']
                if rgb.is_linked:
                    old=node('SeparateXYZ',rgb.links[0].from_socket).outputs[0]
                    factor=mul(old,1.75 if tag=='vermilion' else 4.26)
                    feed(n,'Base Color',teamfinish(root,team,target,factor))
                else:feed(n,'Base Color',(*target,1))
        if tag=='rubber':racewear(r,team)
        mats[m]=r
    return mats
def racecars():
    ride=bpy.data.objects['VELA VX-27  |  datum and launch']
    wheels=sorted((o for o in ride.children if 'spindle' in o.name),key=lambda o:o.name)
    merged=bake_car(ride,wheels)
    frames=range(start,end+2)
    allroots=[ride]
    for i,(team,num) in enumerate(TEAMS):
        if i:
            collection('1%d   •   %s  /  %s'%(i,team,num))
            car=link(team+'   /   datum')
            allroots.append(car)
            parts={ride:car}
            for w in wheels:parts[w]=link(team+'   /   '+w.name,None,car,w.location)
            mats=repaint(i,car,merged)
            for me,root in merged:
                o=link(team+'   /   '+me.name,homologate(me,i) if root==ride else me,parts[root])
                for k,m in enumerate(me.materials):
                    o.material_slots[k].link='OBJECT'
                    o.material_slots[k].material=mats[m]
                visible(o,F(26.5333))
        else:car=ride;parts={w:w for w in wheels}
        steps=[(f,pose(i,race_time((f-1)/fps))) for f in frames]
        keys(car,'location',[(f,(x,y,0)) for f,(x,y,k) in steps])
        keys(car,'rotation_euler',[(f,(0,0,k)) for f,(x,y,k) in steps])
        for w in wheels:
            x,y,z=w.location
            spin=w.rotation_euler.y if i==0 else R(-pi,pi)
            prev=at(steps[0][1],x,y);angles=[]
            for f,q in steps:
                pos=at(q,x,y);spin-=math.dist(pos,prev)/.36
                prev=pos
                a=steer(i,race_time((f-1)/fps),y) if x<0 else 0
                angles.append((f,(0,spin,a)))
            keys(parts[w],'rotation_euler',angles)
            if not i and x<0:
                cal=min((c for c in ride.children if 'Stationary caliper' in c.name),key=lambda c:(c.location-w.location).length)
                keys(cal,'rotation_euler',[(f,(0,0,v[2])) for f,v in angles])
        print('Positioned',team,flush=True)
    body=bpy.data.objects['Monocoque / sprung mass']
    keys(body,'rotation_euler',[(f,(.0013*sin(61*t)-.0063*smooth(32,33,t)*(1-smooth(35,35.8,t)),
                                   -.0061*smooth(31.5,31.7,t)*(1-smooth(32.29,32.55,t)),0))
                                for f in frames for t in [race_time((f-1)/fps)]])
    return allroots

def asphalt():
    m=simple('Basalt, rubber and washed grit',(.1,.1,.1))
    b=nt.nodes.get('Principled BSDF')
    p=node('UVMap',uv_map='Race').outputs[0]
    x,y,z=node('SeparateXYZ',p).outputs
    d=ab(y)
    fine=noise(p,164,2,.62)
    grit=noise(p,57,3,.632)
    grind=noise(p,26,2,.66)
    field=noise(vec(p,(.303,1.37,1)),1.24)
    spray=noise(vec(p,(.073,1.,1)),6.73,4,.69)
    stria=noise(vec(p,(.036,1.,1)),43.4,2,.67)
    hot=add(mul(.41,grit),add(mul(.39,fine),mul(.2,grind)))
    tone=clamp(add(mul(.21,field),mul(.79,hot)),.331,.711)
    colr=mix(tone,(.0083,.009,.0106,1),(.135,.142,.151,1))
    # Darker rubber line and long, broken scrape marks through the apex.
    line=add(mul(clamp(x,220,315),4.11),add(mul(clamp(x,315,392),-9.18),mul(clamp(x,392,491),6.87)))
    band=sub(y,line)
    grain=mul(.086,sub(field,.5))
    lane=ab(add(band,grain))
    worn=mul(clamp(lane,3.3,.22),clamp(spray,.139,.73))
    tram=clamp(ab(sub(lane,.954)),.373,.061)
    thin=clamp(ab(sub(ab(add(band,mul(.6,spray))),.921)),.182,.093)
    drag=add(mul(.357,worn),add(mul(mul(tram,clamp(stria,.14,.713)),.271),mul(.125,thin)))
    seam=ab(sub(calc('FRACT',add(mul(y,.218),mul(.0031,grind))),.5))
    drag=add(drag,mul(.427,clamp(seam,.006,.0014)))
    chips=noise(vec(p,(.42,1.,1)),8.94,2,.727)
    stain=add(mul(.451,clamp(chips,.47,.661)),mul(.319,clamp(spray,.471,.711)))
    colr=mix(stain,colr,(.009,.011,.013,1))
    colr=mix(drag,colr,(.003,.004,.0046,1))
    # The braking lane carries deposits from past lockups. Irregular dark
    # rectangles are asphalt repairs with narrow seams cut into the join.
    pock=noise(vec(p,(.112,3.23,1)),9.486,3,.62)
    scrap=noise(vec(p,(.371,1.524,1)),22.639,2,.68)
    chip=clamp(add(mul(.627,pock),mul(.373,scrap)),.553,.761)
    fineband=add(mul(.041,sub(field,.51)),mul(.021,sub(pock,.52)))
    wear=mul(chip,clamp(sub(lane,1.35),4.75,.048))
    def box_stain(x0,y0,dx,dy):
        width=add(ab(sub(y,y0)),fineband)
        limit=ab(sub(x,x0))
        return mul(clamp(limit,dx+.052,dx-.03),clamp(width,dy+.017,dy-.031))
    mark=0.
    for u,v,w,h in [(161,-1.868,5.194,.692),(287,1.41,9.61,1.128),(387,-3.842,4.71,.693),(484,3.271,6.13,.479),(608,-.12,7.11,1.117),(693.67,-2.39,5.923,.638)]:
        mark=add(mark,box_stain(u,v,w,h))
    spot=mul(mark,clamp(grind,.122,.661))
    colr=mix(mul(.39,spot),colr,(.0082,.0091,.011,1))
    colr=mix(mul(.319,wear),colr,(.184,.169,.143,1))
    fleck=clamp(add(mul(.66,grit),mul(.34,scrap)),.584,.731)
    colr=mix(mul(.456,fleck),colr,(.318,.276,.224,1))
    stone=noise(p,32.14,3,.712)
    scatter=clamp(add(mul(.37,fine),mul(.63,stone)),.608,.712)
    pores=clamp(add(mul(.731,grit),mul(.269,stone)),.328,.239)
    colr=mix(mul(.708,pores),colr,(.0017,.0018,.0024,1))
    colr=mix(mul(.563,scatter),colr,(.297,.299,.277,1))
    rubber=0.
    lateral=add(y,add(mul(.181,sub(field,.522)),mul(.026,sub(chips,.551))))
    for a,last,l,r in [(185,268,1.61,3.866),(247,344,4.47,3.39),(65,184,-.541,-1.784),(528,601,-2.67,-1.371),(623,712,.198,-1.329),(646,708,3.372,1.81)]:
        k=clamp(x,a,last)
        centre=add(l,mul(k,r-l))
        band=ab(sub(ab(sub(lateral,centre)),.874))
        fade=mul(clamp(x,a,a+6.71),clamp(x,last,last-17.96))
        rubber=add(rubber,mul(fade,clamp(band,.217,.088)))
    braking=mul(clamp(rubber,0.,1.),add(mul(.52,clamp(pock,.347,.636)),.268))
    colr=mix(braking,colr,(.002,.002,.002,1))
    drag=add(drag,mul(.682,braking))
    shoulder=clamp(d,6.474,6.498)
    shoulder=mul(shoulder,clamp(d,6.66,6.644))
    paint=mix(clamp(hot,.313,.527),(.276,.273,.265,1),(.897,.855,.766,1))
    paint=mix(mul(.521,clamp(grit,.341,.296)),paint,colr)
    feed(b,'Base Color',mix(shoulder,colr,paint))
    feed(b,'Normal',bump(add(hot,mul(.227,sub(scatter,pores))),.925,.0091))
    feed(b,'Roughness',add(.439,add(mul(.428,hot),mul(-.114,drag))))
    return m
def transformation(lane):
    # The two lines from the drafting board etch a larger set of dimensions
    # into a fresh length of oak. Their hot leading edges unfold the circuit.
    m=bpy.data.materials['Quarter-sawn oak   /   tung oil'].copy()
    m.name='Circuit   /   one-to-one'
    graph(m)
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    oak=out.inputs['Surface'].links[0].from_socket
    slab=lane.node_tree
    group=bpy.data.node_groups.new('Racing surface   /   bound aggregate','ShaderNodeTree')
    group.interface.new_socket(name='Road',in_out='OUTPUT',socket_type='NodeSocketShader')
    dest=group.nodes.new('NodeGroupOutput')
    table={}
    for n in slab.nodes:
        if n.type=='OUTPUT_MATERIAL':continue
        v=group.nodes.new(n.bl_idname);table[n]=v
        for attr in ('operation','clamp','uv_map','blend_type'):
            if hasattr(n,attr):setattr(v,attr,getattr(n,attr))
        for j,k in enumerate(n.inputs):
            if hasattr(k,'default_value'):v.inputs[j].default_value=k.default_value
    for l in slab.links:
        j=list(l.from_node.outputs).index(l.from_socket)
        q=list(l.to_node.inputs).index(l.to_socket)
        group.links.new(table[l.from_node].outputs[j],dest.inputs[0] if l.to_node.type=='OUTPUT_MATERIAL' else table[l.to_node].inputs[q])
    asphalt=node('Group',node_tree=group).outputs[0]
    uv=node('UVMap',uv_map='Race').outputs[0]
    x,y,z=node('SeparateXYZ',uv).outputs
    d=ab(y);a=ab(sub(d,.86))
    split=cue('Full scale',[(t,fireline(t)) for t in np.linspace(25,27.5,151)])
    field=noise(vec(uv,(.48,2.61,1)),2.78,4,.65)
    hot=noise(uv,19.49,2)
    net=add(mul(.978,sub(field,.514)),mul(.256,sub(hot,.496)))
    dx=sub(split,x)
    fissure=noise(vec(uv,(.173,5.732,1)),3.741,4,.693)
    seam=add(net,mul(1.691,mul(clamp(fissure,.543,.812),clamp(hot,.216,.671))))
    gap=add(sub(dx,mul(.861,mul(a,add(1.,mul(.196,a))))),seam)
    wisp=noise(vec(uv,(.481,4.613,1)),5.842,4,.653)
    curl=mul(sub(wisp,.468),clamp(ab(gap),.81,.313))
    gap=add(gap,mul(.864,curl))
    channel=noise(vec(uv,(.326,1.879,1)),2.738,3,.684)
    gap=add(gap,mul(mul(.909,sub(channel,.492)),clamp(a,.134,.428)))
    weight=clamp(gap,-.056,.081)
    # The fine axial lines have sunk into the wood and light up in turn.
    # Drafting ink remains in cold islands at the front. Where the grain
    # chars, it leaves two dark rubber witnesses in the new material.
    markcoord=node('CombineXYZ',add(.33,mul(-.125,x)),add(.5,mul(1./6.,y)),0).outputs[0]
    etch=node('TexImage',markcoord,image=image('datum'),extension='REPEAT').outputs[0]
    etch=mul(clamp(etch,.111,.622),clamp(d,2.87,2.59))
    stencil=mul(etch,mul(clamp(gap,-4.67,-1.178),clamp(gap,.387,-.078)))
    lineink=node('BsdfPrincipled')
    feed(lineink,'Base Color',(.009,.0036,.0018,1))
    feed(lineink,'Roughness',.613)
    oak=node('MixShader',mul(.911,etch),oak,lineink.outputs[0]).outputs[0]
    trail=mul(mul(clamp(gap,0,.3),clamp(gap,5.66,1.72)),clamp(a,.212,.062))
    asphalt=node('MixShader',mul(trail,add(.427,mul(.427,wisp))),asphalt,lineink.outputs[0]).outputs[0]
    scald=mul(clamp(add(gap,mul(.343,sub(hot,.36))),-1.161,-.163),clamp(gap,.12,0))
    burnt=node('BsdfPrincipled')
    feed(burnt,'Base Color',mix(clamp(wisp,.286,.779),(.006,.002,.0004,1),(.075,.021,.002,1)))
    feed(burnt,'Normal',bump(wisp,.677,.0124))
    feed(burnt,'Roughness',.719)
    oak=node('MixShader',scald,oak,burnt.outputs[0]).outputs[0]
    grid=ab(sub(calc('FRACT',mul(x,.644)),.5))
    grid2=ab(sub(calc('FRACT',mul(x,6.44)),.5))
    hair=add(clamp(ab(sub(a,.09)),.016,.003),clamp(a,.011,.005))
    tick=mul(clamp(grid,.008,.003),clamp(a,.372,.314))
    hatch=mul(clamp(grid2,.061,.012),clamp(a,.256,.203))
    trace=mul(add(add(hair,tick),hatch),mul(clamp(gap,-6.3,-.24),clamp(gap,.112,-.021)))
    lead=mul(clamp(ab(gap),.192,.005),clamp(field,.299,.625))
    burn=add(mul(add(3.21,mul(33.7,clamp(field,.414,.647))),clamp(ab(gap),.038,.009)),add(mul(5.44,lead),mul(5.13,trace)))
    sparks=mul(mul(clamp(hot,.713,.812),clamp(ab(gap),.86,.164)),63)
    fracture=clamp(add(mul(.73,fissure),mul(.27,hot)),.327,.547)
    burn=mul(add(burn,sparks),mul(add(.056,mul(1.037,fracture)),add(.061,mul(1.249,clamp(channel,.287,.568)))))
    cinder=mul(mul(clamp(add(mul(.661,hot),mul(.339,wisp)),.647,.74),clamp(ab(gap),2.642,.278)),8.31)
    flame=mix(clamp(sub(hot,field),-.137,.226),(1,.134,.012,1),(1,.527,.148,1))
    glow=node('Emission',flame,add(add(burn,cinder),mul(7.69,stencil))).outputs[0]
    trans=node('MixShader',weight,oak,asphalt).outputs[0]
    feed(out,'Surface',node('AddShader',trans,glow).outputs[0])
    return m

def ribbon(m,a,b,l,r,z=0.,step=1.,when=start):
    xx=np.linspace(a,b,int(np.ceil((b-a)/step))+1)
    verts=[road(x,y,z) for x in xx for y in (l,r)]
    faces=[(i,i+1,i+3,i+2) for i in range(0,len(verts)-2,2)]
    uv=[(xx[k//2],r if k%2 else l) for face in faces for k in face]
    return surface(m.name,verts,faces,m,uv,when)
def deskprop(template,x,y,k,scale):
    src=bpy.data.objects[template]
    def duplicate(ob,par):
        v=ob.copy();v.animation_data_clear()
        col.objects.link(v)
        v.parent=par
        visible(v)
        for child in ob.children:duplicate(child,v)
        return v
    obj=duplicate(src,None)
    h=src.location.z*scale
    obj.location=road(x,y,h);obj.rotation_euler.z=tangent(x)+k
    obj.scale=(scale,)*3
    arrival=np.interp(x,np.array([travel(t) for t in np.linspace(25,28,181)]),np.linspace(25,28,181))
    keys(obj,'location',[(F(arrival+dt),road(x,y,h-off)) for dt,off in [(.041,0),(.11,.014),(.211,.48*scale)]])

def workshop():
    collection('14   •   Scribed scale')
    lane=asphalt()
    oak=transformation(lane)
    ribbon(oak,-82.,103.,-28.4,28.4)
    ribbon(lane,103.,930.,-6.83,6.83)

    for x,y,k,sz in [(3,-1.654,.063,.918),(11.36,2.591,.537,1.1),(20,-2.82,-.321,1.286),(27.4,3.71,.234,1.3),(41.24,-2.56,.362,1.55)]:
        deskprop('2H  /  drafting pencil',x,y,k,sz)
    for x,y,k,sz in [(18,3.491,.014,1.2),(29.6,-3.793,.146,1.412)]:
        deskprop('Dividers  /  brass',x,y,k,sz)
    # Luminous filings drifting sideways from the changing surface.
    motes=simple('Amber sparks',(1,.249,.013),.31,.31,19)
    for j in range(4):
        vs=[];fs=[]
        for k in range(32):
            t=R(25.45,26.94);y=R(-4.1,4.1);x=R(-.33,.07)
            h=R(.01,.12);l=R(.013,.076);r=R(.0017,.0097)
            n=len(vs);vs.extend([(x,y,h),(x+l,y+r,h),(x+l,y-r,h),(x+l,y,h+r*2)])
            fs.extend([(n,n+1,n+2),(n,n+2,n+3),(n,n+3,n+1)])
        o=surface('Hot swarf',vs,fs,motes,when=F(25.21))
        visible(o,F(25.21),F(27.15))
        keys(o,'location',[(f,road(travel(t)+hermite([(25,-4),(25.5,-2),(26,.08),(26.4,1.22),(27,11.77)],t)+.5*j,0,.083+.113*sin(8*t+j))) for f in range(F(25),F(27.2)) for t in [(f-1)/fps]])
    return lane

# Batched surveyed geometry. Most meshes have a single material and draw
# many discrete primitives, including the fence cables and each raised kerb.
class Forms:
    def __init__(self):
        self.geo=defaultdict(lambda:[[],[],[]])
    def put(self,m,vs,fs,uv=None):
        v,f,u=self.geo[m];n=len(v)
        v.extend(vs)
        f.extend(tuple(a+n for a in face) for face in fs)
        if uv is not None:u.extend(uv)
    def box(self,m,x,y,z,l,w,h):
        vs=[road(a,b,c) for a in (x+l/2,x-l/2) for b in (y-w/2,y+w/2) for c in (z-h/2,z+h/2)]
        self.put(m,vs,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    def beam(self,m,a,b,r,k=5):
        p,q=V(road(*a)),V(road(*b))
        uz=(q-p).normalized();ux=uz.orthogonal().normalized();uy=uz.cross(ux)
        ends=[p+r*(cos(t*tau/k)*ux+sin(t*tau/k)*uy) for t in range(k)]
        self.put(m,ends+[v+q-p for v in ends],[(j,(j+1)%k,(j+1)%k+k,j+k) for j in range(k)])
    def plate(self,m,p,q,h,reverse=False):
        # Sign face between two road-coordinate points.
        x,y,z=p;a,b,c=q
        vs=[road(x,y,z),road(a,b,c),road(a,b,c+h),road(x,y,z+h)]
        self.put(m,vs,[(0,1,2,3)],[(1,0),(0,0),(0,1),(1,1)] if reverse else [(0,0),(1,0),(1,1),(0,1)])
    def finish(self,when=start):
        for m,(v,f,u) in self.geo.items():
            if v:surface(m.name,v,f,m,u or None,when)
        self.geo.clear()

def board(name):
    m=simple('Enamel   /   '+name,(1,1,1),.18,.38)
    tex=node('TexImage',node('UVMap',uv_map='Race').outputs[0],image=image(name)).outputs[0]
    b=nt.nodes.get('Principled BSDF')
    feed(b,'Base Color',tex);feed(b,'Emission Color',tex);feed(b,'Emission Strength',.29)
    return m

def paint(name,c,met=0,rough=.57,scale=18.,depth=.003):
    m=simple(name,c,met,rough)
    b=nt.nodes.get('Principled BSDF')
    p=node('TexCoord').outputs['Object']
    grit=noise(p,scale,3,.61)
    field=noise(p,scale*.27,3,.67)
    k=add(mul(.667,grit),mul(.333,field))
    feed(b,'Base Color',mix(clamp(k,.283,.62),(*(v*.47 for v in c),1),(*(v*1.24 for v in c),1)))
    feed(b,'Normal',bump(k,.48,depth))
    return m
def circuit():
    collection('15   •   Aurora  /  racing surface')
    white=paint('Zinc white',(.867,.838,.749))
    red=paint('Signal scarlet',(.682,.026,.019))
    jade=paint('Escape road',(.016,.297,.227))
    blue=paint('Adriatic',(.014,.084,.315))
    grass=paint('Fescue',(.161,.243,.038),0,.79,3.8,.06)
    resin=paint('Tarmac apron',(.117,.127,.126),0,.66,28.,.005)
    gravel=paint('Pea gravel',(.588,.431,.29),0,.83,23,.056)
    tar=paint('Tar',(.012,.013,.014),0,.64)
    alum=simple('Galvanized steel',(.392,.423,.457),.74,.279)
    steel=simple('Railing uprights',(.114,.128,.155),.736,.36)
    wall=paint('Precast',(.534,.505,.465),.02,.655,4.7,.012)
    wire=simple('Mesh',(.135,.148,.163),.688,.441)
    black=simple('Black',(.004,.007,.013),.19,.38)
    rubber=simple('Impact blocks',(.024,.026,.032),0,.612)
    streak=paint('Rubber flakes',(.011,.01,.009))
    amber=paint('Marker yellow',(.995,.489,.001))
    signs=[board(n) for n in ('gp','grip','laps','sprint')]
    boards=[board('board'+n) for n in ('200','150','100','50','DRS')]
    plain=simple('Strip white',(.942,.979,1.),.12,.378,1.91)
    measure_to_kerb(red,white,alum)
    ground=Forms();box=ground.box;beam=ground.beam;put=ground.put
    for sign in (-1,1):
        def strip(m,x1,x2,a,b,h):
            l,r=sorted([sign*a,sign*b]);ribbon(m,x1,x2,l,r,h,.872)
        strip(grass,-82,927,6.79,59.,-.038)
        strip(resin,57,925,7.76,11.56,-.014)
        strip(jade,58,534,7.81,9.16,.006)
        strip(white,58,537,9.15,9.28,.009)
        strip(amber,300,494,9.28,9.44,.008)
        strip(gravel,297,495,9.45,14.29,.004)
        strip(jade,522,912,6.827,7.121,.003)
        strip(white,525,912,7.12,7.25,.003)
        strip(resin,514,912,7.246,12.32,.001)
        # The engraved rule becomes the saw tooth kerb. Each paint block has
        # a raised leading shoulder and a recessed expansion joint.
        for i,x in enumerate(np.arange(58.,523.,1.428)):
            m=red if i%2 else white
            sec=[(6.818,.006),(6.881,.015),(7.704,.06),(7.81,.052),(7.82,.012)]
            vs=[road(a,y*sign,z+off) for a,off in [(x,0),(x+.039,.008),(x+1.381,.004),(x+1.423,-.001)] for y,z in sec]
            faces=[(k,k+1,k+6,k+5)[::sign] for r in range(3) for j in range(4) for k in [5*r+j]]
            put(m,vs,faces)
        for k in range(1380):
            x=R(106,756);y=sign*(6.477-1.765*RNG.random()**3)
            if 306<x<493 and sign<0:continue
            d=R(.009,.044)
            vs=[road(x+R(-d,d),y+R(-.42*d,.42*d),.0016) for j in range(3)]+[road(x,y,.167*d)]
            put(streak,vs,[(0,1,3),(1,2,3),(2,0,3)])
        for i in range(15):
            x=FINISH-9.1-16*i+4*sign
            if x<502:continue
            for a in (-1,1):box(white,x-.42,sign*3.37+a*1.396,.004,.94,.127,.008)
            box(white,x,sign*3.37,.004,.136,2.83,.008)
            box(amber,x+.69,sign*3.37,.004,.089,1.574,.008)
    for i in range(4):
        for j in range(60):box((tar,white)[(j+i)%2],FINISH+(i-1.5)*.229,(j-29.5)*.229,.007,.229,.229,.013)
    for a in (-1,1):box(white,FINISH+a*.492,0,.008,.067,13.6,.013)
    ground.finish()
    collection('16   •   Catch wire  /  flag posts')
    # Corrugated Armco and upper cantilevered steel catch fencing.
    for sign in (-1,1):
        def wall_y(x):return sign*(11.415+4.07*smooth(281,319,x)*(1.-smooth(473,519,x))-.84*smooth(491,572,x))
        for i,x in enumerate(np.arange(48.,902.,3.54)):
            y=wall_y(x);z=wall_y(x+3.54);mid=(y+z)/2
            if x<518:
                box(steel,x,y,.56,.104,.157,1.183)
                for h in (.214,.558,.896):
                    beam(alum,(x,y,h),(x+3.54,z,h),.166,7)
                if i%7 in (2,3,4,5) or (316<x<482):
                    box((red,white,red,white,wall)[(i//2)%5],x+1.77,mid-sign*.247,.529,3.552,.477,1.036)
            else:
                box(wall,x+1.77,mid,.663,3.556,.587,1.327)
                box(plain,x+1.77,mid-sign*.327,1.285,3.561,.074,.067)
            if i%2==0:
                beam(steel,(x,y,.81),(x,y,4.36),.074,6)
                beam(steel,(x,y,4.32),(x,y-.694*sign,5.122),.062)
                for h,yoff in [(1.31,0),(1.98,0),(2.63,0),(3.28,0),(4.23,0),(4.706,.388),(5.11,.693)]:
                    beam(wire,(x,y-yoff*sign,h),(x+7.08,wall_y(x+7.08)-yoff*sign,h),.013,3)
                for part in np.linspace(.0,6.371,9):
                    p=x+part;q=p+.757
                    for a,h in [(1.31,4.32),(4.32,1.31)]:beam(wire,(p,wall_y(p),a),(q,wall_y(q),h),.0067,3)
                if i%8==0:
                    beam(alum,(x,y,1.24),(x+6.994,wall_y(x+6.994),4.08),.039)
                if (i%6 in (0,2) or x>518 and i%12!=6) and (i//12+(sign<0))%5!=3:
                    ground.plate(signs[(i//12+(sign>0))%4],(x,y-.597*sign,.164),(x+7.082,wall_y(x+7.082)-.597*sign,.164),.856,sign>0)
        for i,x in enumerate([137,187,237,287,492]):
            y=wall_y(x)-1.19*sign
            beam(alum,(x,y,.062),(x,y,2.61),.048)
            ground.plate(boards[i],(x-.021,y-1.17,1.471),(x-.021,y+1.17,1.471),1.32)
            ground.plate(boards[i],(x+.021,y+1.17,1.471),(x+.021,y-1.17,1.471),1.32)
        for x in [98,154,233,293,314,360,398,447,482,534,583,657,685,731,801]:
            if sign<0 and x in (360,398):continue
            y=wall_y(x)+2.18*sign
            beam(steel,(x,y,.05),(x,y,16.67),.132,7)
            beam(steel,(x,y,13.45),(x,y-sign*2.69,15.82),.096)
            box(black,x,y-sign*2.68,15.82,3.51,.34,1.26)
            for j in range(6):
                for k in range(2):
                    box(plain,x+.577*(j-2.5),y-sign*2.879,15.82+(k-.5)*.611,.519,.102,.492)
    ground.finish()
    # Finish bridge, light pods, the two intermediate timing beams and
    # green light repeaters over pit exit.
    for tag,x in enumerate((192.6,310.4,516.,FINISH+23.)):
        ext=15.78 if tag==1 else 11.85
        for sign in (-1,1):
            y=ext*sign
            box(wall,x,y,1,2.34,1.21,2.)
            for a in (-1,1):
                beam(alum,(x+a*.794,y,1),(x+a*.794,y,9.03),.133)
                beam(alum,(x+a*.794,ext,6.93),(x+a*.794,-ext,6.93),.142)
                for j in range(5):beam(steel,(x+a*.796,y,1.72+j*1.46),(x-a*.796,y,3.18+j*1.46),.06)
            for j in range(19):
                u=(j-9.5)*ext*2/19;v=u+ext*2/19
                beam(steel,(x+.812*sign,u,6.916),(x+.812*sign,v,8.766),.051)
            for a in (-1,1):beam(alum,(x+a*.798,ext,8.893),(x+a*.798,-ext,8.893),.13)
        box(black,x,0,7.918,1.63,ext*2,1.947)
        for a in (-1,1):
            boardm=signs[[3,1,2,0][tag]]
            for panel in (-1,1):
                ground.plate(boardm,(x+a*.828,(panel-1)*ext/2,6.994),(x+a*.828,(panel+1)*ext/2,6.994),1.874,a>0)
            box(plain,x+a*.831,0,6.93,.082,ext*2,.079)
        if tag==3:
            for j in range(-2,3):
                box(black,x-.37,j*.628,6.218,.416,.546,1.263)
                for k in range(3):beam(rubber,(x-.54,j*.628,5.871+k*.361),(x-.73,j*.628,5.871+k*.361),.165,12)
    ground.finish()
    architecture(ground,alum,steel,wall,black,plain,red,white,blue,amber,signs)
    trackside(ground,alum,steel,wall,black,plain,red,white,blue,amber,signs)

def architecture(batch,alum,steel,wall,black,plain,red,white,blue,amber,signs):
    collection('17   •   Pit lane, tribunes and spectators')
    beam=batch.beam;box=batch.box;put=batch.put
    glass=simple('Hospitality glass',(.052,.125,.181),.734,.148)
    roof=simple('Fabric awnings',(.728,.736,.771),.176,.486)
    roof2=simple('Sand cast panels',(.23,.242,.264),.49,.379)
    charcoal=simple('Team graphite',(.048,.053,.062),.186,.364)
    flesh=[simple('Spectator',c) for c in [(.491,.252,.144),(.322,.143,.075),(.656,.374,.236),(.114,.052,.027)]]
    hatwhite=simple('Sunhat',(.686,.683,.619))
    fans=[red,red,red,amber,white,white,white,black,blue,blue,steel,charcoal,simple('Petrol',(.013,.378,.253)),simple('Jersey',(.891,.134,.026))]
    # Contiguous supporter groups along the terraces. Each supporter
    # section has its own colours, with more mixed general admission seats.
    local=random.Random(7091)
    cloth=[simple('Cotton flag',rgb,.021,.739,.298) for rgb in [(.88,.023,.023),(.006,.324,.113),(.024,.116,.572),(.918,.679,.033),(.95,.896,.771),(.021,.023,.033),(.86,.162,.015)]]
    scarlet,green,azure,yellow,linen,ink,orange=cloth
    crests=[]
    for mask,basecol in [('mark',(.881,.019,.013,1)),('number',(.978,.031,.018,1)),('LYRAmark',(.015,.127,.886,1)),('NORImark',(.011,.253,.141,1)),('SOLISmark',(.932,.293,.026,1))]:
        crest=simple('Supporter   /   '+mask,basecol[:3],.047,.589)
        uv=node('UVMap',uv_map='Race').outputs[0]
        u,v,_=node('SeparateXYZ',uv).outputs
        tc=node('CombineXYZ',mul(1.712,sub(u,.201)),mul(1.663,sub(v,.221)),0.).outputs[0]
        stamp=node('TexImage',tc,image=image(mask),extension='CLIP').outputs[0]
        c=mix(stamp,basecol,(.983,.911,.811,1))
        b=nt.nodes.get('Principled BSDF')
        feed(b,'Base Color',c);feed(b,'Emission Color',c);feed(b,'Emission Strength',.363)
        crests.append(crest)
    def tifo(x,y,h,j,block,sign):
        width=local.uniform(1.271,2.284)
        height=.71*width
        p=local.uniform(-.353,.443)
        v=y-sign*.521
        z=h+local.uniform(1.917,2.356)
        beam(alum,(x,y,h-.26),(x+p,v,z),.0197,4)
        seed=local.uniform(0.,tau)
        tricolour,vertical=local.choice([([green,linen,scarlet],True),([green,linen,scarlet],True),([azure,linen,scarlet],True),([azure,linen,scarlet],False),([yellow,scarlet,ink],False),([scarlet,linen,scarlet],False)])
        m=crests[[0,1,2,4,3][(j//2+block)%5]] if local.random()<.619 else None
        k=local.uniform(.249,.551)
        def atflag(u,w):
            # Furled end, a sagging lower edge and diagonal wind creases.
            a=width*u
            b=height*(1.-w)
            ripple=sin(seed+u*9.81-.744*w)
            return road(x+p+a*(.895+.049*ripple)-p*(b/(z-h)),v+sign*(.167*(w-1)+u*(.222*ripple-k)),z-b+u*(.164*ripple-.22+.071*sin(17.68*u+3.29*w)))
        for q in range(12):
            for r in range(6):
                uv=[(a/12,b/6) for a,b in [(q,r),(q+1,r),(q+1,r+1),(q,r+1)]]
                color=m if m else tricolour[q//4 if vertical else r//2]
                put(color,[atflag(*a) for a in uv],[(0,1,2,3)],[(1-u if sign>0 else u,v) for u,v in uv] if m else None)
    # Terraced grandstands. Two tiers of canvas, asymmetric trusses and stairs.
    for block,(x0,n,sign) in enumerate([(72,11,1),(119,7,-1),(228,7,1),(339,10,1),(474,5,-1),(547,17,1),(747,8,1)]):
        y0=19 if x0 in (339,474) else 15.1
        for j in range(n):
            x=x0+j*11.52
            for k in range(12):
                y=sign*(y0+k*.949)
                h=1.71+.514*k
                box(roof2,x,y,h*.5,11.58,.954,h)
                box(steel,x,y-.404*sign,h+.061,11.54,.082,.156)
                for t in range(15):
                    if RNG.random()<.122+.156*float((j*7+k)%11==2)+.341*float(j%11==7)+.054*float(k<2):continue
                    u=x+(t-7)*.681+R(-.101,.102);v=y+R(-.21,.211)
                    z=h+R(.645,1.025)
                    shirt=RNG.choice(fans+[[red,red,red],[white,white],[blue,blue,white,blue],[amber,amber,red],[charcoal,steel,black]][(j//2+block)%5])
                    focus=(j//2+block)%5
                    if local.random() < .42+.34*sin(.717*k+.451*t+1.11*j):
                        shirt=local.choice([[scarlet,scarlet,red,orange],[linen,scarlet,scarlet],[blue,azure,azure,linen],[yellow,orange,orange],[ink,green,linen]][focus])
                    if local.random()<.17:z+=local.uniform(.23,.462)
                    if k<=8 and t%4==2 and local.random()<.042+.053*float(k==2):
                        tifo(u,v,z,j,block,sign)
                    # Individual seating heights, round shoulders, faces,
                    # hair and baseball caps split up the rows of colour.
                    r=R(.161,.241)
                    a0=R(-.19,.19)
                    vs=[road(u+rad*r*cos(a*tau/6+a0),v+rad*.144*sin(a*tau/6+a0),z+t0) for t0,rad in [(-.627,.883),(-.112,1.048),(.019,.521)] for a in range(6)]
                    put(shirt,vs,[(j*6+b,j*6+(b+1)%6,(j+1)*6+(b+1)%6,(j+1)*6+b) for j in range(2) for b in range(6)])
                    hmat=RNG.choice(flesh);hat=RNG.choice((charcoal,black,shirt,red,hatwhite))
                    head=[road(u+rad*cos(a*tau/6+a0),v+rad*sin(a*tau/6+a0),z+hz) for hz,rad in [(-.029,.076),(.131,.121),(.211,.099)] for a in range(6)]
                    put(hmat,head,[(j*6+b,j*6+(b+1)%6,(j+1)*6+(b+1)%6,(j+1)*6+b) for j in range(2) for b in range(6)])
                    if local.random()<.313:
                        beam(shirt,(u-r,v,z-.19),(u-r*.883,v-.246*sign,z-.389),.081,4)
                        beam(hmat,(u-r*.883,v-.246*sign,z-.389),(u+.117,v-.199*sign,z-.274),.049,4)
                    put(hat,head[6:12]+[road(u,v,z+.284)],[(b,(b+1)%6,6) for b in range(6)])
                    if RNG.random()<.322:
                        elbow=R(.07,.232)
                        beam(shirt,(u-r,v,z-.17),(u-r*1.56,v-.14*sign,z+elbow),.073,4)
                        beam(hmat,(u-r*1.56,v-.14*sign,z+elbow),(u-r*1.72,v-.179*sign,z+elbow+.293),.048,4)
                    if RNG.random()<.163:
                        beam(shirt,(u+r,v,z-.149),(u+r*1.44,v,z+.159),.066,4)
                        beam(hmat,(u+r*1.44,v,z+.159),(u+r*1.411,v,z+.452),.059,4)
            for a in (-1,1):
                xx=x+a*5.76
                beam(steel,(xx,sign*(y0+11),0),(xx,sign*(y0+11),12.92),.13)
                beam(steel,(xx,sign*(y0+11),9.316),(xx,sign*(y0-1.3),10.746),.129)
                beam(alum,(xx,sign*(y0+11),12.79),(xx,sign*(y0-.846),10.847),.064)
                for off in (6.,9.):beam(alum,(xx,sign*(y0+10.9),9.46),(xx,sign*(y0+off-5),10.88),.059)
            # Under-seat sunshades and section markers.
            if block in (2,3,5) and j%3==1:
                box(scarlet if j%2 else azure,x-4.76,sign*(y0-.611),1.844,1.171,.126,.726)
            # Side aisles with handrails and painted step noses.
            for side in (-1,1):
                xx=x+side*5.361
                for row in range(12):
                    v=sign*(y0+row*.949);z0=1.716+.514*row
                    if row%3==0:
                        beam(alum,(xx,v,z0),(xx,v,z0+.91),.024)
                    box(amber if row%3==0 else hatwhite,xx,v-.359*sign,z0,.736,.105,.053)
                beam(alum,(xx,sign*y0,2.644),(xx,sign*(y0+10.443),8.298),.032)
            # Three distinct roof structures along the lap. The folded fins
            # above the main straight recall the parallel scores on the sheet.
            if block in (0,1,4):
                vs=[road(x+a,y*sign,h) for a in (-5.76,0,5.76) for y,h in [(y0-1.4,10.91+float(a==0)*1.12),(y0+12.,11.31+float(a==0)*1.91)]]
                put(roof,vs,[(0,1,3,2),(2,3,5,4)])
                box(white,x,sign*(y0-1.41),10.766,11.62,.174,.214)
                for q in range(5):
                    u=x+2.27*(q-2)
                    beam(roof2,(u,sign*(y0-1.29),10.78),(u,sign*(y0+10.956),10.61),.059)
            elif block in (2,3):
                # Older open terraces looking into the bend. A service lane
                # separates the open crowd from a cantilevered glazed suite.
                box(wall,x,sign*(y0+13.194),4.721,11.534,5.16,9.442)
                box(roof2,x,sign*(y0+12.433),9.75,11.589,6.075,.45)
                box(glass,x,sign*(y0+12.573),11.396,11.521,5.222,2.89)
                box(roof,x,sign*(y0+11.749),12.925,11.588,8.547,.263)
                for k in range(6):
                    box(alum,x+(k-2.5)*1.91,sign*(y0+9.899),11.397,.081,.209,2.927)
                for k in range(2):
                    for u,v in [(-5.76,0),(0,5.76)]:
                        pts=[road(x+dx,sign*(y0+dy),h) for dx,dy,h in [(u,8.98,11.21),(v,8.98,11.21),((u+v)*.5,.931+1.013*k,10.952+.291*k)]]
                        put(roof if k==0 else blue,pts,[(0,1,2)])
                if j%2:
                    for side in (-1,1):
                        beam(alum,(x+5.3*side,sign*(y0+11.97),12.98),(x+5.3*side,sign*(y0+12.31),16.47),.059)
                        beam(alum,(x+5.3*side,sign*(y0+12.31),16.47),(x,sign*(y0+.6),10.832),.036)
            else:
                for i in range(6):
                    x1=x-5.76+i*1.92
                    pts=[road(x1+dx,sign*(y0+dy),z0) for dx in (0,1.92) for dy,z0 in [(-1.41,10.96+.48*(i%2)),(6.11,12.61+.47*(i%2)),(12.41,11.987)]]
                    put(roof if i%2==0 else roof2,pts,[(0,1,4,3),(1,2,5,4)])
                    beam(alum,(x1,sign*(y0-1.361),10.881),(x1,sign*(y0+6.11),12.479),.047)
                box(charcoal,x,sign*(y0-1.44),10.811,11.524,.264,.651)
                box(white,x,sign*(y0-1.59),10.743,11.537,.058,.114)
                if j%5==0:
                    box(glass,x,sign*(y0+6.2),13.221,8.419,3.831,2.316)
                    box(roof,x,sign*(y0+6.2),14.496,9.047,4.995,.174)
                for q in range(10):
                    u=x+(q-4.5)*1.146
                    beam(alum,(u-.537,sign*(y0-1.71),10.639),(u+.537,sign*(y0-1.71),11.146),.029)
                    if q%3==0:box(plain,u,sign*(y0-1.584),10.413,.594,.21,.078)
            batch.plate(signs[(j//4+block)%4],(x-5.76,sign*(y0-.552),.194),(x+5.76,sign*(y0-.552),.194),1.334,sign>0)
            if j%2==0 or j%3==2:
                # Countries represented in the pit enclosure.
                xx=x+3.11;y=sign*(y0+1.79)
                beam(alum,(xx,y,10.87),(xx,y,15.54),.048,5)
                for k,m in enumerate([(blue,white,red),(red,white,red),(black,red,amber),(red,white,blue)][(block+j//2)%4]):
                    for q in range(4):
                        a=q*.721;b=a+.721;z=13.86+.456*k
                        abcd=[road(xx+u,y+.195*sin(u*3.),z+dz+.146*sin(2.136*u)) for u,dz in [(a,0),(b,0),(b,.471),(a,.471)]]
                        put(m,abcd,[(0,1,2,3)])
        batch.finish()
    # Start / finish garage complex. Service shutters, lit pit boxes, the press suite.
    for i in range(32):
        x=523+8.26*i
        box(wall,x,-29.76,4.77,8.274,13.6,9.54)
        box(black,x,-22.89,2.22,7.57,.367,4.44)
        box(plain,x,-22.643,4.19,7.37,.422,.116)
        box([red,white,blue,amber][(i//3)%4],x,-22.681,4.84,8.26,.69,.787)
        for sign in (-1,1):
            box(steel,x+sign*3.998,-22.65,2.51,.29,1.33,5.08)
        box(glass,x,-22.161,7.394,8.273,1.631,4.15)
        for j in range(6):
            box(alum,x+(j-2.5)*1.377,-21.317,7.436,.053,.157,4.31)
        for j in (5.491,8.76,9.61):box(roof,x,-21.94,j,8.283,2.668,.15)
        if i%4>0:
            box(roof,x,-28.17,11.62,8.261,17.31,.227)
            for j in (-1,1):beam(alum,(x+j*3.87,-20.274,9.369),(x+j*3.87,-20.274,11.62),.084)
        box(steel,x,-13.4,1.61,7.61,1.49,2.48)
        box(roof2,x,-13.4,3.217,7.83,2.134,.169)
    for x,y in [(661.,-28.),(255.,29.),(787.,24.)]:
        box(black,x,y,12.9,4.17,3.317,25.8)
        for j in range(15):
            box(roof2,x,y,5.448+j*1.414,4.426,3.657,.116)
            for k in (-1,1):
                box((red,blue,amber,white)[j%4],x+k*2.11,y-.758,6.08+j*1.414,.021,.43,.734)
                for m in range(3):box(plain,x+k*2.12,y+.214+m*.231,6.07+j*1.414,.035,.09,.56)
    batch.finish()
    collection('20   •   Parco  /  avenues')
    bark=simple('Umbrella pine',(.087,.047,.025))
    foliage=[]
    for i in range(4):
        m=simple('Pinus pinea   /   %d'%i,(.17,.132,.071),0,.777)
        src=node('TexImage',node('UVMap',uv_map='Race').outputs[0],image=image('spray'+str(i)))
        shader=nt.nodes.get('Principled BSDF')
        colr=vec(src.outputs[0],(.956,.983,.866))
        feed(shader,'Base Color',colr)
        feed(shader,'Emission Color',colr)
        feed(shader,'Emission Strength',.583)
        feed(shader,'Alpha',clamp(src.outputs[1],.324,.573))
        feed(shader,'Specular IOR Level',.109)
        foliage.append(m)
    def crown(x,y,z,h,r,a):
        p=(x+cos(a)*r,y+sin(a)*r,z)
        q=(x-cos(a)*r,y-sin(a)*r,z)
        batch.plate(RNG.choice(foliage),p,q,h,RNG.random()<.5)
    for i in range(598):
        x=R(-58,889);y=R(31.42,59)*RNG.choice((-1,1))
        h=R(6.483,21.42);r=h*R(.189,.341)
        beam(bark,(x,y,-.4),(x,y,.78*h),R(.113,.291),7)
        a=R(0,pi)
        for j in range(5):
            angle=a+j*pi*.4
            u=x+R(-.59,.59)*r;v=y+R(-.59,.59)*r
            top=h+R(-.431,.161)*r
            span=R(.634,.872)*h
            beam(bark,(x,y,.353*h),(u,v,top-.331*span),.094)
            crown(u,v,top-span,span,r*R(.877,1.537),angle)
            if j==0 or j==2:
                k=local.uniform(.32,.79)*r
                zh=local.uniform(.21,.47)*span
                cx=u+r*local.uniform(-.87,1.07)
                cy=v+r*local.uniform(-.84,1.22)
                zz=top-zh+local.uniform(-.163,.178)*h
                beam(bark,(x,y,.517*h),(cx,cy,zz+.381*zh),.064)
                p=(cx+k*cos(angle),cy+k*sin(angle),zz)
                q=(cx-k*cos(angle),cy-k*sin(angle),zz)
                batch.plate(local.choice(foliage),p,q,zh,False)
    # An overlapping belt of shrubs obscures the horizon under the pines.
    for sign in (-1,1):
        for k in range(283):
            x=-52+k*3.423;y=sign*R(29.,47.)
            h=R(4.7,11.91)
            for j in range(2):crown(x,y,-.89*h,1.74*h,R(4.83,7.39),R(-.62,.62)+j*.67)
    batch.finish()
    # Distant folded silhouettes, lightened by aerial perspective.
    for k in range(3):
        far=simple('Limestone ridges',(.17,.198,.26),0,.91)
        sh=nt.nodes.get('Principled BSDF')
        feed(sh,'Emission Color',(.773+k*.555,.844+k*.508,1.04+k*.451,1))
        feed(sh,'Emission Strength',1.17)
        vs=[];fs=[]
        for i in range(513):
            a=tau*i/512.;r=712+128*k
            h=(39+27*k+17*sin(13*a+4*k)+15*sin(9*a-4*k)+7*sin(36*a+.67)+3.7*sin(71*a)+R(-2.1,2.11))
            p=(-289+r*cos(a),-177+r*sin(a))
            vs.extend([(*p,-94),(*p,h)])
            if i:fs.append((i*2-2,i*2,i*2+1,i*2-1))
        surface('Prealpi',vs,fs,far)

def light(ride):
    collection('18   •   Sun  /  Tyrrhenian coast')
    graph(s.world)
    bg=nt.nodes.get('Background')
    amount=cue('Studio roof',[(25.-1/fps,0),(25,.128),(25.98,.211),(26.86,1)])
    direction=node('NewGeometry').outputs['Incoming']
    elev=mul(-1,node('SeparateXYZ',direction).outputs[2])
    sky=mix(clamp(elev,.01,.256),(4.61,3.87,2.95,1),(.482,1.381,2.87,1))
    sky=mix(clamp(elev,.296,.83),sky,(.183,.477,1.16,1))
    sky=mix(clamp(elev,.015,-.19),sky,(.236,.213,.196,1))
    cloud=noise(vec(direction,(3.,3.,8.)),2.794,4)
    sky=mix(mul(mul(clamp(elev,.056,.32),clamp(cloud,.556,.694)),.683),sky,(3.95,4.18,4.498,1))
    versus=node('VectorMath',direction,(.648,-.551,-.526),operation='DOT_PRODUCT').outputs['Value']
    sky=vec(sky,add(1.,mul(1.233,clamp(versus,.563,.969))))
    feed(bg,'Color',mix(amount,tuple(bg.inputs['Color'].default_value),sky))
    feed(bg,'Strength',add(float(bg.inputs['Strength'].default_value),mul(.974,amount)))
    sun=bpy.data.lights.new('Low sun','SUN')
    sun.energy=13.12;sun.color=(1,.729,.473);sun.angle=.049
    key=link('Low sun',sun)
    key.rotation_euler=V((.964,-.914,-1.153)).to_track_quat('-Z','Y').to_euler()
    visible(key)
    fleet=bpy.data.collections.new('Track lighting   /   cars')
    for c in list(s.collection.children):
        if c.name[:2] in ('01','02','03','04','05','11','12','13'):fleet.children.link(c)
    def area(name,pos,aim,w,h,watts,tint):
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.shape='RECTANGLE';lamp.size=w;lamp.size_y=h;lamp.color=tint;lamp.energy=watts
        ob=link(name,lamp,ride,pos)
        ob.rotation_euler=(V(aim)-V(pos)).to_track_quat('-Z','Y').to_euler()
        visible(ob)
        if 'Gold' not in name:ob.light_linking.receiver_collection=fleet
        return ob
    area('Chase   /   canopy',(-.79,-.741,5.22),(0,0,.48),6.24,1.813,267,(.83,.905,1.))
    area('Horizon   /   camera return',(-5.48,-.313,1.112),(0,0,.37),5.72,.679,254,(.669,.867,1.))
    area('Chase   /   bounce',(-2.86,-4.78,2.25),(0,0,.44),7.1,2.08,384,(.714,.832,1.))
    area('Chase   /   strip',(.177,-3.897,.672),(0,0,.44),6.92,.235,141,(.65,.781,1.))
    area('Return   /   pit apron',(.276,2.441,.362),(.206,.141,.174),5.637,.334,66.,(.924,.784,.631))
    area('Return   /   sky',(.462,-2.521,.398),(-.511,-.067,.178),5.834,.291,50.,(.738,.798,1.))
    area('Chase   /   kicker',(1.78,3.547,2.176),(0,0,.368),5.37,.563,253,(1.,.686,.396))
    spill=area('Gold   /   reflection',(1.,0,.178),(0,0,0),.952,3.41,50,(1,.327,.039))
    keys(spill.data,'energy',[(F(t),v) for t,v in [(25,0),(25.431,46),(26.272,92),(26.73,0)]])
    keys(spill,'location',[(F(t),(x,0,.218)) for t,x in [(25,4.25),(25.49,1.645),(26,-.31),(26.4,-2.731),(26.7,-7.32)]])
    keys(s.render,'motion_blur_shutter',[(start,.573),(F(25.73),.078),(F(26.383),.069),(F(26.921),.253),(F(27.2),.416),(F(32),.391),(F(33.266),.297),(F(35.387),.441),(F(38.864),.361),(F(39.26),.152),(F(40),.431)])

# Each key is seconds, camera and aim point in the local moving frame,
# focal length in mm, T-stop, focus bias in m and clockwise bank in degrees.
shots=[
('16   /   One to one',[
 (25,    -4.57,-4.07,2.083, -.917,-.268,.314,39,3.74,.37,-3.1),
 (25.49, -2.47,-5.071,3.972, -.373,-.097,.263,34,4.76,.123,-2.5),
 (26.02,  .03,-3.97,7.672,-.026,.17,.193,35,5.693,.09,.54),
 (26.56,  2.186,-3.367,12.71, -.059,.131,.169,38,4.611,.18,1.28),
 (27.14,  7.776,-2.161,9.612, -.272,.287,.382,35,4.97,.63,.59),
 (27.82,  7.934,-2.883,2.932, -1.443,.782,.391,36,4.38,1.42,-1.25)]),
('17   /   Tow',[
 (27.82, 6.476,-2.801,1.967,-1.182,.878,.393,34,4.153,1.13,-1.26),
 (28.58, 6.452,-1.849,2.382,-.807,1.622,.402,30,3.434,1.214,-1.37),
 (29.42, 8.714,2.217,4.383,.472,2.159,.254,28,4.71,.713,1.131)]),
('18   /   Clear',[
 (29.42,-9.67,-4.094,1.016,.186,1.71,.497,48,4.17,.95,1.54),
 (30.23,-6.796,-4.23,.807,-.337,-.112,.391,42,2.72,.984,.236),
 (31.44,-4.286,-4.832,.812,-.382,.013,.434,37,2.827,.633,-1.3)]),
('19   /   Brake board',[
 (31.44,.856,-.288,1.392,-11.13,.584,.052,22,8.67,8.9,-.21),
 (32.24,.874,-.273,1.458,-11.47,-.112,.19,23,7.26,9.1,1.3),
 (32.731,.818,-.24,1.42,-9.442,.877,.28,21,7.13,7.67,1.73)]),
('19B   /   Parabolica',[
 (32.731,14.78,-19.36,22.773,1.316,1.861,.382,26.68,6.324,.318,-4.56),
 (33.417,8.916,-14.716,18.417,1.263,1.537,.347,25.189,7.37,1.344,-2.11)]),
('20   /   Apex',[
 (33.417,-6.438,-7.816,5.477,-.688,1.108,.449,42,4.711,.66,-1.33),
 (33.79,-3.152,-6.26,4.882,-.242,1.098,.351,37.5,4.816,.46,-2.44),
 (34.49,3.973,-6.368,3.947,.136,1.323,.461,36,4.738,.98,-3.93),
 (35.39,13.61,-6.823,9.144,-.462,2.471,.416,36,5.494,2.11,-1.626)]),
('21   /   Out of the slipstream',[
 (35.39,5.391,-2.728,1.574,-1.236,.689,.486,32,4.37,1.47,-1.376),
 (36.22,5.01,-3.08,1.293,-1.374,1.096,.462,31,4.31,.98,-2.18),
 (37.24,2.676,-5.711,1.627,-.871,1.332,.441,31,4.64,.7,-1.235)]),
('22   /   The drag',[
 (37.24,-10.586,-2.428,1.37,-1.72,2.208,.491,35,5.37,1.44,1.63),
 (38.23,-9.046,-1.728,.892,-.928,2.196,.55,36.5,5.72,1.297,.31),
 (38.98,-8.241,-1.321,.966,-.782,1.842,.542,38,6.72,1.046,.776)]),
('23   /   The stripe',[
 (38.98,-3.179,-6.114,11.981,-.521,1.355,.21,41,6.78,.3,-1.146),
 (39.277,-.917,-3.169,12.619,-.604,1.468,.274,40,6.311,.23,.017),
 (39.55,-.899,-.368,12.823,-.966,1.501,.276,41,5.917,.28,.11),
 (40.0,-1.012,1.153,13.15,-1.048,1.417,.275,41.90,6.637,.32,.001)])]
def cameras():
    collection('19   •   Tracking  /  lens carriage')
    for name,poses in shots:
        camdata=bpy.data.cameras.new(name);camdata.sensor_width=36.;camdata.dof.use_dof=True
        camdata.dof.aperture_blades=9;camdata.clip_start=.013;camdata.clip_end=1640
        cam=link(name,camdata);cam.rotation_mode='QUATERNION'
        marker=s.timeline_markers.new(name,frame=F(poses[0][0]));marker.camera=cam
        tracks=[list(zip([p[0] for p in poses],values)) for values in list(zip(*poses))[1:]]
        paths=defaultdict(list)
        for f in range(F(poses[0][0])-1,F(poses[-1][0])+2):
            t=(f-1)/fps
            x,y,z,a,b,c,lens,stop,pull,bank=[hermite(seq,t) for seq in tracks]
            p=pose(0,race_time(t))
            eye=V((*at(p,x,y),z));look=V((*at(p,a,b),c))
            if name.startswith('19'):eye.z+=.0049*sin(t*157)+.0031*sin(t*89)
            q=(look-eye).to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(bank))
            if paths['rotation_quaternion'] and q.dot(paths['rotation_quaternion'][-1][1])<0:q.negate()
            for k,v in [('location',eye),('rotation_quaternion',q),('lens',lens),('aperture_fstop',stop),('focus_distance',(look-eye).length-pull)]:
                paths[k].append((f,v))
        for k,vals in paths.items():keys(camdata if k=='lens' else camdata.dof if k in ('aperture_fstop','focus_distance') else cam,k,vals)
def extend():
    assert fps==60
    s.frame_end=end-1
    s.frame_set(start-1)
    old=[o for c in s.collection.children if c.name[:2] in ('06','07','08') for o in c.objects if o.type!='EMPTY' and not o.hide_render]
    held=0
    for ob in bpy.data.objects['VELA VX-27  |  datum and launch'].children_recursive:
        for fc in curves(ob):
            if fc.data_path=='hide_render' and len(fc.keyframe_points) and abs(fc.keyframe_points[-1].co[0]-F(26))<.1:
                fc.keyframe_points[-1].co.x=F(41);fc.update();held+=1
    print('Preserved',held,'fitted parts',flush=True)
    cool()
    cars=racecars()
    workshop()
    crackle()
    for ob in old:keys(ob,'hide_render',[(start-1,False),(start,True)],'CONSTANT')
    circuit();light(cars[0]);cameras();rubblock(cars);air();memory_of_oak();register()
    s.frame_set(start)
    print('Built Aurora GP',len(s.objects),'objects',len(s.timeline_markers),'shots.  End frame',s.frame_end,flush=True)

def measure_to_kerb(red,white,steel):
    # Proportions of the etched drafting rule increase as it unrolls into
    # raised kerb blocks. The subdivisions become the edge serrations.
    steel=paint('Graduated chrome',(.513,.534,.581),.803,.254,112,.00086)
    engraved=simple('Engraved graduation',(.006,.011,.014),.091,.42)
    gold=simple('Heat at the scale',(1,.397,.044),.3,.31,5.66)
    def y0(x):return 1.851+.362*smooth(13,36,x)+4.605*smooth(32,52,x)
    def width(x):return .392+.61*smooth(16,51,x)
    def prof(x,t):return .042+.008*smooth(16,34,x)+.013*t
    form=Forms()
    for sign in (-1,1):
        def pt(x,t,off=0.):
            return road(x,sign*(y0(x)+t*width(x)),prof(x,t)+off)
        for i in range(44):
            x=58-(44-i)*1.428
            u=smooth(21,46,x)
            m=steel if x<31.81+sign*1.4 else (red if i%2==0 else white)
            for j in range(3):
                a=x+j*.476;b=a+.475
                vs=[pt(v,t,h) for v in (a,b) for t,h in [(0,-.061),(.002,-.007),(.029,0),(.958,0),(1,-.008),(1,-.061)]]
                fs=[(k,k+1,k+7,k+6)[::sign] for k in range(5)]
                form.put(m,vs,fs)
            if x>46:continue
            for k in range(20):
                a=x+.0714*k;b=a+(.035 if k%5==0 else .011)+.022*u
                h=(.743 if k==0 else .474 if k%5==0 else .249)*(1-u)+.069*u
                tone=engraved if a<25 else gold if a<33.5 else steel
                form.put(tone,[pt(q,v,.0021) for q,v in [(a,.035),(a,h),(b,h),(b,.035)]],[(0,1,2,3)])
            if 18<x<36:
                for j in (0,1):
                    c=.901+.065*j
                    form.put(gold,[pt(q,v,.0021) for q,v in [(x,c),(x,c+.019),(x+1.427,c+.019),(x+1.427,c)]],[(0,1,2,3)])
        for i in range(4):
            m=engraved
            # Rolling metric figures at one metre divisions.
            for k in range(5):
                x=1.428*(i*5+k)+1.231
                def seg(a,t,b,w):
                    form.put(m,[pt(x+q,p,.0024) for q,p in [(a,t),(a,w),(b,w),(b,t)]],[(0,1,2,3)])
                for j,d in enumerate(str(100+i*50+k*10)):
                    a=j*.075
                    for u in {'0':'abcedf','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgecd','7':'abc','8':'abcdefg','9':'abfgcd'}[d]:
                        if u in 'agd':
                            v=.808-.13*'agd'.index(u);seg(a,v,a+.055,v+.023)
                        else:
                            v=.688 if u in 'fb' else .556
                            p=a+(.047 if u in 'bc' else 0);seg(p,v,p+.009,v+.14)
    form.finish()
def homologate(source,i):
    # Continuous space deformation keeps the adjoining panels, fasteners
    # and painted masks on each new wing section together. Preserve attachment
    # points, the wheel envelope and the cockpit throughout.
    me=source.copy();me.name=TEAMS[i][0]+'  /  '+source.name
    xyz=np.empty(3*len(me.vertices),'f')
    me.vertices.foreach_get('co',xyz)
    x,y,z=xyz.reshape(-1,3).T
    def fall(a,b,u):return 1.-smooth(a,b,u)
    lat=np.abs(y)
    nose=fall(-2.467,-1.997,x)
    wing=smooth(1.91,2.34,x)*smooth(.404,.754,z)
    pod=fall(.946,1.518,x)*smooth(-1.169,-.583,x)*smooth(.301,.546,lat)*smooth(.141,.39,z)*fall(.512,.707,z)
    fin=smooth(.096,.456,x)*fall(1.469,1.89,x)*fall(.093,.298,lat)*smooth(.621,.944,z)
    central=fall(.13,.64,lat)
    if i==1:
        # Lyra, broad front wing with a low straight tail and narrow intake.
        y*=1.-.098*pod-.097*fin
        z+=nose*(.044*central-.008)-.056*wing-.091*fin
        x+=.138*nose*lat*lat+.033*fin
    elif i==2:
        # Nori, a spoon rear flap, deep undercut and high spine.
        x+=.181*nose*lat-.112*wing
        y*=1.-.058*wing+.055*pod-.14*fin
        z+=.091*wing*(.31-central)+.051*fin+.048*pod
    else:
        # Solis, squared-off nose, deeply swept flap and a dorsal ridge.
        x+=nose*(.119*central+.013)-wing*(.157*central+.035)
        y*=1.-.037*nose+.066*wing-.116*pod+.16*fin
        z+=.053*wing*central+.129*fin-.038*pod+.039*nose*(1.-central)
    me.vertices.foreach_set('co',xyz)
    me.update()
    return me
def teamfinish(root,team,paint,old):
    p=node('TexCoord',object=root).outputs['Object']
    x,y,z=node('SeparateXYZ',p).outputs
    d=ab(y)
    color=vec(old,paint)
    low=(.009,.012,.017,1);porcelain=(.911,.949,1.018,1)
    if team==1:
        cover=mul(clamp(x,.15,.168),clamp(z,.598,.606))
        tip=mul(clamp(x,-2.36,-2.372),clamp(d,.241,.251))
        band=clamp(ab(sub(d,.139)),.039,.033)
        color=mix(calc('MAXIMUM',cover,tip),color,porcelain)
        color=mix(mul(band,clamp(x,-.431,-.643)),color,(.279,.731,1.,1.))
    elif team==2:
        yoke=clamp(add(z,mul(x,.052)),.548,.561)
        color=mix(yoke,color,low)
        color=mix(clamp(ab(sub(add(z,mul(x,.052)),.458)),.014,.011),color,(.651,1.11,.173,1))
        color=mix(mul(clamp(d,.080,.071),clamp(x,-.5,-.693)),color,(.004,.043,.037,1))
        color=mix(mul(clamp(x,-2.068,-2.341),clamp(d,.717,.729)),color,(.341,.962,.092,1))
    else:
        deck=mul(clamp(add(z,mul(d,.102)),.652,.666),clamp(x,-.874,-.657))
        cap=mul(clamp(x,1.987,2.064),clamp(z,.421,.518))
        wingtip=mul(clamp(x,-2.012,-2.117),clamp(d,.31,.327))
        color=mix(calc('MAXIMUM',deck,wingtip),color,low)
        color=mix(mul(clamp(ab(sub(d,.122)),.031,.026),clamp(x,-.589,-.792)),color,low)
        color=mix(mul(clamp(ab(sub(d,.041)),.022,.017),clamp(x,.4,.445)),color,(1.26,.505,.019,1))
        color=mix(mul(cap,clamp(d,.556,.572)),color,(1.086,.351,.006,1))
    return color
def racewear(m,team):
    graph(m)
    for n in list(nt.nodes):
        if n.type!='BSDF_PRINCIPLED':continue
        socket=n.inputs['Base Color']
        if not socket.is_linked:continue
        before=socket.links[0].from_socket
        p=node('TexCoord').outputs['Object']
        chaff=noise(vec(p,(.164,5.352,.187)),19.648+team*1.91,3,.682)
        edge=noise(vec(p,(.13,3.4,.117)),7.314+team*.986,3,.631)
        smear=mul(clamp(chaff,.459,.719),clamp(edge,.387,.615))
        scuff=add(mul(.692,smear),mul(.203,clamp(chaff,.491,.661)))
        rough=clamp(edge,.259,.417)
        finish=mix(scuff,before,(.146,.122,.111,1))
        finish=mix(mul(.71,sub(1,rough)),finish,(.0048,.005,.0059,1))
        amount=cue('Stint',[(25,0),(26.423,1)])
        feed(n,'Base Color',mix(amount,before,finish))
def cool():
    for m in list(bpy.data.materials):
        if m.name in ('Machined   /   rubber','VELA   /   rubber'):racewear(m,0)
        if m.name.startswith('Titanium   /   '):
            for n in m.node_tree.nodes:
                if n.name=='Exhaust temperature':keys(n.outputs[0],'default_value',[(F(25.14),.757),(F(26.958),.143),(F(31.484),.283),(F(33.397),.017),(F(35.045),.064),(F(37.91),.234)])

def rubblock(roots):
    # Brief titanium showers where a floor plank bottoms on the kerb.
    # Initial velocity is relative to the chassis, with quadratic resistance
    # and a low, single bounce off the road. These sparks carry the thin
    # orange accents from the drawing into the full-scale photographs.
    collection('21   •   Titanium  /  skid blocks')
    gen=random.Random(287);rnd=gen.uniform
    hot=simple('Hot titanium',(1.,.461,.128),.1,.32,22.)
    mid=simple('Cooling',(1.,.168,.014),.1,.38,11.)
    for i,at,n in [(1,28.353,23),(1,28.528,12),(3,31.924,23),(2,32.111,21),(0,33.737,22),(0,33.864,16),(3,35.812,45),(3,36.85,23),(0,37.988,15)]:
        for j in range(n):
            t0=at+rnd(-.047,.046)
            stage=F(t0)
            y0=rnd(-.359,.36)
            speed=rnd(6.1,17.8)
            vx=rnd(9,17);vy=rnd(-2.61,2.61);vz=rnd(.23,2.16)
            width=rnd(.0017,.0048);length=rnd(.022,.213)
            death=rnd(.088,.239)
            tri=[(-length,0,0),(0,-width,-width),(0,width,-width),(0,0,width)]
            ob=surface('Trailing swarf',tri,[(0,1,2),(0,2,3),(0,3,1),(1,3,2)],hot if j%4==0 else mid,when=stage)
            ob.parent=roots[i];ob.visible_shadow=False
            keys(ob,'hide_render',[(stage-1,True),(stage,False),(F(t0+death),True)],'CONSTANT')
            locs=[];sizes=[]
            for f in range(stage-1,F(t0+death)+2):
                age=max(0,(f-stage)/fps)
                z=.021+vz*age-5.3*age*age
                x=1.977+vx*age+speed*age*age
                locs.append((f,(x,y0+vy*age,max(z,.006-.41*z))))
                h=max(.001,1.-(age/death)**1.85)
                sizes.append((f,(h,.34+.66*h,.34+.66*h)))
            keys(ob,'location',locs);keys(ob,'scale',sizes)
            ob.rotation_euler=(0,-atan2(vz,vx),atan2(vy,vx))
def air():
    # Aerial perspective. The valley scatters skylight toward the camera.
    # These nodes are only attached to exterior, opaque scene surfaces.
    for m in list(bpy.data.materials):
        if not m.name.startswith('Circuit   /   '):continue
        if any(part in m.name for part in ('Pinus','sparks','scale','titanium','Cooling','Stint','Gold','one-to-one')):continue
        graph(m)
        out=next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'),None)
        if not out or not out.inputs[0].is_linked:continue
        source=out.inputs[0].links[0].from_socket
        ray=node('LightPath')
        depth=clamp(ray.outputs['Ray Length'],10.7,378.76)
        amount=mul(.473,mul(depth,ray.outputs['Is Camera Ray']))
        scatter=node('Emission',(1.67,1.844,2.11,1),1.).outputs[0]
        feed(out,0,node('MixShader',amount,source,scatter).outputs[0])
def trackside(batch,alum,steel,wall,black,plain,red,white,blue,amber,signs):
    # Mobile race control, marshal enclosures, broadcast cameras, distance
    # beacons and irregular fan banners are at their surveyed stations.
    collection('22   •   Pit wall and marshals')
    green=simple('Flag green',(.018,.349,.073))
    safety=simple('Flame orange',(1.,.117,.0018),.02,.421,.286)
    hood=simple('Flat black',(.007,.013,.021),.2,.388)
    denim=simple('Overalls',(.018,.029,.067))
    lens=simple('TV lens',(.004,.058,.122),.822,.079)
    glow=simple('Beacon',(.032,1.,.203),.076,.212,6.43)
    canvas=simple('Cloth white',(.862,.831,.723),.021,.699)
    box=batch.box;beam=batch.beam
    for j,x in enumerate([90.,164.,216.,271.,326.,376.,417.,463.,493.,566.,643.,689.,726.]):
        sign=1 if j%3!=2 else -1
        y=sign*(17.01 if 307<x<485 else 12.377)
        box(wall,x,y,1.362,4.31,2.,1.348)
        box(hood,x,y,2.062,4.376,2.241,.143)
        for a in (-1,1):
            for b in (-1,1):
                beam(steel,(x+2*a,y+.847*b,1.925),(x+2*a,y+.847*b,4.09),.056)
                beam(alum,(x+1.997*a,y+.851*b,2.97),(x-1.997*a,y+.851*b,2.97),.044)
        if j%4!=3:
            box(red if j%2==0 else blue,x,y,4.15,4.73,2.611,.228)
            box(canvas,x,y,4.315,4.63,2.541,.093)
        box(black,x-2.167,y-sign*1.277,3.361,.913,.253,1.116)
        for a in range(5):
            for b in range(6):
                box(glow if j%3 else steel,x-2.167+.151*(a-2),y-sign*1.418,3.361+.166*(b-2.5),.102,.044,.115)
        for k in range(3):
            p=x+(k-1)*1.121;q=y+R(-.37,.43);t=2.132
            color=safety if k!=2 else denim
            for a in (-1,1):
                beam(color,(p+a*.163,q,t),(p+a*.082,q,t+.864),.103,6)
                beam(color,(p+a*.189,q,t+1.349),(p+a*.295,q-.097*sign,t+.991),.086,6)
                beam(color,(p+a*.295,q-.097*sign,t+.991),(p+a*.18,q-.329*sign,t+1.119),.089,5)
            beam(color,(p,q,t+.81),(p,q,t+1.391),.229,8)
            beam(white,(p,q,t+1.13),(p,q,t+1.214),.231,8)
            beam(black,(p,q,t+1.362),(p,q,t+1.586),.13,8)
            beam(canvas,(p,q,t+1.541),(p,q,t+1.665),.146,8)
        p=x+1.33;q=y-.623*sign
        for off in (-.33,.33):beam(black,(p+off,q,2.233),(p,q,3.469),.028,5)
        box(hood,p,q,3.579,.377,.865,.226)
        beam(black,(p,q,3.579),(p,q-.621*sign,3.579),.127,12)
        beam(lens,(p,q-.613*sign,3.58),(p,q-.677*sign,3.58),.106,12)
    for i,x in enumerate([91.,99.,116.,135.,161.,269.,282.,293.,359.,371.,381.,395.,403.,429.,448.,471.,567.,581.,604.,612.,632.,655.,664.,682.,697.,702.,711.]):
        y=18.72 if 310<x<480 else 14.824
        h=R(3.142,6.574)
        z=R(.873,1.831);w=R(1.334,2.319)
        # Drape flags over different sections of the parapet.
        colors=RNG.choice([(green,canvas,red),(blue,canvas,red),(red,canvas,red),(black,red,amber),(blue,canvas,blue),(amber,red,red)])
        for j in range(9):
            k=colors[j//3]
            for u in range(3):
                vs=[]
                for a,b in [(j,u),(j+1,u),(j+1,u+1),(j,u+1)]:
                    vs.append(road(x+w*(a/9-.5),y-.211*cos(a*1.149)-.145*sin(b*1.829),h+z*(b/3-.5)+.097*sin(.876*a+.83*b)))
                batch.put(k,vs,[(0,1,2,3)])
    # Painted escape-lane chevrons and worn serrated inner kerbs.
    for i,x in enumerate(np.arange(318.,487.,3.046)):
        for sign in (-1,1):
            q=sign
            for a in (-1,1):
                pts=[road(x+u-.687*abs(v),q*(8.401+.609*v*a),.011) for u,v in [(0,0),(.474,0),(.474,1),(0,1)]]
                batch.put(white if i%6 else amber,pts,[(0,1,2,3)])
    batch.finish()

def memory_of_oak():
    # The original dimension witnesses return under number 27. They sit on
    # the road, lit from within and occluded by the front wing. The intensity
    # follows the position of the leading edge through the stripe.
    collection('23   •   The witness marks')
    m=simple('Pyrography   /   the finish',(.77,.326,.029))
    output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    x,y,_=node('SeparateXYZ',node('UVMap',uv_map='Race').outputs[0]).outputs
    d=ab(y)
    hot=cue('Relay',[(39.13,0.),(39.267,.065),(39.456,.641),(39.576,1.104),(39.71,.928),(39.869,.667),(40,.627)])
    arrive=cue('Witness zero',[(t,travel(race_time(t))+2.69-FINISH) for t in np.linspace(39.123,40.,53)])
    k=noise(node('TexCoord').outputs['Object'],51.27,3)
    near=clamp(sub(x,arrive),.218,.028)
    ember=mul(clamp(x,-6.78,-1.31),clamp(d,1.726,.87))
    lane=clamp(ab(sub(d,.857)),.028,.007)
    track=clamp(ab(sub(d,.747)),.018,.004)
    tick=clamp(ab(sub(calc('FRACT',mul(x,4.)),.5)),.033,.007)
    ticks=mul(tick,clamp(ab(sub(d,.868)),.196,.128))
    inset=mul(near,add(mul(.68,lane),add(mul(.317,track),ticks)))
    p=node('CombineXYZ',add(.25,mul(-.125,x)),add(.5,mul(1./6.,y)),0).outputs[0]
    etch=node('TexImage',p,image=image('datum'),extension='REPEAT').outputs[0]
    grid=mul(.74,mul(etch,clamp(ab(sub(x,arrive)),3.141,.526)))
    long=mul(add(inset,grid),mul(ember,clamp(x,-.561,-.689)))
    # Two short, very fine gold edges on the chequer.
    edge=clamp(ab(sub(ab(x),.538)),.026,.005)
    center=mul(edge,clamp(d,1.571,1.018))
    field=add(long,mul(center,1.216))
    strength=mul(hot,mul(field,add(3.26,mul(k,4.09))))
    transparent=node('BsdfTransparent').outputs[0]
    shine=node('Emission',(1.,.381,.052,1),strength).outputs[0]
    feed(output,0,node('AddShader',shine,transparent).outputs[0])
    pts=[(x,y) for x,y in [(-7,-1.885),(-7,1.883),(1.177,1.883),(1.177,-1.885)]]
    ob=surface('Rule   /   photo finish',[road(FINISH+x,-1.764+y,.024) for x,y in pts],[(0,1,2,3)],m,pts,F(39.145))
    ob.visible_shadow=False;ob.visible_diffuse=False
    gen=random.Random(43272)
    gold=simple('Flash   /   flake',(1.,.381,.033),.16,.34,9.97)
    for j in range(41):
        t=gen.uniform(39.416,39.702)
        y=gen.choice([-1,1])*gen.uniform(.882,1.257)-1.764
        x=gen.choice([-.539,.54])
        sz=gen.uniform(.0036,.0144);length=gen.uniform(.0127,.0465)
        a=gen.uniform(-pi,pi)
        v=gen.uniform(.423,1.042)
        trail=[(0,0,-sz),(length*cos(a),length*sin(a),sz*.61),(sz,sz,0),(0,0,sz)]
        o=surface('Finish   /   gold dust',trail,[(0,1,2),(0,1,3),(1,2,3)],gold,when=F(t))
        poses=[];sizes=[]
        for f in range(F(t),F(40)+1):
            q=(f-F(t))/fps
            xx=x+cos(a)*q*v;yy=y+sin(a)*q*v
            poses.append((f,road(FINISH+xx,yy,max(.026,.026+q*(1.178*v-1.561*q)))))
            size=float(smooth(0,.03,q)*(1-smooth(.18,.397,q)))
            sizes.append((f,(size,)*3))
        keys(o,'location',poses);keys(o,'scale',sizes)
        o.visible_shadow=False

def fireline(t):
    return travel(t)+hermite([(25,-4.38),(25.421,-1.796),(25.99,.65),(26.34,2.37),(26.95,15.77),(27.5,86.)],t)

def crackle():
    # The tongues of the veneer are individual, stationary slivers. The
    # same front that exposes the grit springs their burnt ends free.
    collection('14B   •   Split oak')
    grain=bpy.data.materials['Quarter-sawn oak   /   tung oil']
    raw=simple('Heartwood',(.523,.187,.039),.071,.501)
    black=simple('Charcoal',(.019,.0054,.0013),.04,.716)
    amber=simple('Coal seam',(1.,.147,.009),.16,.42,5.96)
    bright=simple('Glowing edge',(1.,.443,.063),.1,.427,11.24)
    rng=random.Random(27583)
    r=rng.uniform
    fx=np.arange(F(25)-2,F(27.33),1)
    xp=np.array([fireline((f-1)/fps) for f in fx])
    for first in np.arange(2.,74.,3.):
        vs=[];fs=[];mt=[];rip=[];h=[];axis=[]
        for _ in range(294):
            y=r(1.155,5.58)*rng.choice((-1,1))
            a=abs(abs(y)-.86)
            xx=r(first,first+3.)
            x=xx-.861*a*(1.+.196*a)
            start_of_rule=1.851+.362*smooth(13,36,x)+4.605*smooth(32,52,x)
            if start_of_rule-.032<abs(y)<start_of_rule+.497+.61*smooth(16,51,x):continue
            if x<0:continue
            # A jagged cut edge, splintered at the end. The foot stays
            # on the table and only the delaminating end lifts.
            height=r(.047,.183)
            width=r(.015,.049)
            length=r(.116,.664)
            split=xx+r(-.457,.424)+.29*sin(y*5.)
            dx=r(.119,.325);drift=r(-.11,.11)
            n=len(vs)
            for u,v,b in [(0,-.73,.015),(0,1,.062),(.538,.918,.284),(.811,.751,.583),(1,-.413,1.0),(.532,-1,.482),(.877,.638,.771),(.472,-.12,.122)]:
                vs.append(road(x-length*u,y+width*v+drift*u,-.031))
                h.append(height*b+.012)
                axis.append(dx*u)
                rip.append(split)
            fs.extend([(n+i,n+j,n+k) for i,j,k in [(0,1,7),(1,2,7),(7,2,3),(0,7,5),(7,3,4),(7,4,5),(3,6,4)]])
            main=rng.choices([0,1,2],[3,1,2])[0]
            side=rng.choice([0,1,2,2])
            mt.extend([main,main,main,side,side,rng.choice([2,2,3,1,0]),rng.choice([4,3,1,2])])
        rr=np.array(rip);hh=np.array(h);ax=np.array(axis)
        active=fx[(xp>first-2.01)&(xp<first+6.372)]
        if not len(active):continue
        vv=np.array(vs)
        v=surface('Veneer   /   lifting',vs,fs,grain,when=int(active[0]))
        visible(v,int(active[0]),int(active[-1])+1)
        for m in [raw,black,amber,bright]:v.data.materials.append(m)
        v.data.polygons.foreach_set('material_index',np.array(mt,np.int32))
        v.shape_key_add(name='Flush')
        for f in active:
            step=fireline((f-1)/fps)-rr
            a=smooth(-.946,.621,step)*(1.-smooth(.671,2.231,step))
            p=vv.copy()
            p[:,2]+=(hh+.032)*a
            p[:,0]+=ax*a*(.359+.618*smooth(.017,1.951,step))
            s=v.shape_key_add(name='Delamination %d'%f,from_mix=False)
            s.data.foreach_set('co',p.astype('f').ravel())
            keys(s,'value',[(int(f)-1,0.),(int(f),1.),(int(f)+1,0.)])


def register():
    # A final pair of extension lines picks out the two leading edges.
    # These are the forward extrema of the evaluated front wings measured
    # along the finish straight in the stopped exposure, in metres.
    collection('23B   •   The winning distance')
    m=simple('Gold witness',(1.,.498,.128),.398,.314)
    b=nt.nodes.get('Principled BSDF')
    feed(b,'Emission Color',(1.,.456,.081,1.))
    feed(b,'Emission Strength',cue('Registration',[(39.494,0.),(39.56,3.73),(39.663,10.317),(39.85,6.761),(40.,5.951)]))
    edge1=.8663;edge2=.1375
    y0=-.185
    def p(x,y,z=.029):return road(FINISH+x,y,z)
    def tick(x,y,x1,y1,w=.017):
        length=math.hypot(x1-x,y1-y)
        dx=(y1-y)*w/(2*length);dy=(x-x1)*w/(2*length)
        return [p(x-dx,y-dy),p(x+dx,y+dy),p(x1+dx,y1+dy),p(x1-dx,y1-dy)]
    def mark(vs,t0,t1):
        pts=np.array(vs);base=pts[0].copy()
        o=surface('Datum   /   brass hairline',pts-base,[tuple(range(len(vs)))],m,when=F(t0))
        o.location=base;o.visible_shadow=False
        keys(o,'scale',[(F(t0),(.001,)*3),(F(t1),(1.,)*3)])
    for x,d in [(edge1,1),(edge2,-1)]:
        mark(tick(x,y0-1.328*d,x,y0+.194*d,.018),39.52,39.655)
        verts=[p(x,y0,.032),p(x-.169*d,y0+.05,.032),p(x-.169*d,y0-.05,.032)]
        mark(verts,39.592,39.699)
    mark(tick(edge1,y0,edge2,y0,.019),39.581,39.692)
    mark(tick(edge1,y0,edge1+1.716,y0,.013),39.593,39.716)
    data=bpy.data.curves.new('Margin   /   full scale','FONT')
    data.body='%.2f m'%(edge1-edge2)
    data.align_x='CENTER';data.align_y='CENTER';data.size=.417
    data.space_character=1.025;data.extrude=.0008
    data.materials.append(m)
    ob=link('Winning distance',data,loc=p(edge1+.938,y0+.231,.037))
    ob.rotation_euler.z=tangent(FINISH)
    ob.visible_shadow=False
    visible(ob,F(39.634))
    keys(ob,'scale',[(F(39.631),(.002,)*3),(F(39.692),(.999,)*3)])
