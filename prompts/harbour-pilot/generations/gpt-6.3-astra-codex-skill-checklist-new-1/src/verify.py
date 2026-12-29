import bpy,sys,os,math,mathutils,numpy as np
from mathutils import Vector,Quaternion,Matrix,Euler
from math import sin,cos,pi,radians
os.chdir('/path/to/pilot')
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.fps=30
base=args[0]
if base.endswith('.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(base))
    sc=bpy.context.scene
else:bpy.ops.import_scene.gltf(filepath=os.path.abspath(base))
obj=next(o for o in sc.objects if o.type=='ARMATURE')
meshes=[o for o in sc.objects if o.type=='MESH' and o.name!='Icosphere']
scale=.00215
def pt(p):return Vector((p[0],p[1]-574,822-p[2]))*scale
def link(name,data):
    o=bpy.data.objects.new(name,data);sc.collection.objects.link(o);return o
def anim(title):
    a=next(a for a in bpy.data.actions if title in a.name)
    obj.animation_data_create();obj.animation_data.action=a;obj.animation_data.action_slot=a.slots[0]
    return a.frame_range[0]
def at(k):sc.frame_set(round(f0+k))
def points(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    p=np.empty(len(e.data.vertices)*3,'f');e.data.vertices.foreach_get('co',p)
    w=np.array(e.matrix_world)
    return (p.reshape(-1,3)@w[:3,:3].T+w[:3,3])/scale
print('Verify',len(obj.data.bones),len(meshes),sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshes),'triangles',[(a.name,tuple(a.frame_range)) for a in bpy.data.actions])
print('Embedded',[(i.name,i.size[:],bool(i.packed_file)) for i in bpy.data.images if i.type=='IMAGE'])
for o in meshes:
    missing=[v.index for v in o.data.vertices if abs(sum(g.weight for g in v.groups)-1)>.001]
    print(o.name,len(o.data.vertices),'verts,',len(missing),'unweighted',max(len(v.groups) for v in o.data.vertices),'influences',len(o.data.uv_layers),'uvs')
f0=anim('Walk')
if 'measure' in args:
    at(0);loop=[points(o) for o in meshes];at(32)
    print('Loop max error (mm)',max(np.max(abs(points(o)-p))*scale*1000 for o,p in zip(meshes,loop)))
    boot=next(o for o in meshes if 'boot' in o.name.lower() or 'Outfit' in o.name)
    hand=next(o for o in meshes if 'ands' in o.name or 'Outfit' in o.name)
    obj.data.pose_position='REST';bpy.context.view_layer.update()
    rt=points(boot);ht=points(hand)
    bid=rt[:,2]<150
    hid=np.array([hand.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name.startswith(('Hand','Index','Middle','Little','Thumb','Ring')) for v in hand.data.vertices])
    rt=rt[bid];ht=ht[hid]
    obj.data.pose_position='POSE'
    for k in range(33):
        at(k);bp=points(boot)[bid]
        hp=points(hand)[hid]
        print(k,'Sole',*[round(bp[rt[:,0]*s>0,2].min(),2) for s in (1,-1)],'Heel/toe',*[round(bp[np.logical_and(rt[:,2]<1,rt[:,0]>0)&((rt[:,1]+20)*s>0),2].min(),2) for s in (1,-1)],'Y',round(bp[(rt[:,0]>0)&(rt[:,2]<1),1].mean(),3),'inside hand',*[round(np.min(s*hp[ht[:,0]*s>0,0]),2) for s in (1,-1)])
if 'view' in args:exec(open('view.py').read())

