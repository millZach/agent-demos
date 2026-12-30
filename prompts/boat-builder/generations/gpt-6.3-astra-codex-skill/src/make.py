import sys,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0]=[os.getcwd(),os.path.abspath('mesh-wizard/head'),os.path.abspath('mesh-wizard/hands')]
import bpy,math,pickle,json, numpy as np
from mathutils import Vector,Matrix,Euler,Quaternion
from portrait import fit,head
import hands
from studio import S,pt,studio,shot,snap
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.fps=24;sc.frame_start=1;sc.frame_end=24;sc.unit_settings.system='METRIC'
args=sys.argv[sys.argv.index('--')+1:]
B,O=pickle.load(open('tmp/pattern.pkl','rb'))
atlas=json.load(open('tex/atlas.json')) if os.path.exists('tex/atlas.json') else {}
def texture(M,stem,suffix='',data=False):
    tree=M.node_tree
    im=bpy.data.images.load(os.path.abspath('tex/'+stem+suffix+'.png'),check_existing=True)
    tex=tree.nodes.new('ShaderNodeTexImage');tex.image=im
    if data:im.colorspace_settings.name='Non-Color'
    return tex
def newmat(name,stem,rough=.65,strength=1,adjust=1.):
    M=bpy.data.materials.new(name);M.use_nodes=True
    tr=M.node_tree;n=tr.nodes;link=tr.links.new
    bs=n.get('Principled BSDF');bs.location=(80,300);n.get('Material Output').location=(490,305)
    col=texture(M,stem);col.location=(-790,560)
    link(col.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=rough
    if stem in ['Wave','Face','Hands','Arms']:bs.inputs['Specular IOR Level'].default_value=.235
    if os.path.exists('tex/'+stem+'.n.png'):
        tn=texture(M,stem,'.n',True);tn.location=(-790,-90)
        nt=n.new('ShaderNodeNormalMap');nt.location=(-275,-250);nt.inputs[0].default_value=strength
        link(tn.outputs[0],nt.inputs['Color']);link(nt.outputs[0],bs.inputs['Normal'])
    if os.path.exists('tex/'+stem+'.o.png'):
        orm=texture(M,stem,'.o',True);orm.location=(-790,225)
        sep=n.new('ShaderNodeSeparateColor');sep.location=(-476,212)
        link(orm.outputs[0],sep.inputs[0]);link(sep.outputs['Green'],bs.inputs['Roughness']);link(sep.outputs['Blue'],bs.inputs['Metallic'])
        grp=bpy.data.node_groups.get('glTF Material Output')
        if not grp:
            grp=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree');grp.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
        oc=n.new('ShaderNodeGroup');oc.node_tree=grp;oc.location=(-214,492);link(sep.outputs['Red'],oc.inputs['Occlusion'])
    n.active=col;return M
mats={'wave':newmat('01  |  Chestnut','Wave',strength=.8)}
mats['roots']=mats['tie']=mats['wave']
if atlas:mats['cloth']=newmat('06  |  Sail loft','Work')
ar=bpy.data.armatures.new('Shipwright');arm=bpy.data.objects.new('Shipwright',ar);sc.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm;arm.select_set(True);ar.display_type='STICK'
bpy.ops.object.mode_set(mode='EDIT')
for n,(p,q,parent,z) in B.items():
    b=ar.edit_bones.new(n);b.head=pt(p);b.tail=pt(q)
    if z:b.align_roll(Vector(z))
    if parent:b.parent=ar.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
for name,(V,F,W,T,uv,ss) in O.items():
    me=bpy.data.meshes.new(name)
    xyz=(V-[0,604,784])*[S,S,-S];me.from_pydata(xyz.tolist(),[],F)
    ids={};ix=[];alluv=[]
    for tile,q in zip(T,uv):
        key='cloth' if tile in atlas else tile
        m=mats[key]
        if m.name not in ids:ids[m.name]=len(ids);me.materials.append(m)
        ix.append(ids[m.name]);x,y,w,h=atlas.get(tile,[0,0,1,1]);alluv.extend((x+u*w,1.-(y+v*h)) for u,v in q)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(alluv,'f').ravel());me.polygons.foreach_set('material_index',np.array(ix,'i'));me.polygons.foreach_set('use_smooth',np.array(ss,'?'))
    ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob)
    groups={}
    for i,ww in enumerate(W):
        for k,f in ({ww:1} if isinstance(ww,str) else ww).items():
            assert k in ar.bones,k
            if k not in groups:groups[k]=ob.vertex_groups.new(name=k)
            groups[k].add([i],float(f),'REPLACE')
    ob.parent=arm;ob.modifiers.new('Rig','ARMATURE').object=arm
H=fit()
face,eyes=head.add(H,pt((0,568.8,64)),44.6*S,arm,name='Portrait')
face.data.materials.append(newmat('02  |  Sun and salt','Face',strength=.9))
eyes.data.materials.append(newmat('03  |  Umber','Gaze',rough=.185))
handmat=newmat('04  |  Hands','Hands',strength=.95)
armmat=newmat('05  |  Forearms','Arms',strength=.95)
for s,sg in [('L',1),('R',-1)]:
    el,wr=[pt(p) for p in B['Forearm.'+s][:2]]
    ob=hands.add(s,wr,(.39*sg,-.208,-.912),(-.08*sg,-1,.02),85.5*S,armature=arm,hand_bone='Hand.'+s,forearm_bone='Forearm.'+s,shape=.36,finger_length=1.019,finger_width=1.071,smooth=True,elbow=el,arm_to=1.16,arm_width=1.56,arm_roll=2,name='Hand and forearm.'+s)
    ob.data.materials.append(handmat);ob.data.materials.append(armmat)
    if sg==1:
        vs=np.array([tuple(v.co) for v in ob.data.vertices])/np.array([S,S,-S])+[0,604,784]
        print('RING',vs[-40:].min(0),vs[-40:].max(0),'BOUNDS',vs.min(0),vs.max(0))
    g=ob.vertex_groups.new(name='UpperArm.'+s)
    for v in ob.data.vertices:
        t=(v.co-wr).dot(el-wr)/(wr-el).length_squared
        if t>.81:
            r=min(1,max(0,(t-.81)/.36));r=r*r*(3-2*r)
            for q in v.groups:q.weight*=1-r
            g.add([v.index],r,'REPLACE')
exec(compile(open('relax.py').read(),'relax.py','exec'))
print('TOTAL',sum(len(p.vertices)-2 for ob in sc.objects if ob.type=='MESH' for p in ob.data.polygons),flush=True)
if os.path.exists('motion.py') and 'rest' not in args:
    exec(compile(open('motion.py').read(),'motion.py','exec'))
if os.path.exists('save.py') and 'save' in args:exec(compile(open('save.py').read(),'save.py','exec'))
if 'render' in args:
    studio('even' not in args)
    for k in args[args.index('render')+1:]:shot(k)
