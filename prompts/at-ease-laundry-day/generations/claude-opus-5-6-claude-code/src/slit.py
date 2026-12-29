"""Is there a hole in the sock? Rays from the film camera straight through the hanging sock: a ray that meets
the leg's box but no yarn shows a gap."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, kit, sock
from mathutils import Vector
from kit import V
a = sys.argv[sys.argv.index('--') + 1:]
sc = kit.fresh(); kit.use_gpu(sc)
P = np.load('/work/atease/sock/hang.npz')['P'][-1]
sock.knit(P, 'sock', .55)
kit.shoot if hasattr(kit, 'shoot') else None
w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.7, .85, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.
for i, cam in enumerate([(1.15, -2., .15), (.0, -2.3, .05), (1.1, -1.9, .5)]):
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); sc.collection.objects.link(o)
    o.location = cam; o.rotation_euler = (Vector((0, 0, -.2)) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); c.lens = 150; sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = 700, 800; sc.cycles.samples = 24; sc.cycles.use_denoising = True
    sc.render.filepath = f'/work/atease/tmp/slit{i}.png'; bpy.ops.render.render(write_still=True)
print('P', P.shape, P.min(0), P.max(0))
