"""bl shots.py <blend> <prefix> [--res 1000x560] [--spp 40] group group ... ; group = a+b+c (names without PRP_), optional @yaw,pitch,zoom
One pass, one Blender: each group stands on a dark shelf in lamplight, filling the frame."""
import bpy, sys, os, math
from mathutils import Vector
av = sys.argv[sys.argv.index('--') + 1:]; blend, pre = av[:2]; rest = av[2:]; W, H = 1000, 560; spp = 40; groups = []
while rest:
    a = rest.pop(0)
    if a == '--res': W, H = map(int, rest.pop(0).split('x'))
    elif a == '--spp': spp = int(rest.pop(0))
    else: groups.append(a)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; need = {'PRP_' + n for g in groups for n in g.split('@')[0].split('+')}
with bpy.data.libraries.load(blend, link=False) as (s, d): d.collections = [c for c in s.collections if c in need]
cols = {c.name: c for c in d.collections}
def bb(c):
    P = [o.matrix_world @ Vector(v) for o in c.all_objects if o.type == 'MESH' for v in o.bound_box]; return [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]
for c in cols.values(): sc.collection.children.link(c)
bpy.context.view_layer.update(); B = {n: bb(c) for n, c in cols.items()}
for c in cols.values(): sc.collection.children.unlink(c)
def mat(n, c, r): m = bpy.data.materials.new(n); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; return m
ms, mw = mat('s', (.05, .032, .02), .55), mat('w', (.04, .032, .026), .8); wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.02, .02, .022, 1)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.lens = 45; cam.clip_start = .005
sc.render.engine = 'CYCLES'; cy = sc.cycles; gpu = bool(os.environ.get('CUDA_VISIBLE_DEVICES'))
if gpu:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for e in p.devices: e.use = e.type == 'OPTIX'
    cy.device = 'GPU'
cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = gpu
cy.max_bounces = 10; cy.diffuse_bounces = 3; cy.glossy_bounces = 4; cy.transmission_bounces = 10; cy.transparent_max_bounces = 16; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 4
sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.image_settings.file_format = 'PNG'
for gi, g in enumerate(groups):
    n, _, o = g.partition('@'); yaw, pit, zoom = [float(v) for v in (o or '14,12,1').split(',')]; tmp = []; x = 0; top = 0; dep = .05; hang = False
    for a in n.split('+'):
        c = cols['PRP_' + a]; lo, hi = B['PRP_' + a]; e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = c; e.location = (x - lo[0], 0, -lo[2]); e.rotation_euler[2] = math.pi if abs(yaw) > 90 else 0; e.location.x = x + hi[0] if abs(yaw) > 90 else e.location.x; sc.collection.objects.link(e); tmp.append(e); x += hi[0] - lo[0] + .018; top = max(top, hi[2] - lo[2]); dep = max(dep, hi[1], -lo[1]); hang |= a[:4] in ('tea_', 'card') and a != 'cards'
    yaw = yaw if abs(yaw) <= 90 else yaw - math.copysign(180, yaw); x -= .018; tg = Vector((x / 2, 0, top * .48)); sp = max(x, top * W / H) * 1.1 / zoom; di = sp * cam.lens / 36; ya, pi_ = math.radians(yaw), math.radians(pit); co.location = tg + Vector((math.sin(ya) * math.cos(pi_), -math.cos(ya) * math.cos(pi_), math.sin(pi_))) * di; co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.dof.use_dof = True; cam.dof.focus_distance = di - dep * .5; cam.dof.aperture_fstop = 11
    if not hang: bpy.ops.mesh.primitive_cube_add(size=1, location=(x / 2, 0, -.0105)); b = bpy.context.object; b.scale = (x * 4 + 1, dep * 2.4 + .05, .02); b.data.materials.append(ms); tmp.append(b)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x / 2, dep * 1.3 + .03 + (sp if hang else 0), 0), rotation=(math.pi / 2, 0, 0)); b = bpy.context.object; b.scale = (9, 9, 1); b.data.materials.append(mw); tmp.append(b)
    def light(off, size, pw, c):
        L = bpy.data.lights.new('l', 'AREA'); L.size = size * sp; L.energy = pw * sp * sp; L.color = c; q = bpy.data.objects.new('l', L); q.location = tg + Vector(off) * sp; q.rotation_euler = (tg - q.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(q); tmp.append(q)
    light((-.55, -.60, .50), .09, 20, (1, .64, .33)); light((.85, -.4, .5), .16, 5, (1, .68, .38)); light((.1, -1.3, .1), .6, 1.4, (.8, .88, 1))
    if hang: light((.12, .55, .10), .10, 5, (1, .62, .30))
    sc.render.filepath = f'/root/work/alice/out/props/{pre}_{gi}.png'; bpy.ops.render.render(write_still=True); print('SHOT', gi, n, flush=True)
    for q in tmp: bpy.data.objects.remove(q)
