from mathutils.bvhtree import BVHTree
from collections import Counter
from itertools import combinations
def checkhand(frames,ac=handsclip,verbose=False):
    actionswitch(ac)
    ob=allobs[-1];deps=bpy.context.evaluated_depsgraph_get()
    for fr in frames:
        scene.frame_set(fr)
        e=ob.evaluated_get(deps);m=e.data
        m.calc_loop_triangles()
        nv=len(m.vertices)//2
        pts=[v.co/S for v in m.vertices[:nv]]
        tris=[list(f.vertices) for f in m.loop_triangles if max(f.vertices)<nv]
        def which(t):
            i=max(t)
            if i<=342:return 'Palm'
            return ['Little','Ring','Middle','Index','Thumb'][(i-343)//88]+str((i-343)%88//8)
        bvh=BVHTree.FromPolygons(pts,tris,all_triangles=True)
        c=Counter()
        for i,j in bvh.overlap(bvh):
            if i<j and not set(tris[i])&set(tris[j]):c[which(tris[i]),which(tris[j])]+=1
            if i<j and fr==61 and not set(tris[i])&set(tris[j]):print(tris[i],tris[j])
        if verbose:print('frame',fr,sum(c.values()),'contacts',c.most_common(8))
        else:print('frame',fr,sum(c.values()),'contacts',Counter([str(i[:3])+str(j[:3]) for i,j in c]).most_common(4))
        if verbose and fr in (1,21,41,61):
            H=rig.pose.bones['Hand.L'];R=H.matrix.to_3x3()@H.bone.matrix_local.to_3x3().transposed()@C@Matrix(handdata['Q'])
            for k in ('Thumb','Middle','Index','Little'):
                print(k,[tuple(round(x,1) for x in R.transposed()@(p-H.head)/S) for p in [rig.pose.bones[k+'1.L'].head]+[rig.pose.bones[k+str(j)+'.L'].tail for j in range(1,4)]])
checkhand([1,*range(14,22),*range(34,42),*range(54,62)],verbose=True)

