"""How strong must a point lamp be to match a sun lamp? And: does the ray length start again behind a Ray Portal?"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds2"]
import bpy, numpy as np, math, look, kit
look.empty(); s = look.setup((64, 64), 32, exr=True, denoise=False); cam = look.camera(); look.aim(cam, kit.look_from((0, -.01, 5), (0, 0, 0), 30))
o = kit.mesh("p", [(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], np.array([[0, 1, 2, 3]]), into=s.collection); m = bpy.data.materials.new("m"); m.use_nodes = True; m.node_tree.nodes.clear(); g = kit.G(m.node_tree)
g.n("ShaderNodeOutputMaterial", {"Surface": g.n("ShaderNodeBsdfDiffuse", {0: (1, 1, 1)})[0]}); o.data.materials.append(m)


def mean(n):
    look.shoot(f"look/worlds2/_{n}.exr"); i = bpy.data.images.load(f"{look.HERE}/look/worlds2/_{n}.exr", check_existing=False); return np.array(i.pixels[:]).reshape(-1, 4)[:, :3].mean()


for kind, e in (("SUN", 1.0), ("POINT", 4 * math.pi * 500 ** 2)):
    d = bpy.data.lights.new("l", kind); d.energy = e; l = bpy.data.objects.new("l", d); l.location = (0, 0, 500); s.collection.objects.link(l); print("CAL", kind, mean(kind)); bpy.data.objects.remove(l)
# portal at z = 2 sends rays to x = 1000, z = 3 above a second floor whose colour is the ray length / 10
m2 = bpy.data.materials.new("m2"); m2.use_nodes = True; m2.node_tree.nodes.clear(); g = kit.G(m2.node_tree); lp = g.n("ShaderNodeLightPath"); g.n("ShaderNodeOutputMaterial", {"Surface": g.glow(g.xyz(lp["Ray Length"] / 10.0, lp["Is Camera Ray"], g.n("ShaderNodeCameraData")["View Distance"] / 10000.0), 1.0)})
kit.mesh("q", [(991, -9, 0), (1009, -9, 0), (1009, 9, 0), (991, 9, 0)], np.array([[0, 1, 2, 3]]), m2, into=s.collection)
m3 = bpy.data.materials.new("m3"); m3.use_nodes = True; m3.node_tree.nodes.clear(); g = kit.G(m3.node_tree); g.n("ShaderNodeOutputMaterial", {"Surface": g.n("ShaderNodeBsdfRayPortal", {"Position": g.here() + (1000, 0, 1)})[0]})
kit.mesh("r", [(-9, -9, 2), (9, -9, 2), (9, 9, 2), (-9, 9, 2)], np.array([[0, 1, 2, 3]]), m3, into=s.collection); mean("portal"); i = bpy.data.images[-1]
for i in bpy.data.images:
    if "portal" in i.name: print("PORTAL ray length/10, camera ray, view distance/10000:", np.array(i.pixels[:]).reshape(-1, 4).mean(0))
