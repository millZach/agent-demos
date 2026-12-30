# This file runs inside Blender via build.py.
import ctypes
from collections import defaultdict
import numpy as np
def rigid_cull(objects):
    fn=ctypes.CDLL(os.path.abspath('work/visibility.so')).visibility
    ptr=ctypes.c_void_p
    fn.argtypes=[ctypes.c_int,ctypes.c_int,ptr,ptr,ctypes.c_int,ctypes.c_int,ctypes.c_float,ptr];fn.restype=None
    ids={};pts=[];faces=[];owners=[];cut=defaultdict(set)
    for ob in objects[:2]:
        m=ob.data;m.calc_loop_triangles()
        offset=len(pts)
        pts.extend([v.co[:] for v in m.vertices])
        for tri in m.loop_triangles:
            faces.append([k+offset for k in tri.vertices]);owners.append((ob.name,tri.polygon_index))
    pts=np.array(pts,np.float32);faces=np.array(faces,np.int32)
    pts-=(pts.max(0)+pts.min(0))/2
    seen=np.zeros(len(faces)+1,np.int32)
    fn(len(pts),len(faces),pts.ctypes.data,faces.ctypes.data,360,740,float(np.linalg.norm(pts,axis=1).max()),seen.ctypes.data)
    # keep one ring around any visible edge, including narrow slivers
    vis=seen[:-1].astype(bool)
    exposed=np.zeros(len(pts),bool);exposed[faces[vis].ravel()]=True
    guard=exposed[faces].sum(axis=1)>=2
    preserve={owner for owner,v in zip(owners,vis|guard) if v}
    for owner in set(owners)-preserve:cut[owner[0]].add(owner[1])
    print('Visible rigid tris',vis.sum(),'of',len(vis),'culled',sum(k not in preserve for k in owners),flush=True)
    return cut
def prepare():
    # Combine game pieces. Only the original sculptable version is kept in the .blend.
    removed=rigid_cull(allobs)
    verts=[];polys=[];uvfull=[];group=defaultdict(list)
    for ob,(name,vs,ff,uvs,ww) in zip(allobs,obj):
        ob.select_set(False)
        keep=[j for j in range(len(ff)) if j not in removed[name]]
        used=sorted({j for i in keep for j in ff[i]})
        indices={v:len(verts)+i for i,v in enumerate(used)}
        for j in used:
            verts.append(world(vs[j]))
            for k,w in ww[j].items():group[k].append((indices[j],w))
        for i in keep:
            polys.append([indices[k] for k in ff[i][::-1]])
            uvfull.extend([c for pair in uvs[i][::-1] for c in pair])
    geo=bpy.data.meshes.new('Kite')
    geo.from_pydata(verts,[],polys);geo.update()
    attr=geo.uv_layers.new(name='Paint')
    attr.data.foreach_set('uv',uvfull)
    for p in geo.polygons:p.use_smooth=True
    assert not geo.validate()
    print('Game model',len(verts),'points',sum(len(p)-2 for p in polys),'tris')
    ob=bpy.data.objects.new('Flyer',geo);scene.collection.objects.link(ob)
    for k,pairs in group.items():
        grp=ob.vertex_groups.new(name=k)
        for i,w in pairs:grp.add([i],w,'REPLACE')
    geo.materials.append(mat)
    ob.parent=rig
    ob.modifiers.new('Skin','ARMATURE').object=rig
    ob.select_set(True);rig.select_set(True)
    return ob
def finish(ob):
    geo=ob.data
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.meshes.remove(geo)

