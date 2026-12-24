"""build.py - the whole monk. args: [mask] rebuild the mask part, [out=path]"""
from kit import *
from canvas import *
import face, robe, beard, mask, json
from robe import ell
t0 = time.time()
say = lambda *a: print(round(time.time() - t0, 1), *a)
PM = TMP + 'p_mask.blend'
if 'mask' in sys.argv or not os.path.exists(PM):
    fresh()
    c = bpy.context.scene.collection
    a = bpy.data.armatures.new('tmp')
    r = bpy.data.objects.new('tmp', a)
    c.objects.link(r)
    mk, vo, ey, sh = mask.make(r, c)
    for o in [mk, vo, ey]:
        o.parent = None
        o.modifiers['rig'].object = None
    bpy.data.libraries.write(PM + '.t', set([mk, vo, ey] + sh), fake_user=True)
    os.replace(PM + '.t', PM)
    say('mask part written', len(sh))
fresh()
col = bpy.data.collections.new('MASTER')
bpy.context.scene.collection.children.link(col)
tmpc = bpy.data.collections.new('tmp')
bpy.context.scene.collection.children.link(tmpc)
body, rig = mh.build('master', face.SH, 2.25, col)
B = robe.Body(body, rig)
say('body')

# ---------------------------------------------------------------- cloth picture: one canvas for every garment (metres)
cv = Canvas((0, 0, 4.2, 3.0), 4096)
S = cv.stroke
rg = np.random.default_rng(17)

M = {}
def cloth(name, a, b, c, **k):
    k.setdefault('edge', .06)
    k.setdefault('deep_edge', -.50)
    k.setdefault('rim_w', .34)
    k.setdefault('bounce', .06)
    M[name] = (name, a, b, c, k)
    return name


R_ = robe.robe(B, tmpc, [])
rob, rw, rpin, ln, (nr, nc) = R_
say('robe')
# lines in the valleys of the folds; the sheet spans 0..3 across, heights are true
top, bot = robe.BELT, robe.HEM
def ucol(ph):
    return np.clip((ph - .1) / (2 * np.pi - .2), 0, 1) * 3.0
for i, (p, lean, s, ww) in enumerate(ln):
    p = p % (2 * np.pi)
    for e, w, z0, z1 in ((1.02, .0050, .20, .97), (-1.02, .0042, .32, .80), (.45, .0026, .55, 1.0)):
        a = max(s + .08, z0 * rg.uniform(.7, 1.1))
        pts = [(ucol(p + lean * t + e * ww * (.55 + .45 * t)), top + (bot - top) * t) for t in np.linspace(a, min(1, z1 * rg.uniform(.9, 1.02)), 6)]
        if pts[0][0] > .14 and pts[0][0] < 2.86:
            S(pts, w * 1.25, taper=(0, .15), peak=.6)
    # a dark wedge in every valley, widest halfway down, and a shorter one straight from the belt
    for e, w, a, b in ((1.10, .046, .03, .93), (-1.12, .030, .00, .60)):
        pts = [(ucol(p + lean * t + e * ww * (.55 + .45 * t)), top + (bot - top) * t) for t in np.linspace(a, b * rg.uniform(.85, 1.04), 6)]
        if pts[0][0] > .13 and pts[0][0] < 2.87:
            S(pts, w, ch=2, taper=(.12, 0), peak=.45)
for x, z0, z1, d in ((.45, 1.40, 1.62, .10), (.62, 1.40, 1.70, .08), (1.1, 1.41, 1.6, .05), (1.5, 1.41, 1.66, 0), (1.85, 1.41, 1.58, -.05), (2.35, 1.40, 1.70, -.08), (2.55, 1.40, 1.60, -.10)):
    S([(x, z0), (x + d * .4, (z0 + z1) / 2), (x + d, z1)], .0044, taper=(.6, 0), peak=.1)
for x in np.arange(.2, 2.9, .105):         # gathers just below the belt
    l = rg.uniform(.05, .16)
    S([(x, top - .02), (x + rg.uniform(-.01, .01), top - .05 - l)], .0036, taper=(1, 0), peak=.1)
du = 3.0 / (nc - 1)
for x in (3 * du, 3.0 - 3 * du):           # gold cord beside the red trim, and a dark seam
    S([(x, bot - .02), (x, 1.96)], .0100, ch=1, taper=(1, 1), smooth=False)
    S([(x + (.0075 if x < 1 else -.0075), bot + .07), (x + (.0075 if x < 1 else -.0075), 1.96)], .0032, taper=(1, 1), smooth=False)
dz = (top - bot) / 47
S([(0, bot + 3 * dz), (3.0, bot + 3 * dz)], .0072, ch=1, taper=(1, 1), smooth=False)
S([(3 * du, bot + 3 * dz + .0062), (3 - 3 * du, bot + 3 * dz + .0062)], .0026, taper=(1, 1), smooth=False)
# sleeve art: 52 columns x .02, 39 rows x .02, cuff in the last three
z3 = 1.9 - 36 * .02
S([(3.09, z3), (4.15, z3)], .0072, ch=1, taper=(1, 1), smooth=False)
S([(3.09, z3 + .0062), (4.15, z3 + .0062)], .0026, taper=(1, 1), smooth=False)
for a0, w0, a, b in ((.9, .34, .35, .90), (-.75, .30, .3, .84), (2., .30, .35, .8), (-2.1, .36, .4, .9), (.2, .26, .58, .91), (-1.5, .26, .60, .88), (1.5, .24, .62, .9)):
    for e, w in ((1, .0046), (-1, .0034)):
        x = lambda t: 3.1 + ((a0 + e * w0) % (2 * np.pi)) / (2 * np.pi) * 1.04
        S([(x(0), 1.9 - .78 * a), (x(0) + .004, 1.9 - .78 * (a + b) / 2), (x(0), 1.9 - .78 * b)], w, taper=(0, .1), peak=.6)
for a0, w0, a, b in ((.9, .34, .45, .91), (-.75, .30, .4, .90), (2., .30, .45, .85), (-2.1, .36, .5, .91), (.2, .26, .62, .915), (-1.5, .26, .60, .90)):
    x = 3.1 + ((a0 + 1.05 * w0) % (2 * np.pi)) / (2 * np.pi) * 1.04
    S([(x, 1.9 - .78 * a), (x + .003, 1.9 - .78 * (a + b) / 2), (x, 1.9 - .78 * b)], .030, ch=2, taper=(0, .6), peak=.8)
for t, x0, x1 in ((.385, .10, .42), (.455, .05, .36), (.53, .12, .40), (.41, .60, .82), (.49, .56, .80)):
    S([(3.1 + x0, 1.9 - .78 * t), (3.1 + (x0 + x1) / 2, 1.9 - .78 * (t + .018)), (3.1 + x1, 1.9 - .78 * (t - .008))], .0044, taper=(0, 0))
# mantle art: 120 x .0125 across, 19 x .02 down
for p, am, wd in robe.MFOLD:
    for e, w, a, b in ((1., .0052, .07, .33), (-1., .0040, .12, .30)):
        x = ((p + e * wd) % (2 * np.pi)) / (2 * np.pi) * 1.5
        a, b = a * rg.uniform(.8, 1.3), b * rg.uniform(.9, 1.05)
        S([(x, 2.4 + a), (x + .004, 2.4 + (a + b) / 2), (x, 2.4 + b)], w, taper=(0, .4), peak=.75)
    x = ((p + 1.05 * wd) % (2 * np.pi)) / (2 * np.pi) * 1.5
    S([(x, 2.4 + .06), (x, 2.4 + .22), (x, 2.4 + .37)], .030, ch=2, taper=(0, .7), peak=.85)
# hood art
for p0, sp in ((.18, .3), (.42, .5), (.66, .2), (.86, -.1), (-.25, .4), (-.50, .4), (-.72, .1), (-.90, -.1)):
    for e, w in ((.085, .0052), (-.085, .0040)):
        f = lambda b: (1.6 + 1.3 * ((p0 * (1 + sp * b * .4) + e) + 1) / 2, 2.42 + .5 * b)
        S([f(.12), f(.4), f(.78)], w, taper=(0, 0))
# sash and under-robe
_, uln = robe.folds(np.zeros(1), np.zeros(1), 5, 11)
UX = lambda p: 3.02 + ((p + np.pi) % (2 * np.pi)) / (2 * np.pi) * 1.14
UY = lambda t: .16 + (1 - t) * .88
for p, lean, s_, ww_ in uln:
    ww_ = ww_ * 1.6
    for e, w, ch, a, b in ((1.02, .0058, 0, .12, .97), (-1.02, .0042, 0, .3, .8), (1.10, .034, 2, .05, .9), (.3, .0030, 0, .5, .98)):
        q = [(UX(p + lean * t + e * ww_ * (.55 + .45 * t)), UY(t)) for t in np.linspace(a, b * rg.uniform(.88, 1.0), 6)]
        if max(x for x, _ in q) - min(x for x, _ in q) < .3:
            S(q, w, ch=ch, taper=(0, .1), peak=.6)
S([(3.0, UY(.965)), (4.2, UY(.965))], .0050, taper=(1, 1), smooth=False)
for i in range(30):
    x, z = rg.uniform(0, 1.3), rg.uniform(.02, .12)
    l = rg.uniform(.08, .30)
    S([(3.0 + .1 * 0 + x * .9, z), (3.0 + (x + l / 2) * .9, z + rg.uniform(-.008, .008)), (3.0 + (x + l) * .9, z + rg.uniform(-.01, .01))], .0040, taper=(0, 0))
cim = cv.image('cloth_art')
INK = ('#1a1a3e', '#0d0b26')
tx = art(cim, INK, second=('#f0c468', '#a8643e'), tone=('#28306a', '#15183f'), tone_a=.9)
blue = look.toon('M_robe', P['robe'], P['robe_s'], P['robe_d'], edge=.10, deep_edge=-.42, rim_w=.32, bounce=.015, tex=tx)
red = look.toon('M_trim', '#d62b3b', '#8c1733', '#4e0b28', edge=.10, deep_edge=-.42, rim_w=.32, bounce=.08, tex=art(cim, ('#4a0a22', '#2a0618'), second=('#f0c468', '#a8643e')))
lining = look.toon('M_lining', '#8e1b34', '#5a0f2c', '#320822', edge=.15, deep_edge=-.35, rim=.6, rim_w=.25, bounce=.03)
navy = look.toon('M_hood_in', '#232a58', '#15163a', '#0b0a24', edge=.2, deep_edge=-.3, rim=.5, rim_w=.22, bounce=0)
sashm = look.toon('M_sash', '#c4263a', '#7c1431', '#430926', edge=.08, deep_edge=-.45, tex=art(cim, ('#4a0a22', '#2a0618')))
under = look.toon('M_under', '#cfc3da', '#8278ae', '#4f467e', edge=.06, deep_edge=-.45, bounce=.10, tex=art(cim, ('#5a4e84', '#352c60'), tone=('#a197c4', '#665c96'), tone_a=.9))
wm, lcv = beard.white()
furm = look.toon('M_fur', '#b4b0cd', '#746fa0', '#46417a', edge=.02, deep_edge=-.45, rim_w=.40, bounce=.08, tex=art(bpy.data.images['lock_art'], ('#5f5a8c', '#332e60')))
wrapm = look.toon('M_wrap', P['wrap'], P['wrap_s'], P['wrap_d'], edge=.05, deep_edge=-.5, rim_w=.32)
wood = look.toon('M_wood', '#a0623a', '#5e3233', '#331824', edge=.06, spec='#ffd9a0', spec_pow=.965)
strap = look.toon('M_strap', '#c4263a', '#7c1431', '#430926')
ropem = look.toon('M_rope', P['rope'], P['rope_s'], P['rope_d'], edge=.02, deep_edge=-.5, rim_w=.36)
beadm = look.toon('M_bead', '#a4552f', '#5f2b2a', '#321321', edge=.10, deep_edge=-.35, rim_w=.34, spec='#ffdcae', spec_pow=.945)
pale = look.toon('M_pale', '#f8edd2', '#a89cca', '#665b9c', edge=.05, deep_edge=-.4, rim_w=.34, spec='#ffffff', spec_pow=.945)
silk = look.toon('M_silk', '#d8293c', '#8c1733', '#4e0b28', edge=.05)
cord = silk
say('materials')

for m in (blue, red, lining):
    rob.data.materials.append(m)
sl = []
for s in (1, -1):
    o, w, p = robe.sleeve(B, tmpc, [blue, red, lining], s)
    sl.append((o, w, p))
man, mw, MV, MG = robe.mantle(B, col, [blue, navy])
fu, fw, fuv = robe.fur(B, col, furm, MV, MG, blue)
(ho, hw), (hr, hrw) = robe.hood(B, col, [blue, navy])
set_uv(fu, np.where(fuv < 0, .999, lcv.uv(np.maximum(fuv, 0))))
say('mantle hood')
# one robe object: body sheet and both sleeves
V = [co(rob)] + [co(o) for o, _, _ in sl]
F, MI, UV, o_ = [], [], [], 0
for o in [rob] + [q[0] for q in sl]:
    l = o.data.uv_layers['art'].data
    for p in o.data.polygons:
        F.append(tuple(i + o_ for i in p.vertices))
        MI.append(p.material_index)
        UV += [tuple(l[i].uv) for i in p.loop_indices]
    o_ += len(o.data.vertices)
ob = mesh('robe', np.vstack(V), F, col, [blue, red, lining, lining])
ob.data.polygons.foreach_set('material_index', MI)
# sleeve uv is in metres, robe_body too, both go through the canvas; body uv was already in metres
set_uv(ob, cv.uv(np.array(UV)))
RW = np.vstack([rw] + [q[1] for q in sl])
PIN = np.concatenate([rpin] + [q[2] for q in sl])
B.put(ob, RW)
group(ob, 'pin', PIN)
ob['sim'] = 'cloth'
for o in [rob] + [q[0] for q in sl]:
    bpy.data.objects.remove(o)
for o, w in ((man, mw), (fu, fw), (ho, hw), (hr, hrw)):
    B.put(o, w)
for o in (man, ho, hr):
    l = o.data.uv_layers['art'].data
    a = np.empty(len(l) * 2)
    l.foreach_get('uv', a)
    l.foreach_set('uv', cv.uv(a.reshape(-1, 2)).ravel())

# ---- under-robe: collar piece on the chest and a skirt of its own
w, fy, by = B.torso(robe.BELT)
nz, n = 40, 96
zs = np.linspace(robe.BELT + .02, .30, nz)
th = np.linspace(0, 2 * np.pi, n, endpoint=False)
U_ = []
for z in zs:
    t = np.clip((robe.BELT - z) / (robe.BELT - .30), 0, 1)
    e = t ** .9
    fo, _ = robe.folds(th, np.full(n, t), 5, 11, w=.256, amp=.045)
    x, y = ell(th, (w + .015) * (1 - e) + .345 * e + fo, (-fy + .015) * (1 - e) + .275 * e + fo, (by + .015) * (1 - e) + .30 * e + fo)
    U_.append(np.stack([x, y + .01, np.full(n, z)], 1))
uo = mesh('underrobe', np.array(U_).reshape(-1, 3), [q[::-1] for q in robe.grid_faces(nz, n, True)], col, [under, under])
v = co(uo)
ix = {k: i for i, k in enumerate(B.names)}
Q = np.zeros((len(v), len(B.names)))
t = smooth(robe.BELT, .6, v[:, 2])
sd = smooth(-.10, .10, v[:, 0])
Q[:, ix['pelvis']] = 1 - .75 * t
Q[:, ix['thigh_l']], Q[:, ix['thigh_r']] = .75 * t * sd * .75, .75 * t * (1 - sd) * .75
Q[:, ix['calf_l']], Q[:, ix['calf_r']] = .75 * t * sd * .25, .75 * t * (1 - sd) * .25
B.put(uo, Q)
group(uo, 'pin', smooth(robe.BELT - .12, robe.BELT - .02, v[:, 2]))
uo['sim'] = 'cloth'
uu = np.tile(np.arange(n), nz)
loops = np.empty(len(uo.data.loops), int)
uo.data.loops.foreach_get('vertex_index', loops)
lu = np.stack([3.02 + ((loops % n + n // 2) % n) / n * 1.14, UY(np.clip((robe.BELT - v[loops, 2]) / (robe.BELT - .30), -.02, 1))], 1)
lp = lu.reshape(-1, 4, 2)
wrapd = np.ptp(lp[:, :, 0], axis=1) > .5
lp[wrapd, :, 0] = np.where(lp[wrapd, :, 0] < 3.5, 4.16, lp[wrapd, :, 0])
set_uv(uo, cv.uv(lp.reshape(-1, 2)))
# chest: two crossing collars
ph = np.linspace(-1.5, 1.5, 40)
zz = np.linspace(robe.BELT, 1.955, 26)
C_ = []
for z in zz:
    w_, f_, b_ = B.torso(z)
    q = np.clip((z - 1.78) / .165, 0, 1)
    w_ = min(w_, np.interp(z, [1.34, 1.5, 1.70, 1.80, 1.86, 1.955], [.30, .33, .33, .27, .19, .105]))
    x, y = ell(ph, w_ + .012, (-f_ + .014) * (1 - q) + .108 * q, .1)
    C_.append(np.stack([x, y + .01, np.full(40, z)], 1))
uc = mesh('undercollar', np.array(C_).reshape(-1, 3), robe.grid_faces(26, 40), col, [under])
set_uv(uc, np.zeros((26 * 40, 2)) + [.5, .999])
B.put(uc, B.skin(uc, only=B.arm < .3, key='torso', drop=('upperarm', 'lowerarm', 'thigh')))
sa = robe.band(B, col, sashm, robe.BELT - .085, robe.BELT + .095, .066, 'sash')
v = co(sa)
set_uv(sa, cv.uv(np.stack([3.0 + (np.arctan2(v[:, 0], v[:, 1]) / (2 * np.pi) + .5) * 1.15, .005 + (v[:, 2] - robe.BELT + .085) / .18 * .13], 1)))
W = np.zeros((len(v), len(B.names)))
t = smooth(robe.BELT - .06, robe.BELT + .09, v[:, 2])
W[:, ix['pelvis']], W[:, ix['spine_01']] = 1 - t, t
B.put(sa, W)
wr, ww = robe.wraps(B, col, wrapm)
B.put(wr, ww)
sd_, sw = robe.sandals(B, col, wood, strap)
B.put(sd_, sw)
say('garments')

# ---------------------------------------------------------------- face, hands, feet
fo_, fw_, eyes_, ec = face.head(B, col)
B.put(fo_, fw_)
skin = look.toon('M_skin', *face.SKIN, edge=.05, deep_edge=-.62, rim_w=.34)
hs = face.hands(B, col)
for o, w in hs:
    B.put(o, w)
ft, fw2 = face.feet(B, col, skin, wrapm)
B.put(ft, fw2)
say('face hands feet')

# ---------------------------------------------------------------- what swings
ch = beard.Chains()
sk = beard.Skin([ob, man, sa])
bo, mo = beard.beard(ch, sk, col, wm, lcv, cord, beard.Skin([fo_]))
be = beard.beads(ch, sk, col, beadm, pale, silk)
ro = beard.belt(B, ch, col, ropem, silk)
ch.bones(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for k in 'lr':
    b = rig.data.edit_bones.new('eye_' + k)
    c = Vector(ec[k][0]) + Vector((0, .0045, 0))
    b.head, b.tail = c, c + Vector((0, -.05, 0))
    b.parent = rig.data.edit_bones['head']
bpy.ops.object.mode_set(mode='OBJECT')
for o in [bo, mo, be, ro] + eyes_:
    B.bind(o)
say('chains', len(rig.data.bones))

# ---------------------------------------------------------------- mask
with bpy.data.libraries.load(PM) as (a, b):
    b.objects = list(a.objects)
sc = bpy.data.collections.new('mask_shards')
col.children.link(sc)
for o in b.objects:
    if o.name.startswith('shard'):
        sc.objects.link(o)
        mw_ = o.matrix_world.copy()
        o.parent, o.parent_type, o.parent_bone = rig, 'BONE', 'head'
        hb = rig.data.bones['head']
        o.matrix_parent_inverse = (hb.matrix_local @ Matrix.Translation((0, hb.length, 0))).inverted()
        o.hide_render = o.hide_viewport = True
    else:
        if o.name == 'mask_void':          # a dark head inside the hood instead of the face, as long as the mask is on
            q = [(math.sin(a) * math.cos(b) * .098, -.055 + math.cos(a) * math.cos(b) * -.125, 2.085 + math.sin(b) * .135) for b in np.linspace(-1.5, 1.5, 16) for a in np.linspace(0, 2 * np.pi, 32, endpoint=False)]
            me_ = bpy.data.meshes.new('mask_void')
            me_.from_pydata(q, [], robe.grid_faces(16, 32, True))
            me_.polygons.foreach_set('use_smooth', [True] * len(me_.polygons))
            me_.materials.append(o.data.materials[0])
            o.vertex_groups.clear()
            o.data = me_
            group(o, 'head', np.ones(len(q)))
        col.objects.link(o)
        o.modifiers['rig'].object = rig
        o.parent = rig

# ---------------------------------------------------------------- collision body
c2 = body.copy()
c2.data = body.data.copy()
c2.name = 'master_hit'
col.objects.link(c2)
c2.modifiers.clear()
bpy.context.view_layer.objects.active = c2
m = c2.modifiers.new('r', 'REMESH')
m.mode, m.voxel_size = 'VOXEL', .022
m2 = c2.modifiers.new('s', 'SMOOTH')
m2.iterations, m2.factor = 8, .5
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(c2.evaluated_get(dg))
c2.modifiers.clear()
c2.data = me
v = co(c2)
# without hands and feet edges: only trunk, arms to the wrist, legs
c2.vertex_groups.clear()
setco(c2, v + np.array([x.normal for x in c2.data.vertices]) * .004)
B.put(c2, B.skin(c2, k=4))
c2.hide_render = True
c2.display_type = 'WIRE'
body.hide_render = True
bpy.data.objects.remove(body)
bpy.data.collections.remove(tmpc)
say('hit body', len(v))

# ---------------------------------------------------------------- thickness, smoothness, ink
def mods(o, sub=1, thick=None, width=2., face_=2, blur=0, mo=1, mr=None, off=-1):
    if sub:
        m = o.modifiers.new('sub', 'SUBSURF')
        m.levels, m.render_levels = 0, sub
    if thick:
        m = o.modifiers.new('thick', 'SOLIDIFY')
        m.thickness, m.offset, m.material_offset, m.material_offset_rim = thick, off, mo, mr if mr is not None else 0
    look.outline(o, width, blur=blur, face=face_)
mods(ob, 1, .012, 2.2, 2, mo=2)
mods(uo, 1, .006, 1.8, 2)
mods(uc, 1, None, 1.6, 2)
mods(man, 1, .012, 2.1, 2)
mods(fu, 0, None, 1.0, 0)
mods(ho, 1, .010, 2.2, 3)
mods(hr, 1, None, 1.9, 1)
mods(sa, 1, None, 1.9, 1)
mods(wr, 0, None, 1.5, 0)
mods(sd_, 0, None, 1.8, 0)
mods(fo_, 2, None, 1.5, 4, blur=1)
for o, _ in hs:
    mods(o, 2, None, 1.6, 2, blur=1)
mods(ft, 1, None, 1.6, 1)
for o in (bo, mo):
    mods(o, 1, None, 1.7, 1)
mods(be, 0, None, 1.7, 0)
mods(ro, 0, None, 1.6, 0)
for o in eyes_:
    pass
col['part'] = 'master'
# saved state: mask on
for n in ('moustache', 'master_face', 'eye_l', 'eye_r'):
    bpy.data.objects[n].hide_render = True
rig.show_in_front = True
out = next((a[4:] for a in sys.argv if a.startswith('out=')), TMP + 'w.blend')
bpy.context.preferences.filepaths.save_version = 0
for im in bpy.data.images:
    if im.packed_file is None and im.has_data:
        im.pack()
bpy.ops.wm.save_as_mainfile(filepath=out + '.t', compress=True, copy=True)
os.replace(out + '.t', out)
say('written', out, os.path.getsize(out) // 1000000, 'MB', {o.name: len(o.data.vertices) for o in col.objects if o.type == 'MESH'})
