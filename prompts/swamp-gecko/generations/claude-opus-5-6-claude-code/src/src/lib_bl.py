import bpy, numpy as np, math
from mathutils import Vector, Matrix
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mesh_from_npz(path, name='Gecko'):
    d = np.load(path, allow_pickle=False); F = [[int(x) for x in f if x >= 0] for f in d['F']]
    me = bpy.data.meshes.new(name); me.from_pydata(d['P'].tolist(), [], F); me.validate(verbose=True)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices(d['N'].tolist())
    return ob, d
def cam_look(cam, eye, tgt, lens=70):
    e, t = Vector(eye), Vector(tgt); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
def new_cam():
    c = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera = c; return c
def gpu():
    p = bpy.context.preferences.addons['cycles'].preferences
    for k in ('OPTIX', 'CUDA'):
        try:
            p.compute_device_type = k; p.refresh_devices()
            if any(d.type == k for d in p.devices):
                for d in p.devices: d.use = d.type == k
                bpy.context.scene.cycles.device = 'GPU'; return k
        except TypeError: pass
    return 'CPU'
def cycles(samples=48, res=(640, 520)):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; k = gpu(); s.cycles.samples = samples; s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = res; s.render.image_settings.file_format = 'PNG'; s.view_settings.view_transform = 'Standard'; return k
def shot(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
def light(name, loc, tgt, energy, size, col=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = col; o = bpy.data.objects.new(name, l)
    bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def studio(bg=(.62, .66, .66), k=1.0):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*bg, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    light('key', (-1.4, -1.9, 2.0), (0, -.1, .2), 42 * k, .9, (1, .96, .88)); light('fill', (1.9, -1.2, .9), (0, 0, .2), 14 * k, 1.4, (.85, .93, 1)); light('rim', (.8, 2.0, 1.7), (0, .1, .2), 38 * k, .9, (.92, 1, .95))
    bpy.ops.mesh.primitive_plane_add(size=14); g = bpy.context.object; g.name = 'ground'; m = bpy.data.materials.new('ground'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.36, .38, .36, 1); g.data.materials.append(m); return g
VIEWS = {'eye': ((-.62, -1.25, .62), (-.10, -.33, .36), 135), 'inner': ((.35, -1.3, .75), (-.10, -.33, .38), 135), 'hind': ((-1.5, .25, .5), (-.19, .06, .1), 110), 'foot': ((-.6, -1.0, .55), (-.22, -.17, .03), 135), 'corner': ((-1.3, -.55, .4), (-.15, -.3, .26), 120), 'belly': ((-.9, -.9, -1.2), (0, .05, .15), 60), 'tail': ((-.9, 1.7, .9), (0, .3, .15), 90), 'game': ((.5, 2.3, 1.35), (0, .0, .22), 62), 'head': ((-.45, -1.5, .55), (0, -.36, .29), 105), 'front': ((0, -3.0, .42), (0, -.25, .24), 120), 'q': ((-1.75, -2.0, .75), (0, .02, .2), 72), 'side': ((-3.0, .08, .3), (0, .09, .22), 72), 'back': ((-1.3, 2.4, 1.15), (0, .05, .18), 72), 'top': ((0, .08, 3.2), (0, .09, .2), 72), 'face': ((-.75, -1.5, .55), (0, -.32, .3), 80)}
def montage(paths, out, cols=3):
    import subprocess; subprocess.run(['magick', 'montage', *paths, '-tile', f'{cols}x', '-geometry', '+2+2', out], check=True)

def img(path, data=False):
    i = bpy.data.images.load(path); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return i
def gecko_material(base, normal, orm, name='Gecko'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links
    def tex(p, data, y): n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(p, data); n.location = (-900, y); return n
    tb, tn, to = tex(base, False, 300), tex(normal, True, -400), tex(orm, True, -50); L.new(tb.outputs[0], b.inputs['Base Color'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; nm.location = (-500, -400); L.new(tn.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
    sp = nt.nodes.new('ShaderNodeSeparateColor'); sp.location = (-500, -50); L.new(to.outputs[0], sp.inputs[0]); L.new(sp.outputs['Green'], b.inputs['Roughness']); L.new(sp.outputs['Blue'], b.inputs['Metallic'])
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat'); g.nodes.new('NodeGroupInput')
    o = nt.nodes.new('ShaderNodeGroup'); o.node_tree = g; o.location = (0, -300); L.new(sp.outputs['Red'], o.inputs[0]); return m
def set_uv(ob, path):
    u = np.load(path)['uv']; l = ob.data.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', u.ravel())
