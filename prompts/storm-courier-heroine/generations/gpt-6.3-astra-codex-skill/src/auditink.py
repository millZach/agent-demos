from mathutils.bvhtree import BVHTree
bvh=BVHTree.FromPolygons([v.co for v in obs[0].data.vertices],[p.vertices[:] for p in obs[0].data.polygons])
for o in [obs[0],obs[-1]]:
 print(o, [(tuple(round(c*480,1) for c in v.co),tuple(round(c,2) for c in v.normal),round(bvh.find_nearest(v.co)[-1]*480,2)) for v in list(o.data.vertices)[:1200] if 707<=v.co.z*480<=798 and abs(v.co.x*480)<7 and v.co.y<0][:14])
