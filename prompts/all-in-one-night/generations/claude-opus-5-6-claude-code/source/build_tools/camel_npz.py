import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
W = "/root/work/christmas/w_desert/"; clean(); bpy.ops.import_scene.gltf(filepath=W + "obj/44ef2ea4b50a49e395e5e3ebbdc99f98.glb"); bpy.context.view_layer.update(); best = 0
for o in list(bpy.data.objects):          # welded islands of the camel; the last mesh wins, as in the first build
    if o.type == "MESH":
        V = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); E = np.array([e.vertices[:] for e in o.data.edges]); _, inv = np.unique(np.round(V, 4), axis=0, return_inverse=True); inv = inv.ravel(); p = np.arange(inv.max() + 1)
        def find(a):
            while p[a] != a: p[a] = p[p[a]]; a = p[a]
            return a
        for a, b in inv[E]: p[find(a)] = find(b)
        lab = np.array([find(i) for i in inv]); c = np.unique(lab, return_counts=True)[1]; np.savez(W + "camel.npz", V=V, lab=lab)
assert 6092 in c and 3475 in c, sorted(c)[-8:]; print("CAMEL ok")
