"""the crown today -> share/green_crown_today.blend, and a look.  -- save=1 view=south          (save=<path> crown=open_today_low: the other crown, green_low.py)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from green_bpy import *
from green_mesh import quat
import film, green_crown as K, green_tip as TP, look
import time


def limb_mat(name='green_limb'):
    """bark of the big limbs: red brown, grey on top; dead ones grey"""
    m, N = new_mat(name); out = N('ShaderNodeOutputMaterial'); at = N('ShaderNodeAttribute', attribute_name='g'); gp = N('ShaderNodeNewGeometry'); P = N('ShaderNodeTexCoord').outputs['Object']; n = N('ShaderNodeTexNoise', inp={0: P, 'Scale': 3.2, 'Detail': 8, 'Roughness': .66}).outputs[0]; f = N('ShaderNodeTexNoise', inp={0: P, 'Scale': 22., 'Detail': 6, 'Roughness': .7}).outputs[0]
    col = N.ramp(n, [(.28, (.026, .014, .010)), (.50, (.078, .040, .027)), (.72, (.140, .080, .057))]); up = N('ShaderNodeSeparateXYZ', inp={0: gp.outputs['Normal']}).outputs[2]; col = N.mix(N.math('MULTIPLY', N.math('ADD', N.math('MULTIPLY', up, .5), .15, clamp=True), f), col, (.185, .165, .145)); gr = N.ramp(f, [(.3, (.10, .092, .085)), (.6, (.33, .315, .295))]); col = N.mix(at.outputs['Alpha'], col, gr)
    p = N('ShaderNodeBsdfPrincipled', inp={'Base Color': col, 'Roughness': .88, 'Specular IOR Level': .2}); b = N('ShaderNodeBump', inp={'Strength': .9, 'Distance': .06, 'Height': N.math('ADD', n, N.math('MULTIPLY', f, .5))}); N.link(b.outputs[0], p.inputs['Normal']); N.link(p.outputs[0], out.inputs[0]); return m


def torn_mat():
    """fresh broken sequoia wood: red heart, pale rim, long dark lines"""
    m, N = new_mat('green_torn'); out = N('ShaderNodeOutputMaterial'); at = N('ShaderNodeSeparateColor', inp={0: N('ShaderNodeAttribute', attribute_name='g').outputs['Color']}); n = N('ShaderNodeTexNoise', inp={0: N('ShaderNodeTexCoord').outputs['Object'], 'Scale': 9., 'Detail': 8, 'Roughness': .7}).outputs[0]; col = N.mix(at.outputs[1], N.ramp(n, [(.3, (.130, .056, .034)), (.7, (.33, .160, .096))]), N.ramp(n, [(.3, (.32, .19, .11)), (.7, (.60, .42, .27))])); col = N.mix(1., col, N.ramp(at.outputs[0], [(.0, (.30, .24, .22)), (.8, (1.1, 1.1, 1.1))]), 'MULTIPLY'); p = N('ShaderNodeBsdfPrincipled', inp={'Base Color': col, 'Roughness': .8, 'Specular IOR Level': .2}); b = N('ShaderNodeBump', inp={'Strength': .6, 'Distance': .02, 'Height': n}); N.link(b.outputs[0], p.inputs['Normal']); N.link(p.outputs[0], out.inputs[0]); return m


def old_limbs():
    """the bare limbs of today: the short thick one in its bark, the pale bent one under it (both as in the photograph of 2013), a dark one behind on the west side, and the thin prongs"""
    import green_dead as DW, green_open as OP
    from green_mesh import nrm
    g = np.random.default_rng(1978); up = np.array([0, 0, 1.]); P = []
    for j, (az, z, l, el, r) in ((1, (95, 42.0, 7.6, 46, .56)), (2, (98, 37.4, 6.2, 52, .31)), (3, (300, 41., 5.0, 38, .20))):
        a, e = np.radians(az), np.radians(el); d = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); p = np.array([np.sin(a), np.cos(a), 0]) * film.radius_today(z) * .62 + up * z; l2 = l + film.radius_today(z) * .3; w = DW.crooked(p, d, l2, g, .045, 60, .10); w = OP.BENT[j] if j in OP.BENT else w; u = np.linspace(0, 1, 60); rr = r * np.interp(u, [0, .12, .3, .62, .85, 1], [1.28, 1.04, .90, .74, .62, .46]) * (1 + .05 * np.sin(u * 17 + j) + .03 * np.sin(u * 41)); rr = r * np.interp(u, [0, .15, .4, .75, .92, 1], [1.45, 1.12, 1., 1.02, .96, .84]) * (1 + .05 * np.sin(u * 15) + .03 * np.sin(u * 37)) if j == 1 else rr; full = j in (1, 3)
        P.append(DW.log(w, rr, 500 + j, 150 if r > .4 else 90, .05, .09, 6., 1.2, .08, [(l * g.uniform(.25, .95), g.uniform(0, 6), r * g.uniform(.35, .6)) for _ in range(6)], (lambda T, Z, q: np.clip(DW.smooth(-.02, .05, q - .22), 0, 1)) if full else (lambda T, Z, q: DW.smooth(0, .04, q - np.interp(Z, [0, 1, 3], [.45, .75, 1.0]))), None, None, 'torn', .8 if full else 1.5)); P[-1]['c'][:, 3] *= .35 if full else 1.; P.append(DW.needles_of_wood(w[-1], nrm(w[-1] - w[-3]), rr[-1], g, 40, .9))
        if j == 1: q_ = w[43]; P.append(DW.log(DW.crooked(q_ + up * .3, nrm(np.array([.10, .05, 1.])), 2.3, g, .07, 30, .05), .085 * np.linspace(1.2, .25, 30), 640, 26, .05, .08, 6., 1., .08, [], None, None, None, 'torn', 2.)); continue
        for k in g.integers(22, 57, 5 if r > .4 else 4): s2 = nrm(nrm(w[k] - w[k - 1]) * .5 + g.normal(0, .8, 3)); r2 = float(rr[k] * g.uniform(.16, .42)); l3 = r2 * g.uniform(7, 16); P.append(DW.log(DW.crooked(w[k] + s2 * rr[k] * .55, s2, l3, g, .12, 24), r2 * np.linspace(1.1, .5, 24), 600 + 10 * j + int(k), int(np.clip(r2 * 260, 12, 60)), max(.03, l3 / 40), .1, 6., 1., .08, [], None, None, None, 'torn', 2.0))
    P += OP.spike()
    return DW.join(P), K.prongs([(232, 77.5, 3.2, 62, .13), (70, 79.0, 2.6, 66, .10), (150, 74, 3.6, 58, .14), (20, 71, 4.5, 52, .16), (262, 52, 3.4, 25, .16), (100, 47, 3.0, 10, .14)], g)


if __name__ == '__main__':
    A = argv(); clean(); C = coll('green_crown_today'); w = K.load(A.get('crown', 'open_today')); import green_open as OP; stay = OP.keep(w['bough']) & OP.seen(w['bough']); print('boughs', len(stay), 'taken away to open the crown', int((~stay).sum())); w['bough'] = {k: v[stay] for k, v in w['bough'].items()}; w['wood'] = OP.free_wood(w['wood']); import green_airy as AI; w['bough']['tint'] = AI.shade(w['bough'])
    U = TP.parts(int(A.get('d', 1)), leaf='seqold', full=0, cords=TP.G.CORDS_TOP); L = limb_mat(); obj('green_limbs_today', mesh('green_limbs_today', w['wood'], L, True), C); big, small = old_limbs(); obj('green_dead_today', mesh('green_dead_today', small, L, True), C); import green_dead as DW; me = mesh('green_oldlimbs_today', big, DW.silver_mat('green_silver_crown', warm=True), True); at_ = me.attributes.new('grain', 'FLOAT_VECTOR', 'POINT'); at_.data.foreach_set('vector', big['grain'].astype(np.float32).ravel()); obj('green_oldlimbs_today', me, C); q = w['bough']; instancer('green_boughs_today', C, U[1], q['pos'], quat(q['R']), q['scl'], q['idx'], q['tint'], q['brown'])
    w = K.load('limb2006'); C2 = coll('green_limb2006'); import green_limb as GL; main, uv, torn, rest = GL.limb_soups(w); LB = bpy.data.materials.get('green_bark_seqlimb') or bark_mat('seqlimb', 'japanese_cedar_bark', (1.02, .68, .54), .95, 1.60, .88, 1.2, relief=True)
    obj('green_limb2006_wood', mesh('green_limb2006_wood', rest, L, True), C2); obj('green_limb2006_main', mesh('green_limb2006_main', main, LB, True, uv), C2); obj('green_limb2006_torn', mesh('green_limb2006_torn', torn, torn_mat(), False), C2)
    for n, m_ in (('main', main), ('torn', torn)):
        o = bpy.data.objects['green_limb2006_' + n]; o.shape_key_add(name='Basis'); k = o.shape_key_add(name='rot'); k.data.foreach_set('co', np.asarray(m_['sunk'], np.float32).ravel()); k.value = 0.; q = w['bough']; instancer('green_limb2006_boughs', C2, U[1], q['pos'], quat(q['R']), q['scl'], q['idx'], q['tint'], q['brown'])
    if 'limb' not in A: C2.hide_render = C2.hide_viewport = True
    if 'save' in A: bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=A['save'] if '/' in A['save'] else '/root/work/holdstill/share/green_crown_today.blend', compress=True)
    if 'view' in A:
        T = coll('test'); z = np.linspace(0, 83, 90); S = G.Cords; th = np.linspace(0, 6.283, 41); r = film.radius_today(z); v = np.stack([np.cos(th)[None] * r[:, None], np.sin(th)[None] * r[:, None], np.repeat(z[:, None], 41, 1)], -1); k = np.arange(89)[:, None] * 41 + np.arange(40)[None]; f = np.stack([k, k + 1, k + 42, k + 41], -1).reshape(-1, 4); f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); uv = np.stack([np.tile(th / 6.283 * 12, (90, 1)), np.repeat(z[:, None] / 1.6, 41, 1)], -1).reshape(-1, 2)
        s = G.soup(v.reshape(-1, 3), f, np.zeros((90 * 41, 4))); obj('test_stem', mesh('test_stem', s, bark_mat('seq', 'japanese_cedar_bark', (1.15, .56, .36), 1.2, 1.05, .85, 1.3), True, uv[f.ravel()]), T)
        look.start(res=(int(A.get('w', 1200)), int(A.get('h', 1600))), spp=int(A.get('spp', 128))); look.sky(az=float(A.get('sun', 230)), el=48); az = float(A.get('az', 205)); x, y = film.polar(az, float(A.get('r', 95))); look.camera((x, y, float(A.get('z', 3))), (0, 0, float(A.get('tz', 45))), lens=float(A.get('lens', 30)), fstop=None); look.render(os.path.abspath(f"out/today_{A['view']}.exr"))
