"""bl shots.py <blend> <prefix> shot ... [--spp 48] [--res 640x800] [--pct 100]
shot = asset:cx,cz,span[,yaw,pitch[,cy]]   span = picture height in metres. lamp light like the film: two warm lamps, dark surroundings.
All shots render in one process."""
import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
def opt(n, d): return argv[argv.index(n) + 1] if n in argv else d
W, H = map(int, opt('--res', '640x800').split('x')); spp = int(opt('--spp', '48')); shots = [a for a in argv[2:] if ':' in a]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; need = {'CLK_' + s.split(':')[0] for s in shots}
with bpy.data.libraries.load(os.path.abspath(argv[0])) as (s, d): d.collections = [c for c in s.collections if c in need]
CO = {c.name: c for c in d.collections}
for c in CO.values(): sc.collection.children.link(c)
def mat(n, col, r):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = r; return m
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, .1185, 0), rotation=(math.pi / 2, 0, 0)); wall = bpy.context.object; wall.data.materials.append(mat('w', (.075, .05, .034), .7))
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -.0002)); floor = bpy.context.object; floor.data.materials.append(mat('f', (.06, .035, .02), .7))
# something for the glass and brass to reflect: a dim room of shelves across the shaft
rm = mat('r', (.10, .06, .035), .6)
for i in range(7): bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -6.5, -1.5 + i * .55)); q = bpy.context.object; q.scale = (4.5, .3, .05); q.data.materials.append(rm)
for i in range(9): bpy.ops.mesh.primitive_cube_add(size=1, location=(-2 + i * .5, -6.45, 0)); q = bpy.context.object; q.scale = (.05, .3, 4); q.data.materials.append(rm)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_start = .005
def lamp(e, r, c): L = bpy.data.lights.new('l', 'POINT'); L.energy = e; L.shadow_soft_size = r; L.color = c; o = bpy.data.objects.new('l', L); sc.collection.objects.link(o); return o
l1 = lamp(1, .03, (1, .58, .26)); l2 = lamp(1, .05, (1, .62, .30)); l3 = lamp(1, .5, (.7, .82, 1))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.02, .018, .017, 1)
sc.render.engine = 'CYCLES'; cy = sc.cycles
if os.environ.get('CUDA_VISIBLE_DEVICES'):
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for q in p.devices: q.use = q.type == 'OPTIX'
    cy.device = 'GPU'
cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 7; cy.diffuse_bounces = 2; cy.glossy_bounces = 4; cy.transparent_max_bounces = 12; cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 3
sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(opt('--ev', '1.5')); sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
for i, s in enumerate(shots):
    a, v = s.split(':'); v = [float(q) for q in v.split(',')]; cx, cz, sp = v[:3]; yaw = math.radians(v[3] if len(v) > 3 else 12); pit = math.radians(v[4] if len(v) > 4 else 4); c0 = v[5] if len(v) > 5 else -.09
    for n, c in CO.items(): c.hide_render = n != 'CLK_' + a
    stand = a.startswith('longcase') or a in ('bracket', 'skeleton', 'pocketwatch', 'carriage'); wall.location.y = .1185 if stand else (.001 if a != 'movement' and not a.startswith('debris') else 1.); floor.location.z = -.0002 if stand else -3
    if a == 'pocketwatch': wall.location.y = 1.
    T = Vector((cx, c0, cz)); D = Vector((math.sin(yaw) * math.cos(pit), -math.cos(yaw) * math.cos(pit), math.sin(pit))); dist = sp * 50 / 24; cam.location = T + D * dist; cam.rotation_euler = (T - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.dof.use_dof = True; cam.data.dof.focus_distance = dist; cam.data.dof.aperture_fstop = 8
    k = max(sp, .12) if sp < .4 else max(.55, min(sp, 1.1)); k2 = k * k
    l1.location = T + Vector((-.75 * k, -.85 * k, .45 * k)); l1.data.energy = 15 * k2; l1.data.shadow_soft_size = .03 * k; l2.location = T + Vector((1.1 * k, -.7 * k, -.2 * k)); l2.data.energy = 7 * k2; l2.data.shadow_soft_size = .04 * k; l3.location = T + Vector((.3 * k, -2.6 * k, 1.8 * k)); l3.data.energy = 9 * k2; l3.data.shadow_soft_size = .6 * k
    sc.render.filepath = os.path.abspath(f'{argv[1]}{i:02d}.jpg'); bpy.ops.render.render(write_still=True); print('SHOT', i, s, flush=True)
