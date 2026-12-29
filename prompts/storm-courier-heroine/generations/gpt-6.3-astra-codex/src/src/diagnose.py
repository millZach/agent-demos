from mathutils.bvhtree import BVHTree
from collections import defaultdict
import numpy as np
def analyze():
    print('*** clearance ***')
    for frame in range(1,34):
        scene.frame_set(frame)
        deps=bpy.context.evaluated_depsgraph_get()
        data={int(ob.name[:2]):ob.evaluated_get(deps) for ob in obs if not ob.name.startswith('Ink')}
        tree={}
        def collision(k,q):
            for i in (q,k):
                if i not in tree:tree[i]=BVHTree.FromObject(data[i],deps)
            return len(tree[k].overlap(tree[q]))
        groups=[(5,9),(5,10),(5,21),(12,20),(14,20),(13,20),(14,15),(13,15),(14,16),(13,16),(12,15),(20,15),(21,9),(21,10),(21,8),(8,15),(6,4)]
        counts=' '.join(f'{i}/{j}={c}' for i,j in groups if (c:=collision(i,j)))
        xyz=np.array([v.co[:] for v in data[18].data.vertices])/scale
        floor=[round(xyz[:len(xyz)//2,2].min(),2),round(xyz[len(xyz)//2:,2].min(),2)]
        toe=[round(xyz[:len(xyz)//2,1].min(),2),round(xyz[len(xyz)//2:,1].min(),2)]
        print('Frame',frame,'ground',*floor,'toe',*toe,counts)
    scene.frame_set(1)
analyze()
for frame in [1,5,9,13,17,21,25,29]:
    scene.frame_set(frame)
    deps=bpy.context.evaluated_depsgraph_get()
    data={int(ob.name[:2]):ob.evaluated_get(deps) for ob in obs if not ob.name.startswith('Ink')}
    def cloud(i):
        a=np.array([v.co[:] for v in data[i].data.vertices])/scale
        a[:,2]=866-a[:,2]
        return a
    print('pose',frame)
    for i in [12,13,14,15,16,20]:
        a=cloud(i);x,y,t=a.T
        if i==12:a=a[t>369]
        if i==15:a=a[(t>383)&(t<471)]
        def rng(q):
            return ' '.join(str(round(k)) for k in [q[:,0].min(),q[:,0].max(),q[:,1].mean()]) if len(q) else '0'
        print(i,rng(a[a[:,0]<0]),rng(a[a[:,0]>0]))
    v=cloud(15)
    # penetration between neighbouring trouser legs
    def lowerleg(s):
        faces=[list(f.vertices) for f in data[15].data.polygons if all(s*data[15].data.vertices[vtx].undeformed_co.x>0 for vtx in f.vertices)]
        return BVHTree.FromPolygons(v,faces)
    def legside(s):
        ob=next(o for o in obs if o.name.startswith('15 '))
        faces=[list(f.vertices) for f in ob.data.polygons if all(s*ob.data.vertices[vtx].co.x>.002 for vtx in f.vertices)]
        return BVHTree.FromPolygons(v,faces)
    a=legside(-1);b=legside(1)
    print('trouser overlap',len(a.overlap(b)))
scene.frame_set(1)
