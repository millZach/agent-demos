"""The Last Minute: render setup, camera, haze and light helpers. Owner: the lead. Do not edit; ask for changes."""
from common import *
import subprocess, time
ROOT = '/root/work/lastminute'

def fresh(fps=60):
    bpy.ops.wm.read_factory_settings(use_empty=True); DYN.clear(); DYNV.clear(); sc = bpy.context.scene; sc.render.fps = fps
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1); return sc

def setup(res=(1280, 720), spp=96, blur=True, bounces=6, noise=0.02, shutter=0.5):
    sc = bpy.context.scene; r = sc.render; cy = sc.cycles; r.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type != 'CPU'
    cy.device = 'GPU'; r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100
    cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = noise; cy.use_light_tree = True
    cy.max_bounces = bounces; cy.diffuse_bounces = 2; cy.glossy_bounces = 4; cy.transmission_bounces = 8; cy.transparent_max_bounces = 24; cy.volume_bounces = 0
    cy.caustics_reflective = cy.caustics_refractive = False; cy.blur_glossy = 0.6; cy.sample_clamp_indirect = 6.0; cy.sample_clamp_direct = 0
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'
    try: cy.denoising_use_gpu = True
    except Exception: pass
    r.use_motion_blur = blur; r.motion_blur_shutter = shutter; r.film_transparent = False; r.use_persistent_data = False; r.threads_mode = 'AUTO'
    r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'DWAA'; sc.view_settings.view_transform = 'Standard'
    r.filter_size = 1.3; return sc

def camera(pos, target, hfov=80, roll=0.0, focus=None, fstop=None):
    """make or move the camera. focus: a point or a distance in m. fstop: None = everything sharp"""
    sc = bpy.context.scene; o = bpy.data.objects.get('cam')
    if not o: o = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(o); o.rotation_mode = 'QUATERNION'
    sc.camera = o; d = o.data; d.sensor_width = 36; d.lens = 18 / math.tan(math.radians(hfov) / 2); d.clip_start = 0.01; d.clip_end = 20000
    p, t = Vector(pos), Vector(target); o.location = p; o.rotation_quaternion = (t - p).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), roll)
    d.dof.use_dof = fstop is not None
    if fstop: d.dof.aperture_fstop = fstop; d.dof.aperture_blades = 9; d.dof.focus_distance = focus if isinstance(focus, (int, float)) else (Vector(focus) - p).length
    return o

POST = []
def settle(n=None):
    """waits until the colour work that runs beside the drawing is over (all of it, or the oldest n)"""
    for i in range(len(POST) if n is None else n):
        if POST.pop(0).wait(): raise RuntimeError('Error: post.py failed')
def render(path, frame=1, ev=0.0, clean=False, power=1.16, sat=1.10):
    """render one frame to <path>.exr and finish it as <path>.jpg (path is relative to the project folder)"""
    sc = bpy.context.scene; p = path if path.startswith('/') else f'{ROOT}/{path}'; os.makedirs(os.path.dirname(p), exist_ok=True)
    sc.frame_set(int(frame), subframe=frame - int(frame)); sc.render.filepath = p + '.exr'; t = time.time(); bpy.ops.render.render(write_still=True); s = time.time() - t
    c = [f'{ROOT}/py/bin/python', f'{ROOT}/src/post.py', p + '.exr', p + '.jpg', '--ev', str(ev), '--frame', str(int(frame)), '--power', f'{power:.4f}', '--sat', f'{sat:.4f}'] + (['--clean'] if clean else [])
    if os.environ.get('ASYNC') != '1': subprocess.run(c, check=True)
    else:                                                                    # colour and saving beside the next picture: about a second less for each. At most two at once; the picture gets its name when it is whole
        while len(POST) > 1: settle(1)
        c[3] = p + '.part.jpg'; POST.append(subprocess.Popen(['bash', '-c', '"$@" && mv "$P.part.jpg" "$P.jpg"', 'post'] + c, env={**os.environ, 'P': p}))
    kb = int(next(l for l in open('/proc/self/status') if l.startswith('VmHWM')).split()[1]); print(f'[render] {path} {s:.1f} s, peak memory {kb / 1e6:.1f} GB', flush=True)

# ------------------------------------------------------------------ haze: exact and free of noise, put into every material at the very end
WELL = [(-4400, (.021, .012, .0056)), (-900, (.024, .0155, .0085)), (-90, (.026, .020, .0145)), (-30, (.0215, .0230, .0245)), (30, (.0115, .0143, .0177)), (62, (.0066, .0080, .0106))]
CITY = [(88, (.036, .027, .020)), (120, (.0200, .0182, .0185)), (200, (.0140, .0148, .0180)), (900, (.011, .0125, .016))]
MOUTH = 76.      # height at which the air of the Well meets the air of the city, half way up the hatch shaft
def both(N, L, lp, geo, m):
    """the way through two kinds of air: below MOUTH the Well as in haze('well'), above it the city as in haze('city', 800, 2). Used where the camera goes from one to the other,
    so that nothing changes colour at the cuts to the pieces that know only one of them (7.86 and 48.4 s). Returns share of haze, colour"""
    P, I = N.new('ShaderNodeSeparateXYZ'), N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], P.inputs[0]); L.new(geo.outputs['Incoming'], I.inputs[0]); d = lp.outputs['Ray Length']
    pz = P.outputs[2]; cz = m('ADD', pz, m('MULTIPLY', I.outputs[2], d)); lo, hi = m('MINIMUM', pz, cz), m('MAXIMUM', pz, cz)
    f = m('MINIMUM', 1., m('MAXIMUM', 0., m('DIVIDE', m('SUBTRACT', MOUTH, lo), m('MAXIMUM', m('SUBTRACT', hi, lo), 1e-3))))
    tw = m('EXPONENT', m('MULTIPLY', m('MULTIPLY', d, f), -1 / 170.)); tc = m('EXPONENT', m('MULTIPLY', m('MULTIPLY', d, m('SUBTRACT', 1., f)), -1 / 800.)); fac = m('SUBTRACT', 1., m('MULTIPLY', tw, tc)); above = m('GREATER_THAN', cz, pz)
    def ramp(R):
        q = N.new('ShaderNodeMapRange'); q.inputs['From Min'].default_value, q.inputs['From Max'].default_value = R[0][0], R[-1][0]; L.new(pz, q.inputs['Value']); r = N.new('ShaderNodeValToRGB'); L.new(q.outputs[0], r.inputs[0]); e = r.color_ramp.elements
        while len(e) < len(R): e.new(.5)
        for i, (z, c) in enumerate(R): e[i].position = (z - R[0][0]) / (R[-1][0] - R[0][0]); e[i].color = (*c, 1)
        return r.outputs[0]
    def scale(c, k): n = N.new('ShaderNodeVectorMath'); n.operation = 'SCALE'; L.new(c, n.inputs[0]); L.new(k, n.inputs['Scale']); return n.outputs[0]
    ow, oc = m('SUBTRACT', 1., tw), m('MULTIPLY', m('SUBTRACT', 1., tc), 2.)      # light of each air on its own; the nearer one dims the farther one
    kw = m('MULTIPLY', ow, m('ADD', m('MULTIPLY', above, tc), m('SUBTRACT', 1., above))); kc = m('MULTIPLY', oc, m('ADD', above, m('MULTIPLY', m('SUBTRACT', 1., above), tw)))
    s = N.new('ShaderNodeVectorMath'); s.operation = 'ADD'; L.new(scale(ramp(WELL), kw), s.inputs[0]); L.new(scale(ramp(CITY), kc), s.inputs[1]); return fac, scale(s.outputs[0], m('DIVIDE', 1., m('MAXIMUM', fac, 1e-5)))
def haze(where='well', length=None, gain=1.0):
    """call once, after everything is built. where: 'well', 'city' or 'both'. length: distance in m at which 63 % is haze"""
    ramp, length = (WELL, length or 170.) if where != 'city' else (CITY, length or 800.)
    g = bpy.data.node_groups.new('haze', 'ShaderNodeTree'); N, L = g.nodes, g.links
    g.interface.new_socket('S', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('S', in_out='OUTPUT', socket_type='NodeSocketShader')
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); lp = N.new('ShaderNodeLightPath'); geo = N.new('ShaderNodeNewGeometry'); xyz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], xyz.inputs[0])
    def m(op, a, b=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    fac = m('MULTIPLY', m('SUBTRACT', 1.0, m('EXPONENT', m('MULTIPLY', lp.outputs['Ray Length'], -1.0 / length))), lp.outputs['Is Camera Ray'])
    now = bpy.data.node_groups.get('hazenow')      # dive and ride up: the Well lays glowing dust over the plain haze, so that floor, rails and walls all sink into the same light (parts/well_smear.py)
    if now: n_ = N.new('ShaderNodeGroup'); n_.node_tree = now; fac = m('MULTIPLY', n_.outputs['Fac'], lp.outputs['Is Camera Ray'])
    mr = N.new('ShaderNodeMapRange'); z = [k[0] for k in ramp]; mr.inputs['From Min'].default_value = z[0]; mr.inputs['From Max'].default_value = z[-1]; L.new(xyz.outputs[2], mr.inputs['Value'])
    cr = N.new('ShaderNodeValToRGB'); L.new(mr.outputs[0], cr.inputs[0]); e = cr.color_ramp.elements
    while len(e) < len(ramp): e.new(.5)
    for i, (zz, c) in enumerate(ramp): e[i].position = (zz - z[0]) / (z[-1] - z[0]); e[i].color = (*c, 1)
    em = N.new('ShaderNodeEmission'); L.new(cr.outputs[0], em.inputs[0]); em.inputs[1].default_value = gain; mx = N.new('ShaderNodeMixShader')
    if now: L.new(n_.outputs['Color'], em.inputs[0])
    if where == 'both': fac, col = both(N, L, lp, geo, m); fac = m('MULTIPLY', fac, lp.outputs['Is Camera Ray']); L.new(col, em.inputs[0]); em.inputs[1].default_value = 1.
    L.new(fac, mx.inputs[0]); L.new(gi.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], go.inputs[0])
    for mat in bpy.data.materials:
        if not mat.node_tree or mat.get('nohaze') or mat.get('hazed'): continue
        for out in [n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL']:
            if not out.inputs['Surface'].links: continue
            s = out.inputs['Surface'].links[0].from_socket; n = mat.node_tree.nodes.new('ShaderNodeGroup'); n.node_tree = g; mat.node_tree.links.new(s, n.inputs[0]); mat.node_tree.links.new(n.outputs[0], out.inputs['Surface'])
        mat['hazed'] = 1
        if not mat.get('lamp'): mat.cycles.emission_sampling = 'NONE'

def glow(name, color, strength, lamp=False):
    """plain emission. lamp=False: only looks bright (use a real light beside it). lamp=True: it lights the scene (few of these, small)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    if lamp: m['lamp'] = 1
    else: m.cycles.emission_sampling = 'NONE'
    return m

def shaft(name, c, pos, aim, length, r0, r1, color, strength):
    """a soft cone of lit haze below a lamp. No noise, casts no light. Keep strength low: 0.02 to 0.2"""
    m = bpy.data.materials.new(name); m.use_nodes = True; m['nohaze'] = 1; m.cycles.emission_sampling = 'NONE'; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear()
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sp.inputs[0]); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5
    def mm(op, a, b):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    face = mm('POWER', mm('SUBTRACT', 1.0, lw.outputs['Facing']), 2.6); fall = mm('POWER', sp.outputs[2], 1.8); st = mm('MULTIPLY', mm('MULTIPLY', face, fall), strength)
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color, 1); L.new(st, e.inputs[1]); t = N.new('ShaderNodeBsdfTransparent'); a = N.new('ShaderNodeAddShader'); o = N.new('ShaderNodeOutputMaterial')
    L.new(e.outputs[0], a.inputs[0]); L.new(t.outputs[0], a.inputs[1]); L.new(a.outputs[0], o.inputs[0])
    v, f = revolve([(r0, 0), (r1, -length)], 48, 'Z'); d = Vector(aim) - Vector(pos)
    return ghost(add(name, mesh(name, v, f, True), c, pos, d.to_track_quat('-Z', 'Y'), None, m))

def lamp(name, c, pos, kind='SPOT', aim=None, watt=1000, size=.3, color=(1, .93, .82), angle=70, blend=.6, spread=None):
    L = bpy.data.lights.new(name, kind); L.energy = watt; L.color = color
    if kind == 'AREA': L.size = size; L.spread = math.radians(spread or 180)
    else: L.shadow_soft_size = size
    if kind == 'SPOT': L.spot_size = math.radians(angle); L.spot_blend = blend
    o = add(name, L, c, pos)
    if aim is not None: o.rotation_quaternion = (Vector(aim) - Vector(pos)).to_track_quat('-Z', 'Y')
    return o

def sky(top=(.0035, .0045, .008), low=(.012, .011, .013), gain=1.0):
    nt = bpy.context.scene.world.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs[2], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0]); cr.color_ramp.elements[0].color = (*low, 1); cr.color_ramp.elements[1].color = (*top, 1); cr.color_ramp.elements[1].position = .5; bg.inputs[1].default_value = gain
