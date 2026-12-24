"""cloudshot.py -- <picture name> <shape> az dist width el0 [px] [spp] [mirror]
Light picture of one cloud in its real place: R = low sun, G = sky from above, B = light from the lake and the horizon, alpha. Linear EXR."""
import bpy, sys, os, math, time, json
import numpy as np
sys.path.insert(0, '/root/work/anime/src'); sys.path.insert(0, '/root/work/anime/env')
import look
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
name, shape = A[0], A[1]
az, el0, wdeg = float(A[2]), float(A[3]), float(A[4])      # degrees right of the sun, base height, width
px = int(A[5]) if len(A) > 5 else 1400
spp = int(A[6]) if len(A) > 6 else 48
flip = len(A) > 7 and A[7] == '1'
DENS, ALB, BO, G = .40, .93, 14, .25
T = '/root/work/anime/tmp/env/cl'
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
vdb = f'{T}/{shape}.vdb'
a = None
if not os.path.exists(vdb) or os.path.getmtime(vdb) < os.path.getmtime(f'{T}/{shape}.npy'):
    import openvdb
    a = np.load(f'{T}/{shape}.npy').astype(np.float32)
    g = openvdb.FloatGrid(); g.copyFromArray(a, tolerance=.004); g.prune(.004); g.name = 'density'; g.saveFloatAsHalf = True
    openvdb.write(vdb, [g]); print('vdb', time.time() - t0, os.path.getsize(vdb) / 1e6, 'MB')
sh = np.load(f'{T}/{shape}.npy', mmap_mode='r').shape
s = look.setup(res=(1000, 1000), spp=spp, denoise=True, transparent=True)
s.view_settings.view_transform = 'Raw'
c = s.cycles
c.use_adaptive_sampling = True; c.adaptive_threshold = .03
c.max_bounces = BO; c.volume_bounces = BO; c.diffuse_bounces = 0
c.denoiser = 'OPENIMAGEDENOISE'
try: c.denoising_use_gpu = True
except Exception: pass
vol = bpy.data.volumes.new('cloud'); vol.filepath = vdb
ob = bpy.data.objects.new('cloud', vol); bpy.context.collection.objects.link(ob)
dist = 3000.0
W = 2 * dist * math.tan(math.radians(wdeg / 2))
k = W / sh[0]
ar, er = math.radians(az), math.radians(el0)
pos = Vector((math.sin(ar) * math.cos(er), math.cos(ar) * math.cos(er), math.sin(er))) * dist
ob.scale = (-k if flip else k, k, k)
ob.rotation_euler = (0, 0, -ar)
off = Vector((-sh[0] / 2 * ob.scale[0], -sh[1] / 2 * k, -36 * k)); off.rotate(ob.rotation_euler)
ob.location = pos + off
m = bpy.data.materials.new('v'); m.use_nodes = True; m.node_tree.nodes.clear(); t = look.NT(m.node_tree)
pv = t.n('ShaderNodeVolumePrincipled')
pv.inputs['Color'].default_value = (ALB, ALB, ALB, 1)
pv.inputs['Density Attribute'].default_value = 'density'
pv.inputs['Density'].default_value = DENS / k
pv.inputs['Anisotropy'].default_value = G
o = t.n('ShaderNodeOutputMaterial'); t.l(pv.outputs[0], o.inputs['Volume'])
vol.materials.append(m)
# sun = red. Lower than life it would only draw edges, so it stands a little to the side and higher
sun = bpy.data.lights.new('sun', 'SUN'); sun.color = (1, 0, 0); sun.energy = 9; sun.angle = math.radians(3)
so = bpy.data.objects.new('sun', sun); bpy.context.collection.objects.link(so)
side = -1 if az > 0 else 1
sd = Vector((side * .34 * min(1, abs(az) / 20), 1, .26)).normalized()
so.rotation_euler = sd.to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; t = look.NT(w.node_tree); bg = w.node_tree.nodes['Background']
tc = t.n('ShaderNodeTexCoord'); sx = t.n('ShaderNodeSeparateXYZ'); t.l(tc.outputs['Generated'], sx.inputs[0])
up = t.m('MULTIPLY', t.step(sx.outputs[2], .45, .4), 1.0)
dn = t.m('MULTIPLY', t.m('SUBTRACT', 1.0, t.step(sx.outputs[2], -.02, .3)), 1.0)
cb = t.n('ShaderNodeCombineColor'); t.l(up, cb.inputs[1]); t.l(dn, cb.inputs[2]); t.l(cb.outputs[0], bg.inputs[0])
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); s.camera = co
cam.clip_end = 20000
# picture spans the cloud box; perspective aimed at the middle
half_w = W / 2 * 1.04
H = sh[2] * k
mid = Vector((pos.x, pos.y, pos.z + H * .46))
if el0 > 45: mid = Vector((pos.x, pos.y, pos.z + H * .1)); H = max(H, sh[1] * k * 1.1)
co.rotation_euler = mid.to_track_quat('-Z', 'Y').to_euler()
dd = mid.length
hw = half_w; hh = H * .56
asp = hh / hw
if W * 1.04 / 2 / dd > 0: pass
s.render.resolution_x = px; s.render.resolution_y = int(px * asp) // 2 * 2
cam.sensor_fit = 'HORIZONTAL'; cam.angle = 2 * math.atan(hw / dd)
s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'; s.render.image_settings.color_mode = 'RGBA'
s.render.filepath = f'{T}/{name}.exr'
bpy.ops.render.render(write_still=True)
R = co.matrix_world.to_3x3()
json.dump(dict(name=name, az=az, R=[list(r) for r in R], fov=cam.angle, w=px, h=s.render.resolution_y), open(f'{T}/{name}.json', 'w'))
# look picture
img = bpy.data.images.load(s.render.filepath); n = np.empty(img.size[0] * img.size[1] * 4, np.float32); img.pixels.foreach_get(n)
n = n.reshape(img.size[1], img.size[0], 4); 
print('stats', [round(float(np.percentile(n[..., i][n[..., 3] > .9], p)), 3) for i in range(3) for p in (5, 50, 95, 99.5)])
import OpenImageIO as oiio
v = np.clip(n[::-1, :, :3] + (1 - n[::-1, :, 3:4]) * .12, 0, 1) ** (1 / 2.2)
b = oiio.ImageBuf(v.astype(np.float32)); b.write(f'/root/work/anime/tmp/env/{name}.jpg', 'uint8')
print('RENDER', name, img.size[:], f'{time.time() - t0:.1f}s')
