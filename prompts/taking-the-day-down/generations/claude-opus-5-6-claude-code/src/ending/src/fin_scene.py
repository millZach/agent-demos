"""The ending in Blender. Materials are those of scene.py for the two approved stills, unchanged where nothing changes; every value that differs between the two looks is a number that is set anew for each picture.
blender -b --factory-startup --python-exit-code 1 --python src/fin_scene.py -- part=early|late pick=602,632 | from= to= every=   [w=1920] [spp=56] [dir=out/finale] [stop=540] [crop=x0,x1,y0,y1]
early: pictures up to 668 (22.23 s), with the band and the strip of day; late: from there on, with lake, village and moon. Writes <dir>/e_0602.exr, skips what is there."""
import os, sys, time, math
SHAPES = os.environ.get('SHAPES', 'shape')          # another folder of shapes, for tries
os.environ['SHOT'] = 'moon'; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import sky as sky_
from fin_time import *

args = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:]); G = lambda k, d: type(d)(args.get(k, d)); EARLY = G('part', 'late') == 'early'; t0 = time.time(); HERE = os.path.dirname(os.path.abspath(__file__))
text = open(f'{HERE}/scene.py', encoding='utf8').read(); head = text[:text.index("CD, CN, CS, CX = coll(")]


def patch(a, b):
    global head
    assert head.count(a) == 1, (head.count(a), a); head = head.replace(a, b)


patch("kv = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else {}; g = lambda k, d: type(d)(kv.get(k, d))", "kv = {}; g = lambda k, d: LIVE[k](Tree.now) if k in LIVE else type(d)(kv.get(k, d))")
patch("s.mat = bpy.data.materials.new(name)", "Tree.now = s; s.mat = bpy.data.materials.new(name)")
patch("T.step(dist, 330., 520.)))          # the wind has swept", "T.m('MAXIMUM', T.step(dist, 330., 520.), T.sub(1., SOUTH(T)))))          # the wind has swept")
patch(".45 if SHOT == 'moon' else .75, T.sub(1., T.mul(far, .7))", "V(T, 'snowbump'), T.sub(1., T.mul(far, .7))")
patch("def pale(T, col): k = g('rockpale', 1.); return col if k == 1 else T.mix(1., col, (k,) * 3, 'MULTIPLY')", "def pale(T, col): k = V(T, 'rockpale'); return T.n('ShaderNodeVectorMath', {0: col, 1: T.n('ShaderNodeCombineXYZ', {0: k, 1: k, 2: k})}, operation='MULTIPLY')")
patch("T.step(s, 0., .6)), T.step(s, 420., 110.))", "T.add(T.step(T.sub(s, V(T, 'gone')), 0., .6), T.mul(T.mul(T.step(s, 0., .6), T.step(s, 34., 30.)), V(T, 'patch')))), T.step(s, 420., 110.))")
patch("T.step(s, 120., 900.)", "T.step(T.sub(s, V(T, 'gone')), 120., 900.)")
patch("def silk():\n", "def silk(scrap=False):\n")
patch("dist = T.n('ShaderNodeCameraData', out=2); pos = T.geo.outputs['Position']\n    near", "dist = T.n('ShaderNodeCameraData', out=2); dist = T.m('DIVIDE', dist, V(T, 'size')) if scrap else dist; pos = T.geo.outputs['Position']; fade = T.step(T.add(T.attr('hole'), V(T, 'closed')), -.08, .08) if scrap else fade\n    near")
text_bump = "def bump(s, h, dist, strength=1., normal=None):\n"; patch(text_bump, text_bump + "        if s.big: h = s.mul(h, V(s, 'size'))\n")
patch("class Tree:\n", "class Tree:\n    now = None; big = False\n")
patch("near = T.mul(near, free) if SHOT == 'village' else near;", "near = T.mul(near, V(T, 'near')) if scrap else near;")          # its threads and its hem must not grow with it: far off nobody sees single threads
patch("if SHOT == 'band' else hem; lip =", "if SHOT == 'band' else hem; hem = T.mul(hem, V(T, 'near')) if scrap else hem; lip =")
patch("lip = T.mul(T.step(edge, 0., .5), T.step(edge, 1.3, .6))", "lip = T.mul(T.step(edge, 0., .5), T.step(edge, 1.3, .6)); lip = T.mul(lip, V(T, 'near')) if scrap else lip")
patch("T.mul(seam, T.step(dash, .42 * sw, .56 * sw)), g('sewn', 1.))", "T.mul(seam, T.step(dash, .42 * sw, .56 * sw)), V(T, 'near') if scrap else g('sewn', 1.))")
patch("T.mul(T.step(edge, HW + .25, HW - .25), .16)", "T.mul(T.step(edge, HW + .25, HW - .25), T.mul(V(T, 'near'), .16) if scrap else .16)")
patch("T.mul(seam, .6), col,", "T.mul(T.mul(seam, .6), V(T, 'near') if scrap else 1.), col,")
patch("T = Tree('Silk');", "T = Tree('Scrap' if scrap else 'Silk'); T.big = scrap;")

LOOK = dict(sky_.__dict__); NOW = {}          # name -> all sockets that carry this value


def V(T, name):
    """A number that is set anew for every picture."""
    n = T.t.nodes.get('live ' + name)
    if n is None: n = T.t.nodes.new('ShaderNodeValue'); n.name = 'live ' + name; NOW.setdefault(name, []).append(n.outputs[0])
    return n.outputs[0]


xyz = lambda T, k: T.n('ShaderNodeSeparateXYZ', {0: T.geo.outputs['Position']}, out=k)
SOUTH = lambda T: T.mul(T.step(xyz(T, 1), 4800., 4740.), T.step(xyz(T, 0), 575., 625.))          # the wind has swept the south side, which the still of the band shows
LIVE = {'patchy': lambda T: T.mul(T.step(xyz(T, 1), 5900., 4200.), 7.)}          # and snow lies in patches on the land the still of the moon shows
ns = dict(__name__='scene_head', __file__=f'{HERE}/scene.py', LIVE=LIVE, V=V, SOUTH=SOUTH); exec(compile(head, 'scene.py', 'exec'), ns)
Tree, mesh, coll, S, say = ns['Tree'], ns['mesh'], ns['coll'], ns['S'], ns['say']; LOOKS = ns['LOOKS']; D = DATA_ = ns['DATA']; F = f'{D}/fin'; put_kv = lambda shot, **k: (ns['kv'].clear(), ns['kv'].update(LOOKS[shot]), ns['kv'].update(k), ns.__setitem__('SHOT', shot))
load = lambda p: np.load(p + '.npy')


# ---------- everything that stands still ----------
CD, CN, CS, CX = coll('Day land'), coll('Night land'), coll('Silk'), coll('Lights and camera'); early_only, late_only = ('day_', 'rockday'), ('night_village', 'night_hero', 'night_lake')

def hush(T):
    """The still of the moon has no land behind its camera, so no moonlit snow lights the shaded side of the summit from there. The film has that land (it was in the picture a second before): once the moon shines it no longer lights anything else, and the rock stays as dark as in the still."""
    old = T.out.inputs[0].links[0].from_socket; T.t.links.new(T.shmix(T.mul(T.mul(T.t.nodes.new('ShaderNodeLightPath').outputs['Is Diffuse Ray'], T.step(xyz(T, 1), 5040., 5200.)), V(T, 'hush')), old, T.n('ShaderNodeBsdfDiffuse', {'Color': (.02, .02, .02, 1.)})), T.out.inputs[0])


put_kv('moon', scour=1., crumbs=.18); night_ground = ns['ground']('Night ground', False); G('hush', 1) and hush(Tree.now); night_stone = ns['stone']('Night rock', False)
if EARLY: put_kv('band'); day_ground, day_stone = ns['ground']('Day ground', True), ns['stone']('Day rock', True); T = Tree.now; o_ = T.out.inputs[0].links[0].from_node; s_ = T.t.nodes.new('ShaderNodeMath'); s_.operation = 'MULTIPLY'; T.t.links.new(o_.inputs[0].links[0].from_socket, s_.inputs[0]); T.t.links.new(V(T, 'patch'), s_.inputs[1]); T.t.links.new(s_.outputs[0], o_.inputs[0])          # rock below the band: its day leaves with it
for p in sorted(os.listdir(f'{F}/land')):
    if not p.endswith('_v.npy'): continue
    n = p[:-6]; day = 'day' in n
    if day and not EARLY or EARLY and n.startswith(late_only): continue
    rock = n.startswith('rock'); at = {k: load(f'{F}/land/{n}_{k}') for k in (('up', 'day') if rock else ('snow', 'forest', 'lake', 'glow')) if os.path.exists(f'{F}/land/{n}_{k}.npy')}; mesh(('land_' if not rock else '') + n, load(f'{F}/land/{n}_v'), load(f'{F}/land/{n}_f'), (day_stone if rock else day_ground) if day else night_stone if rock else night_ground, CD if day else CN, **at)
B = f'{D}/build_band'; mesh('rocks_horn', load(f'{B}/rock_horn_night_v'), load(f'{B}/rock_horn_night_f'), night_stone, CN, up=load(f'{B}/rock_horn_night_up'))
if not EARLY:
    B = f'{D}/build_moon'; put_kv('moon'); mesh('rocks of the first still', load(f'{B}/rock_night_v'), load(f'{B}/rock_night_f'), night_stone, CN, up=load(f'{B}/rock_night_up'))
    for p in sorted(os.listdir(B)):
        if p.startswith('vil_night_'): name = p[10:-4]; q = np.load(f'{B}/{p}'); mesh(f'Village {name}', q['v'], q['f'], ns['houses'](name, None, None), CN, wu=q['wu'], wv=q['wv'], tone=q['tone'])
say('land built')
ns['ld'] = lambda f: load(f'{F}/land/trees'); ns['CD'], ns['CN'], ns['CS'], ns['CX'] = CD, CN, CS, CX; a = text.index("from conifer import conifer, KINDS"); b = text.index("pl = {None: planter(kinds)}"); exec(compile(text[a:b], 'scene.py', 'exec'), ns)
P_ = load(f'{F}/land/trees'); me = bpy.data.meshes.new('Trees'); me.vertices.add(len(P_)); me.vertices.foreach_set('co', P_[:, :3].ravel()); w_ = P_[:, 4] / .19; me.attributes.new('size', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.stack([w_, w_, P_[:, 3]], 1).astype(np.float32).ravel()); me.attributes.new('turn', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', P_[:, [7, 8, 5]].ravel()); me.attributes.new('kind', 'INT', 'POINT').data.foreach_set('value', P_[:, 6].astype(np.int32)); o = bpy.data.objects.new('Trees', me); CN.objects.link(o); o.modifiers.new('Plant', 'NODES').node_group = ns['planter'](ns['kinds'])
say('trees planted')

# ---------- the cloth and its threads ----------
net = np.load(f'{F}/{SHAPES}/net.npz'); first = lambda part: np.load(next(f'{F}/{SHAPES}/{p}' for p in sorted(os.listdir(f'{F}/{SHAPES}')) if p.endswith(f'_{part}.npz')))['x']; put_kv('band'); silk_mat = ns['silk']() if EARLY else None; LIVE['open'] = lambda T: V(T, 'open'); scrap_mat = ns['silk'](True); del LIVE['open']; vec = ns['vec_attr']; OB = {}


def moonlike(mat, glow, col):
    """Lets a material turn into what it is as a moon: something that shines by itself."""
    T = Tree.__new__(Tree); T.mat, T.t, T.big = mat, mat.node_tree, False; T.out = next(n for n in T.t.nodes if n.type == 'OUTPUT_MATERIAL'); T.geo = T.t.nodes.new('ShaderNodeNewGeometry'); old = T.out.inputs[0].links[0].from_socket; T.t.links.new(T.shmix(V(T, 'ball') if mat is scrap_mat else T.mul(V(T, 'ball'), T.attr('moon')), old, T.n('ShaderNodeEmission', {'Color': col(T), 'Strength': T.mul(T.attr('e'), glow)})), T.out.inputs[0]); mat.cycles.emission_sampling = 'NONE'


moonlike(scrap_mat, .80, lambda T: T.mix(T.mul(T.attr('sea'), V(T, 'seas')), (1., .985, .945), (.88, .945, 1.06)))
a = text.index("def yarn("); exec(compile(text[a:text.index("if os.path.exists(f'{B}/threads.npz')")], 'scene.py', 'exec'), ns); yarn = ns['yarn'](); moonlike(yarn, .80 * .66, lambda T: (1., .965, .89, 1.))
T = Tree.__new__(Tree); T.mat, T.t = yarn, yarn.node_tree; o_ = next(n for n in T.t.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]; T.t.links.new(T.shadd(o_.links[0].from_socket, T.n('ShaderNodeEmission', {'Color': T.mix(V(T, 'cool'), (1., .70, .36), (1., .95, .86)), 'Strength': V(T, 'fray')})), o_)          # once it flies, the frayed edge is as bright as the cloth: it looked burnt
if EARLY:
    q = np.load(f'{D}/silk_band.npz'); n0, n1 = q['X'].shape[:2]; quad = lambda n0, n1: (lambda a: np.stack([a, a + 1, a + n1 + 1, a + n1], 1).astype(np.int32))((np.arange(n0 - 1)[:, None] * n1 + np.arange(n1 - 1)[None]).ravel()); f = quad(n0, n1); hole = net['whole_fade'].ravel(); f = f[(hole[f] > 0).any(1)]; far = 1 - .30 * np.asarray(ss(np.log(np.maximum(q['back'] - 6.8, 1.)), np.log(1800.), np.log(46000.))); OB['whole'] = mesh('Silk whole', first('whole'), f, silk_mat, CS, back=q['back'].ravel().astype(np.float32), side=q['side'].ravel().astype(np.float32), along=q['along'].ravel().astype(np.float32), fade=(far.ravel() * hole).astype(np.float32), wet=hole.astype(np.float32) * 0); OB['band'] = mesh('Silk band', first('band'), quad(1500, 200), silk_mat, CS, **{k: net[f'band_{k}'] for k in ('back', 'side', 'along', 'fade', 'wet')})
OB['scrap'] = mesh('Scrap', first('scrap'), net['scrap_f'], scrap_mat, CS, e=net['e'], sea=net['sea'], hole=net['hole'], **{k: net[f'scrap_{k}'] for k in ('back', 'side', 'along', 'wet')}); OB['threads'] = mesh('Threads', first('threads'), net['thread_f'], yarn, CS, e=net['thread_e'], moon=net['thread_moon'])
for k, o in OB.items(): vec(o, 'velocity', np.zeros((len(o.data.vertices), 3))); k != 'threads' and vec(o, 'smooth_n', np.zeros((len(o.data.vertices), 3)))
say('cloth ready')

# ---------- light ----------
new = bpy.data.collections.new; rec_land, rec_silk, rec_night, near_ = new('sun reaches: land'), new('sun reaches: silk'), new('starlight reaches: night land'), new('shadow from: land close by'); rec_land.children.link(CD); rec_silk.children.link(CS); rec_night.children.link(CN); near_all = new('shadow from: rock close by')
[c.objects.link(o) for c in (near_, near_all) for k in (CD, CN) for o in k.objects if not o.name.startswith(('land_day_mid', 'land_night_mid', 'land_day_far', 'land_night_far', 'Village', 'rocks of', *(('rocks_horn',) if c is near_all else ())))]; ns['kv'].clear(); g_ = LOOKS['band']; ns['Vector'] = ns['Vector']; a = text.index("def sun(name"); exec(compile(text[a:text.index("SD = sun_dir(")], 'scene.py', 'exec'), ns); sun = ns['sun']; SD = ns['sun_dir'](9., -60.); warm = np.array((1., .555, .22)); tiny = 1e-5
if EARLY: sun('Daylight on the land', SD, g_['sun'], warm, .8, rec_land, near_); sun('Day sky on the land', (-.25, .30, .92), g_['fill'], (.84, .79, .79), 150., rec_land, near_)
KEY = sun('Daylight in the silk', SD, g_['sunsilk'], warm, .8, rec_silk, near_all); FILL = sun('Day sky on the silk', (-.25, .30, .92), g_['fill'], (.90, .81, .76), 150., rec_silk, near_); STAR = sun('Starlight', (.62, -.42, .66), .56, (.53, .67, 1.), 26., rec_night, None); e_ = math.radians(6.); a_ = math.radians(-22.6); DUSK = sun('Last of the dusk', (math.sin(a_) * math.cos(e_), math.cos(a_) * math.cos(e_), math.sin(e_)), .085, (1., .58, .32), 30., rec_night, rec_night)
MOONL = sun('Moonlight', (0, -1, .2), tiny, (.80, .88, 1.), 3., rec_night, rec_night); MOONL.visible_glossy = False; GLINT = sun('Moon on the water', (0, -1, .2), tiny, (.86, .92, 1.), 4., rec_night, rec_night); GLINT.visible_diffuse = GLINT.visible_transmission = False


def lamp(name, watt, col, size, rec): l = bpy.data.lights.new(name, 'POINT'); l.energy = watt; l.color = col; l.shadow_soft_size = size; o = bpy.data.objects.new(name, l); o.visible_camera = o.visible_glossy = False; CX.objects.link(o); o.light_linking.receiver_collection = rec; o.light_linking.blocker_collection = rec; return o


LAMPS = [(s_, p_, lamp(f'Light of the band at {s_:.0f} m', p_ * 3400., (1., .56, .24), 5. if s_ > 0 else 2.2, rec_night)) for s_, p_ in ((-3.6, .20), (5., .8), (14., 1.8), (28., 2.6), (50., 3.4), (85., 4.4))]; CORNER = lamp('Light on the corner', 230., (1., .62, .27), 1., rec_silk)
w = bpy.data.worlds.new('Sky'); S.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); ns['nt'] = nt; a = text.index("def dome_node("); exec(compile(text[a:text.index("rec_night = bpy.data")], 'scene.py', 'exec'), ns)


def part(what):
    """The two skies taken apart: the night both have, and what the band adds to it."""
    def f(d): sky_.SHOT = 'band'; day_, night_, w, below = sky_.parts(d); sky_.SHOT = 'moon'; return dict(night=night_ * below, glow=day_ * .10 * w * below, seen=np.maximum(day_ - night_, 0) * w * below)[what]
    return f


BG = {}
def back(name, what): s_ = ns['dome_node'](name, part(what), 1.); BG[what if what not in BG else what + '2'] = s_.node.inputs[1]; return s_
def add(a, b): n = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(a, n.inputs[0]); nt.links.new(b, n.inputs[1]); return n.outputs[0]
wo = nt.nodes.new('ShaderNodeOutputWorld'); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(nt.nodes.new('ShaderNodeLightPath').outputs['Is Glossy Ray'], mx.inputs[0]); nt.links.new(add(back('light of the night', 'night'), back('light of the evening', 'glow')), mx.inputs[1]); nt.links.new(add(back('mirrored night', 'night'), back('mirrored evening', 'seen')), mx.inputs[2]); nt.links.new(mx.outputs[0], wo.inputs[0])

# ---------- camera and drawing ----------
from mathutils import Matrix, Vector
cam_ = bpy.data.cameras.new('Drone'); cam_.sensor_width = 36; cam_.clip_start = 5; cam_.clip_end = 3e5; co = bpy.data.objects.new('Drone', cam_); CX.objects.link(co); S.camera = co; args.setdefault('w', '1920'); W = G('w', 1920); ns['kv'].clear(); ns['kv'].update({k: v for k, v in dict(w=W, spp=G('spp', 56), noise=G('noise', .012), crop=args.get('crop')).items() if v is not None}); ns['W'] = W; ns['FILM'] = True
a = text.index("S.render.engine = 'CYCLES'"); exec(compile(text[a:text.index("if 'save' in kv")], 'scene.py', 'exec'), ns); C = ns['C']; VL = ns['V'] = S.view_layers[0]
VL.use_pass_z = False; VL.pass_alpha_threshold = 0.
for n_ in ('far', 'hit'): a_ = VL.aovs.add(); a_.name = n_; a_.type = 'VALUE'
for t_ in [m.node_tree for m in bpy.data.materials if m.node_tree]: o_ = t_.nodes.new('ShaderNodeOutputAOV'); o_.aov_name = 'hit'; o_.inputs['Value'].default_value = 1.; o_ = t_.nodes.new('ShaderNodeOutputAOV'); o_.aov_name = 'far'; q = t_.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = 1e-5; t_.links.new(t_.nodes.new('ShaderNodeCameraData').outputs['View Distance'], q.inputs[0]); t_.links.new(q.outputs[0], o_.inputs['Value'])
OUT = os.path.abspath(G('dir', 'out/finale')); os.makedirs(OUT, exist_ok=True); S.render.fps = int(FPS); S.frame_start, S.frame_end = 1, 2000; S.render.use_persistent_data = True; C.use_animated_seed = True; S.render.use_motion_blur = G('blur', 1) == 1; S.render.motion_blur_shutter = .5; S.render.motion_blur_position = 'CENTER'; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
KS = [int(v) for v in args['pick'].split(',')] if 'pick' in args else list(range(G('from', K0 if EARLY else LATE), min(G('to', K1), LATE - 1 if EARLY else K1) + 1, G('every', 1)))
for k in sorted({j for k in KS for j in range(k - 3, k + 4)}):          # three pictures more on both sides: the curve bends towards its first and last key, and the pictures there got a quarter more blur than their neighbours
    c = cam((k - 1) / FPS); r, u, f = cam_axes(c); m = Matrix(((r[0], u[0], -f[0]), (r[1], u[1], -f[1]), (r[2], u[2], -f[2]))); co.location = c['pos'].tolist(); co.rotation_mode = 'QUATERNION'; q_ = m.to_quaternion(); q_ = -q_ if 'last' in globals() and q_.dot(last) < 0 else q_; last = q_.copy(); co.rotation_quaternion = q_; cam_.lens = c['lens']; [co.keyframe_insert(w_, frame=k) for w_ in ('location', 'rotation_quaternion')]; cam_.keyframe_insert('lens', frame=k)
aim_at = lambda o, d: setattr(o, 'rotation_euler', Vector([float(v) for v in d]).to_track_quat('Z', 'Y').to_euler()); X_ = np.load(f'{D}/silk_band.npz') if EARLY else None; ROW = {s_: int(np.argmin(np.abs(X_['back'][:, 0] - 6.8 - s_))) for s_, _, _ in LAMPS} if EARLY else {}; SEAT = np.load(f'{F}/{SHAPES}/net.npz')['lamp_at']
say('ready to draw', len(KS), 'pictures')
from turns import Turns; TURNS = Turns()
drawn, begun = 0, time.time()
for k in KS:
    path = f'{OUT}/e_{k:04d}.exr'; t = (k - 1) / FPS
    if os.path.exists(path) or os.path.exists(f'{OUT}/p_{k:04d}.png'): continue
    if drawn and time.time() - begun - TURNS.waited + (time.time() - begun - TURNS.waited) / drawn > G('stop', 540): say('time is up'); break
    t1 = time.time(); S.frame_set(k); v = values(t); torn = t >= T_TEAR; Q = {}
    for part_, o in OB.items():
        there = os.path.exists(f'{F}/{SHAPES}/{k:04d}_{part_}.npz')
        if o.hide_render == there: o.hide_render = not there
        if not there: continue
        q = Q[part_] = dict(np.load(f'{F}/{SHAPES}/{k:04d}_{part_}.npz')); at = o.data.attributes
        if part_ == 'threads': y = q['x'].reshape(-1, 5, 3); m_ = y.mean(1, keepdims=True); q['x'] = (m_ + (y - m_) * (1 - .56 * float(ss(t, 21.05, 22.1) * (1 - ss(t, 25., 26.3))))).astype(np.float32)          # close up the threads of the band looked like roots: hair, until the moon hangs there with the thread of its still
        at['position'].data.foreach_set('vector', q['x'].ravel()); at['velocity'].data.foreach_set('vector', q['v'].astype(np.float32).ravel())
        if part_ != 'threads': at['smooth_n'].data.foreach_set('vector', (q['n'].astype(np.float32) / 32767).ravel())
        o.data.update()
    # numbers of the look
    look = dict(rockpale=1.3 - .3 * float(ss(t, 21.4, 24.6)), snowbump=.75 - .30 * float(ss(t, 21.4, 24.6)), gone=0. if not torn else float(run(t) + 31.8), patch=float(1 - ss(t, T_TEAR, T_TEAR + .5)), size=v['size'], closed=v['closed'], open=v['open'], hush=v['moon'], cool=v['cool'], fray=.30 * float(ss(t, 23.1, 24.2) * (1 - ss(t, 25.3, 26.2))), near=float(1 - .92 * ss(t, 22.75, 24.4)), ball=v['ball'], seas=v['seas'])
    for name, socks in NOW.items():
        for s_ in socks: s_.default_value = look[name]
    ev, mo = v['evening'], v['moon']; tint = np.array([1., 1., 1.]) * v['cool'] + warm * (1 - v['cool']) ; KEY.data.color = (tint * (1 - .30 * v['cool'])).tolist(); FILL.data.color = (np.array([.90, .81, .76]) * (1 - v['cool']) + np.array([.76, .82, .92]) * v['cool']).tolist(); KEY.data.energy = g_['sunsilk'] * v['shine']; FILL.data.energy = g_['fill'] * v['shine']; STAR.data.energy = .56 - .22 * float(ss(t, 21., 24.6)); DUSK.data.energy = .085 * ev + tiny; MOONL.data.energy = 3. * mo + tiny; GLINT.data.energy = 3. * .062 * mo + tiny; [aim_at(o, v['moon_from']) for o in (MOONL, GLINT)]
    amb = 2.4 + 1.3 * float(ss(t, 21.4, 25.2)); BG['night'].default_value = amb; BG['glow'].default_value = 2.4 * ev + tiny; BG['night2'].default_value = 1.; BG['seen'].default_value = ev + tiny
    for s_, p_, o in LAMPS:          # the lamps lie in the cloth and go where it goes
        i_ = [a for a, *_ in LAMPS].index(s_)
        if not torn: X = Q['whole']['x'].reshape(-1, 300, 3)[ROW[s_]]; at_ = X.mean(0) + (np.array([.36, -.93, 0.]) * 2.6 + np.array([-.6, 0., -1.5]) if s_ < 0 else 0); k_ = 1.
        elif s_ < 20: X = Q['scrap']['x'].reshape(-1, 900, 3); at_ = X[int(SEAT[i_, 0]), int(SEAT[i_, 1])] + np.array([0, 0, .4]) + (np.array([.36, -.93, 0.]) * 2.6 + np.array([-.6, 0., -1.5]) if s_ < 0 else 0) * (1 - float(ss(t, T_TEAR, T_TEAR + .4))); k_ = v['glow'] * (1 + 2.8 * float(ss(t, T_TEAR, T_TEAR + .5)))
        elif 'band' in Q: X = Q['band']['x'].reshape(1500, 200, 3); at_ = X[int(SEAT[i_, 0])].mean(0); k_ = 1.
        else: k_ = 0.; at_ = np.array(o.location)
        o.location = [float(a) for a in at_]; o.data.energy = p_ * 3400. * k_ + tiny
    CORNER.data.energy = 230. * float(1 - ss(t, T_TEAR, T_TEAR + .6)) + tiny; CORNER.location = [float(a) for a in ((Q['whole']['x'].reshape(-1, 300, 3)[ROW[-3.6]] if not torn else Q['scrap']['x'].reshape(-1, 900, 3)[int(SEAT[0, 0]), int(SEAT[0, 1])][None]).mean(0) + np.array([.36, -.93, 0.]) * 4. + np.array([-1.5, 0., .5]))]
    TURNS.take(); t2 = time.time(); S.render.filepath = path[:-4] + '_part.exr'; bpy.ops.render.render(write_still=True); TURNS.done(); os.replace(path[:-4] + '_part.exr', path); drawn += 1; say(f'picture {k} ({t:.2f} s): ready after {t2-t1:.1f} s, drawn in {time.time()-t2:.1f} s, memory', [l.split()[1] for l in open('/proc/self/status') if l.startswith('VmHWM')][0], 'kB,')
say('finished', drawn, 'pictures')
