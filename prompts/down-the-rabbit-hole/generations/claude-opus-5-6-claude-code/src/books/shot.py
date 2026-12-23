"""Close look in a bookcase bay, wide lens like the film's.  bl shot.py blend out.png rows(comma, bottom to top) camx,camy,camz tx,ty,tz lens WxH spp"""
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
blend, out, rows = a[0], a[1], a[2].split(','); cam, tgt = [Vector(map(float, a[i].split(','))) for i in (3, 4)]; lens = float(a[5]); W, H = map(int, a[6].split('x')); spp = int(a[7])
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
with bpy.data.libraries.load(blend) as (s, d): d.collections = [c for c in s.collections if any(c in r.split('+') for r in rows)]
C = {c.name: c for c in d.collections}
def ext(c): V = [o.matrix_world @ Vector(v) for o in c.all_objects for v in o.bound_box]; return [min(v[i] for v in V) for i in range(3)], [max(v[i] for v in V) for i in range(3)]
m = bpy.data.materials.new('w'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .5
t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load('/root/work/alice/tex/dark_wood/dark_wood_diff_2k.jpg'); mp = m.node_tree.nodes.new('ShaderNodeMapping'); tc = m.node_tree.nodes.new('ShaderNodeTexCoord'); t.projection = 'BOX'
mp.inputs['Scale'].default_value = (1, 1, 1); m.node_tree.links.new(tc.outputs['Object'], mp.inputs[0]); m.node_tree.links.new(mp.outputs[0], t.inputs[0]); m.node_tree.links.new(t.outputs[0], b.inputs[0])
def box(x0, x1, y0, y1, z0, z1):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.data.transform(__import__('mathutils').Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1))); o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); o.data.materials.append(m)
    q = o.modifiers.new('b', 'BEVEL'); q.width = .003; q.segments = 2
z = 0; wid = 0
for r in rows:
    ex = [ext(C[n]) for n in r.split('+')]; tot = sum(e[1][0] - e[0][0] for e in ex); wid = max(wid, tot); x = -tot / 2
    for n, e in zip(r.split('+'), ex):
        o = bpy.data.objects.new(n, None); o.instance_type = 'COLLECTION'; o.instance_collection = C[n]; o.location = (x - e[0][0], -.13 - e[0][1], z); x += e[1][0] - e[0][0]; sc.collection.objects.link(o)
    hh = max(e[1][2] for e in ex); box(-wid / 2 - .1, wid / 2 + .1, -.145, .16, z - .022, z); z += hh + .055
box(-wid / 2 - .1, wid / 2 + .1, -.145, .16, z - .022, z); box(-wid / 2 - .1, wid / 2 + .1, .15, .17, -.02, z)
for s in (-1, 1): box(s * wid / 2 + (0 if s > 0 else -.025), s * wid / 2 + (.025 if s > 0 else 0), -.15, .16, -.02, z)
def L(loc, size, p, col):
    l = bpy.data.lights.new('l', 'AREA'); l.size = size; l.energy = p; l.color = col; o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (tgt - o.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
L(cam + Vector((-.75, .15, .45)), .07, 16, (1, .62, .30)); L(cam + Vector((1.6, -.2, .9)), .12, 20, (1, .64, .34)); L(cam + Vector((0, -1.5, -.6)), 1.5, 4, (.75, .85, 1))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.012, .012, .014, 1)
c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; c.lens = lens; c.clip_start = .01; co.location = cam; co.rotation_euler = (tgt - cam).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = spp; cy.use_denoising = True; cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.sample_clamp_indirect = 4
if os.environ.get('CUDA_VISIBLE_DEVICES'):
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for q in p.devices: q.use = q.type == 'OPTIX'
    cy.device = 'GPU'
sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
