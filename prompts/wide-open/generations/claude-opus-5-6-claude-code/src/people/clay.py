"""Grey clay pictures of npz meshes. tools/b light people/clay.py -- in.npz out.jpg view [zoom ...]   npz: v0 f0 k0, v1 ..."""
import sys, math; sys.path[:0] = ["/root/work/wideopen/src"]
import bpy, numpy as np, look


def mesh(name, V, F, k=None, mats=None, smooth=True, loc=(0, 0, 0)):
    m = bpy.data.meshes.new(name); F = np.asarray(F); m.vertices.add(len(V)); m.vertices.foreach_set("co", np.asarray(V, np.float32).ravel()); m.loops.add(F.size); m.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); m.polygons.add(len(F)); m.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1], dtype=np.int32)); m.update(calc_edges=True)
    if smooth:
        m.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    if mats:
        for x in mats:
            m.materials.append(x)
        if k is not None:
            m.polygons.foreach_set("material_index", np.asarray(k)[F[:, 0]].astype(np.int32))
    o = bpy.data.objects.new(name, m); o.location = loc; bpy.context.scene.collection.objects.link(o); return o


def clay(name, c, r=.55):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m


def light(sun=(50, -35), fill=.5):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .6, .7, 1); w.node_tree.nodes["Background"].inputs[1].default_value = fill; s = bpy.data.lights.new("s", "SUN"); s.energy = 3.2; s.angle = .06; o = bpy.data.objects.new("s", s); o.rotation_euler = (math.radians(sun[0]), 0, math.radians(sun[1])); bpy.context.scene.collection.objects.link(o)


def cam_at(c, pos, target, fov):
    import mathutils
    d = mathutils.Vector(target) - mathutils.Vector(pos); c.location = pos; c.rotation_quaternion = d.to_track_quat("-Z", "Y"); c.data.lens = 18 / math.tan(math.radians(fov) / 2)


if __name__ == "__main__":
    a = look.args(); d = np.load(a[0]); look.empty(); mats = [clay("skin", (.50, .36, .28)), clay("hair", (.06, .045, .04)), clay("shirt", (.62, .58, .5), .8), clay("trousers", (.22, .25, .3), .8), clay("eye", (.05, .03, .02), .1)]; n = sum(1 for k in d.files if k.startswith("v")); x = 0
    for i in range(n):
        V = d[f"v{i}"]; x += np.ptp(V[:, 0]) * .5 + .12; mesh(f"o{i}", V, d[f"f{i}"], d[f"k{i}"], mats, loc=(x, 0, 0)); x += np.ptp(V[:, 0]) * .5
    bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(clay("floor", (.3, .3, .3))); light(); s = look.setup((1600, 640), 24); c = look.camera(); mid = x / 2
    for v in a[2].split(","):
        y = math.radians(float(v)); r = float(a[3]) if len(a) > 3 else x * .85 + 1.0; mid = float(a[4]) if len(a) > 4 else x / 2; zz = float(a[5]) if len(a) > 5 else .82; cam_at(c, (mid + r * math.sin(y), r * math.cos(y), zz + .15), (mid, 0, zz), float(a[6]) if len(a) > 6 else 62); look.shoot(a[1].replace(".jpg", f"_{v}.jpg"))
