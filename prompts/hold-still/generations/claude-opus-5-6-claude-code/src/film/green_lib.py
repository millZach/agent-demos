"""builds the tree library -> share/green_forest_lib.blend (every tree = one collection, foot at the origin).
Names: green_<kind>_<n> = light (one mesh, for 40 m and more), green_<kind>_<n>_hi = the same tree with real needles (instances, for 8 to 60 m)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from green_bpy import *
import green_trees as T
from green_mesh import quat
import green_mesh as G
BARK = dict(white=('white', 'bark_brown_02', (.86, .84, .82), .55, .95, .8, 1., (.13, .15, .035)), red=('red', 'pine_bark', (.72, .55, .48), .7, .60, .85, 1., (.12, .13, .03)), sugar=('sugar', 'pine_bark', (1., .80, .70), .9, .85, .8, 1., None), jeffrey=('jeffrey', 'pine_bark', (1.15, .80, .58), 1.1, 1.0, .8, 1., None),
            cedar=('cedar', 'japanese_cedar_bark', (1.0, .66, .48), 1.05, .95, .85, 1., None), youngfir=('young', 'bark_brown_01', (.8, .8, .8), .5, .9, .8, .6, None), youngseq=('yseq', 'japanese_cedar_bark', (1.0, .62, .46), 1.1, .9, .85, 1., None), sequoia=('seq', 'japanese_cedar_bark', (1.22, .66, .47), 1.12, 1.45, .85, 1.3, None))
# kind: list of (height, seed, extra)
LIB = dict(white=[(52, 1, {}), (44, 2, {}), (36, 3, dict(base=.25)), (58, 4, dict(flat=.35)), (47, 5, dict(base=.45, thin=.8))], red=[(48, 11, {}), (56, 12, dict(flat=.25)), (38, 13, dict(base=.3))], sugar=[(60, 21, dict(flat=1.)), (50, 22, {}), (64, 23, dict(flat=1.5, base=.5))],
           jeffrey=[(42, 31, dict(flat=.8)), (50, 32, dict(flat=1.2))], cedar=[(40, 41, {}), (32, 42, dict(base=.18)), (46, 43, dict(flat=.3))], youngfir=[(1.2, 51, {}), (3., 52, {}), (6., 53, {}), (10., 54, {}), (15., 55, dict(base=.10)), (22., 56, dict(base=.16))], youngseq=[(2., 61, {}), (6.2, 62, {}), (18., 63, {}), (34., 64, {})], oldseq=[(76, 0, {}), (82, 1, {}), (70, 2, {})], snag=[(28, 71, {}), (40, 72, {}), (14, 73, {})])
UNITS = {'fir': lambda s, d: G.fir_bough(s, d), 'firplate': lambda s, d: G.fir_bough(s + 40, d, flat=.10, full=1.5), 'pine': lambda s, d: G.pine_bough(s, d), 'cedar': lambda s, d: G.cedar_bough(s, d)}

import green_boughs as N_; UNITS.update(N_.UNITS); leaf_of = lambda u: N_.MAT.get(u, u.replace('plate', ''))          # which leaf material a bough unit wears

def bark(k):
    n = BARK[k]; m = bpy.data.materials.get('green_bark_' + n[0]); return m or bark_mat(n[0], n[1], n[2], n[3], n[4], .9, n[6], n[7], relief=k not in ('youngfir', 'youngseq'))


def units(unit, d, nb=6):
    n = f'green_u_{unit}_{d}'; c = bpy.data.collections.get(n)
    if c: return c
    c = coll(n, hide=True); M = leaf_mat(leaf_of(unit))
    if unit[:3] == 'seq': l = [G.sequoia_spray(j + 21, detail=.5 if d >= 1 else 0) for j in range(5)]
    for j in range(nb): obj(f'{n}_{j}', mesh(f'{n}_{j}', G.cord_bough(j + 1, **(G.CORDS if d >= 1 else G.CORDS_LO)) if unit == 'seqold' else G.sequoia_bough(j + 1, l, n=84) if unit[:3] == 'seq' else UNITS[unit](j + 1, d), M), c)
    return c


FAR_OLD = float(argv().get('far', 1.))          # strips look lighter than round cords: they get darker leaves
_light = {}
def light(unit):
    if unit not in _light: _light[unit] = [T.light_unit(unit, j + 1) for j in range(4)]
    return _light[unit]


def tree(name, kind, H, seed, hi=None, **k):
    """makes the collection `name`. hi = detail of the boughs (2 closest, 1, 0) as instances; None = one light mesh"""
    C = coll(name, hide=True); dead = kind == 'snag'
    if kind == 'oldseq':
        import green_crown as K
        from green_today import limb_mat
        t = K.load(f'open_made{seed}'); t['unit'] = 'sequoia'; import green_airy as AI; b = t['bough']; b['tint'] = AI.shade(b); lm = bpy.data.materials.get('green_limb') or limb_mat(); tk, tu = T.giant_trunk(t['trunk'], 26, (200, 150) if hi is not None else (72, 60), seed + 50); tk, tu = T.rooted(tk, tu, 200 if hi is not None else 72, seed); obj(name + '_trunk', mesh(name + '_trunk', tk, giant_mat(), True, tu), C); obj(name + '_wood', mesh(name + '_wood', G.join([t['wood'], t['dead'], T.top_wood(min(t['H'], (AI.crown_top(t['bough']) - .5) / .988), seed)]), lm, True), C); b['idx'] = b['idx'] % 6
        if hi is None: s = T.joined(t, light('seqold')); obj(name + '_green', mesh(name + '_green', s, leaf_mat('seqold', FAR_OLD, '_far')), C); print(name, len(b['pos']), 'boughs', len(s['f']), 'tris', flush=True)
        else: instancer(name + '_green', C, units('seqold', hi), b['pos'], quat(b['R']), b['scl'], b['idx'], b['tint'], b['brown'])
        return C
    if kind == 'youngseq':                                            # the same growth as our own tree, other seeds
        import film
        from green_hero import Hero
        from green_mesh import rot_to
        h = Hero(seed); a = float(np.interp(H, film._H[:-1, 1], film._H[:-1, 0])); st = h.state(a, near=99. if H < 10 else (5. if hi is None else 9.), cones=False); s, uv = h.stem(a, ns=12); obj(name + '_trunk', mesh(name + '_trunk', s, bark(kind), True, uv), C); obj(name + '_wood', mesh(name + '_wood', G.join(st['wood']), bpy.data.materials.get('green_wood') or wood_mat(), True), C); q = st['spray']; R = rot_to(q['dir'], q['spin']); b = st.get('bough')
        if hi is None:
            sp = [G.sequoia_spray(j + 21, detail=-1) for j in range(4)]; L = [T.joined(dict(bough=dict(pos=q['pos'], R=R, scl=q['scl'], idx=q['idx'], tint=q['tint'], brown=q['brown'])), sp)]
            if b: L.append(T.joined(dict(bough=b), light('sequoia')))
            s = G.join(L); obj(name + '_green', mesh(name + '_green', s, leaf_mat('sequoia', .75, '_far')), C); print(name, H, 'sprays', len(q['pos']), 'light tris', len(s['f']), flush=True)
        else:
            c = bpy.data.collections.get('green_u_seqspray')
            if not c:
                c = coll('green_u_seqspray', hide=True)
                for j in range(6): obj(f'green_u_seqspray_{j}', mesh(f'green_u_seqspray_{j}', G.sequoia_spray(j + 21, detail=.5), leaf_mat('sequoia')), c)
            instancer(name + '_sprays', C, c, q['pos'], quat(R), q['scl'], q['idx'] % 6, q['tint'], q['brown'])
            if b: instancer(name + '_green', C, units('sequoia', hi), b['pos'], quat(b['R']), b['scl'], b['idx'] % 6, b['tint'], b['brown'])
        return C
    t = T.conifer('white' if dead else kind, H, seed, dead=dead, lite=hi is None, **k); bm = wood_mat('green_snagwood', (.095, .078, .062), (.285, .245, .205)) if dead and not bpy.data.materials.get('green_snagwood') else (bpy.data.materials['green_snagwood'] if dead else bark(kind))
    wm = bpy.data.materials.get('green_wood') or wood_mat()
    if kind == 'cedar': t['trunk'], t['uv'] = T.giant_trunk(t['trunk'], 16, (150, 150) if hi is not None else (40, 40), seed, .040, [], .5, .45); bm = giant_mat('cedar2', .042, (.96, .98, 1.02))
    elif hi is not None and H > 25 and not dead: t['trunk'], t['uv'] = T.giant_bark(t['trunk'], 16, True, seed, dict(white=.17, red=.15, sugar=.24, jeffrey=.30, cedar=.20)[kind], .55, .35)
    if H > 9: ns_ = {True: 230 if hi is not None and H > 25 and not dead else 16}.get(kind != 'cedar', 150 if hi is not None else 40); t['trunk'], t['uv'] = T.rooted(t['trunk'], t['uv'], ns_, seed)
    o = obj(name + '_trunk', mesh(name + '_trunk', t['trunk'], bm, True, t['uv']), C)
    if t['wood'] is not None: obj(name + '_wood', mesh(name + '_wood', t['wood'], wm, True), C)
    if 'bough' in t:
        b = t['bough']
        if hi is None: s = T.joined(t, light(t['unit'])); obj(name + '_green', mesh(name + '_green', s, leaf_mat(leaf_of(t['unit']), .62 if t['unit'] == 'sequoia' else .64 if t['unit'] in N_.LIGHT else .85, '_far')), C); n = len(s['f'])
        else: instancer(name + '_green', C, units(t['unit'], hi), b['pos'], quat(b['R']), b['scl'], b['idx'], b['tint'], b['brown']); n = len(b['pos'])
        print(name, kind, H, 'boughs', len(b['pos']), 'light tris' if hi is None else 'instances', n, flush=True)
    return C


def build(kinds=None, his=(), lights=True, n=99):
    for k, l in LIB.items():
        if kinds and k not in kinds: continue
        for j, (H, sd, x) in enumerate(l[:n]):
            if lights: tree(f'green_{k}_{j}', k, H, sd, None, **x)
            if his and k != 'snag': tree(f'green_{k}_{j}_hi', k, H, sd, 1 if H > 12 else 2, **x)


if __name__ == '__main__':
    import green_bpy; green_bpy.SMALL = True; A = argv(); clean(); build(A['kinds'].split(',') if 'kinds' in A else None, his=(1,) if 'lo' not in A else (), n=int(A.get('n', 99))); sc = bpy.context.scene
    for c in bpy.data.collections: c.use_fake_user = True
    bpy.context.preferences.filepaths.save_version = 0
    P_ = '/root/work/holdstill/share/green_forest_lib.blend' if A.get('save') in ('1', '') else A.get('save')
    if 'save' in A: bpy.ops.wm.save_as_mainfile(filepath=P_, compress=True); print('saved', P_, os.path.getsize(P_) // 2 ** 20, 'MB')
    print('main memory at most', round(__import__('resource').getrusage(0).ru_maxrss / 2 ** 20, 1), 'GB', flush=True)
    if 'row' in A:
        import look; look.start(res=(1920, 1080), spp=96); look.sky(az=215, el=38); x = 0; hi = A.get('hi')
        C = coll('row'); bpy.ops.mesh.primitive_plane_add(size=900); bpy.context.object.data.materials.append(wood_mat('green_floor', (.03, .025, .02), (.08, .06, .045)))
        for k in A['row'].split(','):
            for j, (H, sd, _) in enumerate(LIB[k][:int(A.get('n', 9))]):
              for hi_ in ((0, 1) if 'pair' in A else (hi,)):
                e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = bpy.data.collections[f'green_{k}_{j}' + ('_hi' if hi_ and k != 'snag' else '')]; e.location = (x, 0, 0); e.rotation_euler = (0, 0, 1. if 'pair' in A else x); C.objects.link(e); x += .22 * H + 4
        x -= 14; m = float(A.get('tall', 66)); dist = max(x * 1.05, m * 1.75) * .95; look.camera((x / 2, -dist, m * .5), (x / 2, 0, m * .49), lens=36, fstop=None); look.render(os.path.abspath('out/' + A.get('out', 'row') + '.exr'))
