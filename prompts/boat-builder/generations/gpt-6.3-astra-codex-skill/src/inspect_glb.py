import os,sys,bpy,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,os.getcwd())
from studio import *
from mathutils.bvhtree import BVHTree
from collections import Counter
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.fps=24
fn=args.pop(0)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(fn))
arm=next(o for o in sc.objects if o.type=='ARMATURE');ar=arm.data;pb=arm.pose.bones
print('Imported',[(a.name,list(a.frame_range)) for a in bpy.data.actions],flush=True)
def bind(act=None,fr=1):
    ar.pose_position='POSE' if act else 'REST'
    if act:
        arm.animation_data_create()
        a=next(a for a in bpy.data.actions if act in a.name)
        arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
        sc.frame_set(int(fr+a.frame_range[0]-1))
    bpy.context.view_layer.update()
def world(ob):
    dg=bpy.context.evaluated_depsgraph_get()
    e=ob.evaluated_get(dg);m=e.to_mesh();v=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',v.ravel())
    mat=np.asarray(e.matrix_world)
    v=v@mat[:3,:3].T+mat[:3,3];e.to_mesh_clear()
    return v
def contact():
    meshes=[o for o in sc.objects if o.type=='MESH' and 'Icosphere' not in o.name]
    F={}
    for ob in meshes:
        ob.data.calc_loop_triangles();t=np.empty((len(ob.data.loop_triangles),3),'i');ob.data.loop_triangles.foreach_get('vertices',t.ravel())
        F[ob.name]=t
    def locate(fr):
        P={o.name:world(o) for o in meshes}
        trees={k:BVHTree.FromPolygons(p.tolist(),F[k].tolist(),all_triangles=True) for k,p in P.items()}
        c={};pts={}
        for i,x in enumerate(P):
            for j,y in enumerate(P):
                if i>=j:continue
                test=trees[x].overlap(trees[y])
                if test:
                    q=P[x][F[x][[e[0] for e in test]]].mean(axis=(0,1))
                    c[x,y]=len(test)
                    pts[x,y]=np.round(q/[S,S,-S]+[0,604,784],1)
        return c,pts
    bind();r,q=locate(0)
    print('REST')
    for k,v in sorted(r.items(),key=lambda i:-i[1]):print(k,v,q[k])
    for a in bpy.data.actions:
        out={}
        for f in range(1,int(a.frame_range[1]-a.frame_range[0])+2,1 if 'Hands' not in a.name else 4):
            bind(a.name,f);c,q=locate(f)
            for k,v in c.items():
                if v <= r.get(k,0)+2:continue
                out.setdefault(k,[]).append((v,f,q[k]))
        print('POSE',a.name)
        for k,v in sorted(out.items(),key=lambda i:-max(q[0] for q in i[1])):
            q=max(v,key=lambda i:i[0])
            print(k,'rest',r.get(k,0),'worst',q[0],'frame',q[1],q[2],'count',len(v))
def pose(label):
    k,v=label.split('_');name={'w':'Walk','h':'Hands','s':'Test','r':None}[k[0]];f=int(k[1:])
    bind(name,f)
    if v[0] in 'pr':
        side='L' if v[0]=='p' else 'R'
        p=pb['Hand.'+side];C=arm.matrix_world @ p.head.lerp(p.tail,.92)
        # Centre on the palm and finger arc. Keep the mallet outside the portrait.
        yaw=float(v[1:])
        if name=='Hands' and f in (1,21,41):
            C.x+=(1 if side=='L' else -1)*S*(7 if f==41 else 5.8 if f==1 else 3.3)
        C.z-=S*(11 if f==1 else 2)
        snap(label,C,137 if f==1 else 127,yaw,0,455,554)
    elif v.startswith('eye'):
        c=arm.matrix_world@((pb['Eye.L'].head+pb['Eye.R'].head)/2)
        snap(label,c+Vector((0,-.017,-.014)),114,float(v[3:]),0,490,504)
    elif v[0]=='t':snap(label,pt((0,587,359)),317,float(v[1:]),6,760,580)
    else:snap(label,pt((0,604,405)),823,float(v),0,465,728)
if 'native' in args:exec(compile(open('crossing.py').read(),'crossing.py','exec'))
if 'contact' in args:contact()
if 'render' in args:
    studio('even' not in args)
    for k in args[args.index('render')+1:]:
        if '_' in k:pose(k)
        else:bind();shot(k)
