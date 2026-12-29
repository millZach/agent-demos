import bpy, sys, os, pickle, collections, numpy as np, math, mathutils
from mathutils import Vector,Quaternion,Matrix,Euler
from math import sin,cos,pi,radians,atan2
os.chdir('/path/to/pilot')
P=os.path.abspath
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.use_global_undo=False
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene
sc.render.fps=30
N,bones,patches=pickle.load(open('work/model.bin','rb'))
scale=.00215
def pt(p):return Vector((p[0],p[1]-574,822-p[2]))*scale
def vec(v):return Vector((v[0],v[1],-v[2]))*scale
def link(name,data):
    o=bpy.data.objects.new(name,data)
    sc.collection.objects.link(o);return o
obj=link('Elin | Harbour pilot',bpy.data.armatures.new('Tideway • controls'))
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for name,(head,tail,parent) in bones.items():
    eb=obj.data.edit_bones.new(name)
    eb.head=pt(head);eb.tail=pt(tail)
    if parent:
        eb.parent=obj.data.edit_bones[parent]
        if (eb.parent.tail-eb.head).length<.00001:eb.use_connect=True
bpy.ops.object.mode_set(mode='OBJECT')
obj.data.display_type='STICK'
for title,keys,color in [('Expression',['Jaw','Eye'],'THEME04'),('Hands',['Index','Middle','Ring','Little','Thumb'],'THEME03'),('Outfit',['Tail','Glass','Hawser','Whistle','Knot','Wisp','Scarf'],'THEME09'),('Body',[''],'THEME01')]:
    bc=obj.data.collections.new(title)
    for bo in obj.data.bones:
        if not len(bo.collections) and bo.name.startswith(tuple(keys)):
            bc.assign(bo);bo.color.palette=color
mat=bpy.data.materials.new('Salt and ochre • painted PBR')
mat.use_nodes=True
mat.use_backface_culling=False
nodes=mat.node_tree.nodes;connect=mat.node_tree.links.new
pr=nodes.get('Principled BSDF');pr.location=(120,220);nodes.get('Material Output').location=(470,220)
pr.inputs['Specular IOR Level'].default_value=.27
for i,key in enumerate(('Pigment','Surface','Relief')):
    im=bpy.data.images.load(P('work/'+key+'.png'))
    if i:im.colorspace_settings.name='Non-Color'
    im.pack()
    n=nodes.new('ShaderNodeTexImage');n.image=im;n.location=(-665,355-i*316)
    if i==0:connect(n.outputs[0],pr.inputs['Base Color'])
    elif i==1:
        sp=nodes.new('ShaderNodeSeparateColor');sp.location=(-318,80)
        connect(n.outputs[0],sp.inputs[0])
        connect(sp.outputs[1],pr.inputs['Roughness'])
        connect(sp.outputs[2],pr.inputs['Metallic'])
        nt=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
        nt.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
        em=nodes.new('ShaderNodeGroup');em.node_tree=nt;em.location=(-60,340)
        connect(sp.outputs[0],em.inputs['Occlusion'])
    else:
        nm=nodes.new('ShaderNodeNormalMap');nm.location=(-318,-278)
        connect(n.outputs[0],nm.inputs['Color']);connect(nm.outputs[0],pr.inputs['Normal'])
count=0;allmeshes=[];charts={}
for group in sorted(set(p['g'] for p in patches)):
    verts=[];fac=[];uvs=[];ws=[];table={};keys=collections.defaultdict(dict)
    for idx,p in enumerate(patches):
        if p['g']!=group:continue
        nr,nc,_=p['v'].shape;ii=np.zeros((nr,nc),'i')
        for j,r in enumerate(p['v']):
            for i,q in enumerate(r):
                cod=(p['weld'],*(np.round(q*1e4).astype(int)))
                vi=table.get(cod,None)
                if vi is None:
                    vi=len(verts);table[cod]=vi;verts.append(pt(q));ws.append(p['w'][j][i])
                ii[j,i]=vi
                for k,ar in (p['keys'] or {}).items():
                    if np.any(ar[j,i]):keys[k][vi]=vec(ar[j,i])
        charts[idx]=(group,ii)
        u,t=[(o+.5+d/d[-1]*(size-1))/N for o,size,d in zip(p['xy'],p['size'],[p['u'],p['t']])]
        for j in range(nr-1):
            for i in range(nc-1):
                if (j,i) in p['skip']:continue
                f=[];uv=[]
                for b,a in [(j,i),(j+1,i),(j+1,i+1),(j,i+1)]:
                    if ii[b,a] in f:continue
                    f.append(int(ii[b,a]));uv.append([u[a],1-t[b]])
                if len(f)<3:continue
                if p['flip']:f.reverse();uv.reverse()
                fac.append(f);uvs.extend(uv);count+=len(f)-2
    me=bpy.data.meshes.new(group);me.from_pydata(verts,[],fac);me.update()
    assert not me.validate(verbose=True)
    me.polygons.foreach_set('use_smooth',np.ones(len(fac),dtype=bool))
    o=link(group,me);o.parent=obj
    me.materials.append(mat)
    UV=me.uv_layers.new(name='Paint');UV.data.foreach_set('uv',np.array(uvs,'f').ravel())
    if keys:
        o.shape_key_add(name='Basis')
        for k,dx in sorted(keys.items()):
            sk=o.shape_key_add(name=k,from_mix=False);sk.value=0
            for vi,d in dx.items():sk.data[vi].co+=d
    groups={}
    for i,wt in enumerate(ws):
        if isinstance(wt,str):wt={wt:1.}
        assert len(wt)<=4 and abs(sum(wt.values())-1)<.001,wt
        for k,w in wt.items():
            assert k in bones,k
            if k not in groups:groups[k]=o.vertex_groups.new(name=k)
            groups[k].add([i],w,'REPLACE')
    mod=o.modifiers.new('Deform','ARMATURE');mod.object=obj;allmeshes.append(o)
print('TRIANGLES',count,flush=True)
bpy.context.view_layer.update()
if 'ao' in args:exec(open('ao.py').read())
if os.path.exists('walk.py'):exec(open('walk.py').read())
if 'save' in args:exec(open('save.py').read())
if 'view' in args:exec(open('view.py').read())

