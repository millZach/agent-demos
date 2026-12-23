"""Contact sheet of one asset file in lamplight like the film's.
bl look.py assets/<fam>.blend out/<fam>/sheet.png [--only a,b] [--res 1600x900] [--spp 96] [--cols N]
         [--yaw deg] [--pitch deg] [--lens 50] [--zoom 1.0] [--day]
Each asset collection is laid out on a grid (scaled only by camera distance, never resized) and shot in one picture,
or with --only <one asset> it fills the frame.
"""
import bpy, sys, os, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
blend, out = argv[0], argv[1]


def opt(n, d=None):
    return argv[argv.index(n) + 1] if n in argv else d


only = opt('--only'); only = only.split(',') if only else None
W, H = map(int, opt('--res', '1600x900').split('x'))
spp = int(opt('--spp', '96'))
yaw = math.radians(float(opt('--yaw', '18'))); pitch = math.radians(float(opt('--pitch', '8')))
lens = float(opt('--lens', '50')); zoom = float(opt('--zoom', '1.0'))
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
with bpy.data.libraries.load(os.path.abspath(blend), link=False) as (src, dst):
    dst.collections = [c for c in src.collections if (not only or c in only)]
cols = [c for c in dst.collections if c and c.objects]
# keep only top collections (not children of others)
kids = {k.name for c in cols for k in c.children}
cols = [c for c in cols if c.name not in kids]


def bounds(c):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in c.all_objects:
        if o.type in {'MESH', 'CURVE', 'CURVES', 'FONT', 'SURFACE'} and not o.hide_render:
            for v in o.bound_box:
                w = o.matrix_world @ Vector(v)
                for i in range(3):
                    lo[i] = min(lo[i], w[i]); hi[i] = max(hi[i], w[i])
    return lo, hi


for c in cols:
    sc.collection.children.link(c)
bpy.context.view_layer.update()
B = {c.name: bounds(c) for c in cols}
for c in cols:
    sc.collection.children.unlink(c)
cols = [c for c in cols if B[c.name][0].x < 1e8]
cols.sort(key=lambda c: B[c.name][1].z - B[c.name][0].z)
n = len(cols)
tot = sum((B[c.name][1].x - B[c.name][0].x) * (B[c.name][1].z - B[c.name][0].z) for c in cols)
ncol = int(opt('--cols', '0')) or 0
rowW = max(max(B[c.name][1].x - B[c.name][0].x for c in cols), math.sqrt(tot * W / H) * 1.15)
rows = []; cur = []; x = 0
for c in cols:
    lo, hi = B[c.name]; w = hi.x - lo.x
    if cur and ((ncol and len(cur) >= ncol) or (not ncol and x + w > rowW)):
        rows.append(cur); cur = []; x = 0
    cur.append(c); x += w * 1.12 + 0.02
rows.append(cur)
z = 0; mx = 0; allx = []
for r in rows:
    h = max(B[c.name][1].z - B[c.name][0].z for c in r)
    x = 0
    for c in r:
        lo, hi = B[c.name]
        e = bpy.data.objects.new('I_' + c.name, None); e.instance_type = 'COLLECTION'; e.instance_collection = c
        e.location = (x - lo.x, 0, z - lo.z); sc.collection.objects.link(e)
        x += (hi.x - lo.x) * 1.12 + 0.02
    allx.append((r, x)); mx = max(mx, x)
    # a plain shelf board under each row
    if n > 1:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z - 0.012)); b = bpy.context.object
        dep = max(0.15, max(B[c.name][1].y - B[c.name][0].y for c in r) * 1.3)
        b.scale = (max(rowW, x) * 1.3, dep, 0.02); b.location.x = x / 2; b.name = 'shelf'
        m = bpy.data.materials.get('LOOK_shelf') or bpy.data.materials.new('LOOK_shelf'); m.use_nodes = True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.05, 0.035, 0.025, 1)
        m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.6
        b.data.materials.append(m)
    z += h * 1.1 + 0.05
hgt = z
cx = mx / 2; cz = hgt / 2 - 0.02
depth_back = max(B[c.name][1].y for c in cols)
# wall
bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, depth_back + 0.35 * max(mx, hgt), cz), rotation=(math.pi / 2, 0, 0))
wl = bpy.context.object; wl.scale = (mx * 6 + 4, hgt * 6 + 4, 1)
m = bpy.data.materials.new('LOOK_wall'); m.use_nodes = True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.035, 0.03, 0.026, 1)
m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8
wl.data.materials.append(m)

span = max(mx, hgt * W / H) / zoom
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = lens; dist = span * lens / 36 * 1.08
cd = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
tgt = Vector((cx, 0, cz)); co.location = tgt + cd * dist
co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.clip_start = 0.005; cam.clip_end = 500
cam.dof.use_dof = n == 1; cam.dof.focus_distance = dist; cam.dof.aperture_fstop = 5.6


def light(loc, size, power, col, aim=None):
    L = bpy.data.lights.new('l', 'AREA'); L.size = size; L.energy = power; L.color = col
    o = bpy.data.objects.new('l', L); o.location = loc; sc.collection.objects.link(o)
    a = aim or tgt; o.rotation_euler = (a - o.location).to_track_quat('-Z', 'Y').to_euler(); return o


s2 = span * span
if '--day' in argv:
    light(tgt + Vector((-span * 0.7, -span * 0.9, span * 0.8)), span * 0.8, 90 * s2, (1, 0.98, 0.95))
    light(tgt + Vector((span * 0.9, -span * 0.6, span * 0.2)), span * 0.8, 25 * s2, (0.85, 0.92, 1))
else:
    light(tgt + Vector((-span * 0.55, -span * 0.55, span * 0.35)), span * 0.10, 42 * s2, (1.0, 0.62, 0.30))
    light(tgt + Vector((span * 0.8, -span * 0.35, span * 0.55)), span * 0.30, 9 * s2, (1.0, 0.66, 0.36))
    light(tgt + Vector((0, -span * 1.2, -span * 0.4)), span * 0.8, 3.5 * s2, (0.75, 0.85, 1.0))
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
wd.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.02, 0.022, 1)

sc.render.engine = 'CYCLES'; cy = sc.cycles
gpu = bool(os.environ.get('CUDA_VISIBLE_DEVICES'))
if gpu:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    cy.device = 'GPU'
cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = gpu
cy.max_bounces = 8; cy.diffuse_bounces = 3; cy.glossy_bounces = 4; cy.transmission_bounces = 8; cy.transparent_max_bounces = 16
cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 4
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = os.path.abspath(out)
bpy.ops.render.render(write_still=True)
print('LOOK wrote', out, 'assets:', ', '.join(c.name for c in cols))
