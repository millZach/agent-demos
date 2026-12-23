"""City: the landmarks. Clock tower, cathedral on the hill, domed opera house, bridge, street lamps, trees."""
from parts.city_house import *
from parts.city_mat import plain as cm_plain
import timeline as tl
CLOCK = Vector((-34, 62, 168)); TURN = math.radians(11.5)      # the clock face looks almost at us; a little of the tower's right side shows

def square(mb, h, z): return [Fr((-h, -h, z), (0, -1)), Fr((h, -h, z), (1, 0)), Fr((h, h, z), (0, 1)), Fr((-h, h, z), (-1, 0))]
def course(mb, h, z, out=.35, up=.5, snow_=.22, seed=0, mat='trim'):
    for k, f in enumerate(square(mb, h, z)): profile(mb, f, 0, 2 * h, [(0, -up), (out * .35, -up * .8), (out * .5, -up * .4), (out, -up * .15), (out, .05), (0, .12)], mat); snow_ and snowbars(mb, f, [(-out + .02, 2 * h + out - .02, .06, snow_, -.05, out)], k=max(8, int(2 * h / .8)), seed=seed + k)
def pinnacle(mb, x, y, z, s, h, seed=0):
    f = Fr((x - s / 2, y - s / 2, z), (0, -1)); boxes(mb, f, [(0, s, 0, h * .42, -s, 0)], 'wall'); boxes(mb, f, [(-.10, s + .10, h * .42, h * .42 + .14, -s - .10, .10)], 'trim'); mb.rev([(s * .66, h * .45), (s * .30, h * .75), (.05, h), (0, h + .02)], (x, y, z), 'trim', 4, math.pi / 4, False); mb.rev([(.13, h - .06), (.17, h + .08), (0, h + .22)], (x, y, z), 'trim', 8); revsnow(mb, [(s * .70, h * .45), (s * .33, h * .75), (.06, h)], (x, y, z), .10, 12, seed, .45)

def copper():
    """old copper roof: green, with brown and pale runs down the slope and standing seams"""
    with NewMat('c_copper') as m:
        p = nd('ShaderNodeTexCoord', 'Object'); x, y, z = xyz(p); an = M('ARCTAN2', x, y); run = noise(vec(an * 5.0, z * .16, 1.0), 1.6, 5.0, .68); n = noise(p, 1.3, 5.0, .66); c = mix(step(run * .6 + n * .4, .38, .62), (.052, .046, .036), mix(n, (.115, .250, .200), (.200, .355, .290))); c = mix(step(noise(vec(an * 11.0, z * .10, 6.0), 2.0, 3.0), .60, .72) * .5, c, (.33, .42, .37)); m.out(surf(c, .55, .25, None, bump(n, .03, .5), .4))
    return m.m
def tower_top(c, mats, mb, r):
    """above the clock: a gallery with an iron railing, an open eight-sided bell stage with round arches, a low copper dome, a small drum, a needle; a stair turret on one corner only"""
    h, z0 = 7.02, 175.72; m8 = MB(.503, 1.2); q8 = math.pi / 8; R8 = lambda ap: ap / math.cos(q8); mt = dict(mats, slate=copper(), dark=cm_plain('c_bell', (.20, .125, .05), .38, .9))
    m8.put([(-h, -h, z0), (h, -h, z0), (h, h, z0), (-h, h, z0)], [(0, 1, 2, 3)], 'trim'); pad(m8, -h + .1, h - .1, -h + .1, h - .1, z0, .22, 31, .02, 5)
    for k, f in enumerate(square(m8, h - .14, z0)):
        L = 2 * h - .28; u = np.arange(.0, L + .01, .405); z = 0 * u; boxes(m8, f, np.stack([u - .032, u + .032, z, z + 1.18, z - .03, z + .03], -1), 'metal'); boxes(m8, f, [(0, L, 1.16, 1.25, -.05, .05), (0, L, .22, .28, -.03, .03), (0, L, .80, .85, -.03, .03)], 'metal'); snowbars(m8, f, [(0, L, 1.25, .11, -.06, .06)], k=26, seed=k)
        for u in np.linspace(0, L, 6)[:-1]: x, y, zz = f.p(u, 0); m8.rev([(.10, 0), (.10, 1.3), (.15, 1.36), (.15, 1.44), (.07, 1.5), (.14, 1.66), (.07, 1.82), (0, 1.84)], (x, y, zz), 'metal', 8)
        u = np.arange(.7, 2 * h - .3, 1.18); z = 0 * u; g = f.sub(-.14, 0, .14); boxes(m8, g, np.stack([u - .16, u + .16, z - .95, z - .42, z - 1.0, z - .10], -1), 'trim')
    ap, zt = 4.25, 9.3; side = 2 * ap * math.tan(q8); aw, sill, ah = 2.05, 1.5, 6.5
    for k in range(8):
        an = k * math.pi / 4; N = np.array([math.sin(an), -math.cos(an), 0]); U = np.array([-N[1], N[0], 0]); f = Fr(N * ap - U * side / 2 + np.array([0, 0, z0]), N); hw = aw / 2; t = np.linspace(0, math.pi, 21); top = sill + ah - hw
        q = np.concatenate([np.stack([side / 2 + hw * np.cos(t), top + hw * np.sin(t)], -1), np.stack([np.full(9, side / 2 - hw), np.linspace(top, sill, 10)[1:]], -1), np.stack([np.linspace(side / 2 - hw, side / 2 + hw, 7)[1:], np.full(6, sill)], -1), np.stack([np.full(9, side / 2 + hw), np.linspace(sill, top, 10)[1:]], -1)]); cen = np.array([side / 2, sill + ah * .5]); e = q - cen; s = np.maximum(np.abs(e[:, 0]) / (side / 2), np.where(e[:, 1] > 0, e[:, 1] / (zt - cen[1]), -e[:, 1] / cen[1])); o = cen + e / s[:, None]
        m8.grid(np.stack([f.p(o[:, 0], o[:, 1], 0), f.p(q[:, 0], q[:, 1], 0)]), 'wall', smooth=False, uv=np.stack([o, q])); m8.grid(np.stack([f.p(q[:, 0], q[:, 1], 0), f.p(q[:, 0], q[:, 1], -.62)]), 'trim', smooth=False); m8.grid(np.stack([f.p(q[:, 0], q[:, 1], -.62), f.p(o[:, 0], o[:, 1], -.62)]), 'wall', smooth=False, uv=np.stack([q, o]))
        a = np.stack([side / 2 + np.cos(t)[None] * np.array([hw, hw, hw + .30, hw + .34])[:, None], top + np.sin(t)[None] * np.array([hw, hw, hw + .30, hw + .34])[:, None]], -1); m8.grid(np.stack([f.p(a[i, :, 0], a[i, :, 1], d) for i, d in enumerate((-.05, .16, .16, 0))]), 'trim', smooth=False); hh = .13 * np.sin(t) ** 1.4; m8.grid(np.stack([f.p(side / 2 + (hw + .33 + e_ * hh) * np.cos(t), top + (hw + .33 + e_ * hh) * np.sin(t), d) for e_, d in ((0, .17), (.9, .15), (1, .05), (.3, 0))]), 'snow'); boxes(m8, f, [(side / 2 - hw - .2, side / 2 + hw + .2, sill - .28, sill, -.62, .22), (side / 2 - .13, side / 2 + .13, top + hw - .05, top + hw + .52, 0, .24)], 'trim'); snowbars(m8, f, [(side / 2 - hw, side / 2 + hw, sill, .20, -.55, .22)], k=6, seed=k)
        b = np.arange(side / 2 - hw + .2, side / 2 + hw - .1, .31); z = 0 * b; boxes(m8, f, np.stack([b - .025, b + .025, z + sill, z + sill + 1.0, z - .32, z - .27], -1), 'metal'); boxes(m8, f, [(side / 2 - hw, side / 2 + hw, sill + 1.0, sill + 1.06, -.34, -.25)], 'metal')
        an += q8; x, y = R8(ap) * math.sin(an), -R8(ap) * math.cos(an); m8.rev([(.62, 0), (.62, .5), (.46, .62), (.42, .8), (.38, zt - 1.3), (.50, zt - 1.1), (.56, zt - .8), (.56, zt - .3)], (x, y, z0), 'trim', 12); m8.rev([(.64, .45), (.62, .58), (.48, .66)], (x, y, z0), 'snow', 12)
    zc = z0 + zt; R = R8(ap); m8.rev([(R - .1, -.75), (R + .10, -.70), (R + .14, -.40), (R + .42, -.18), (R + .80, -.05), (R + .84, .16), (R + .2, .22)], (0, 0, zc), 'trim', 8, q8, False); m8.rev([(R + .82, .14), (R + .84, .30), (R + .5, .46), (R - .2, .50)], (0, 0, zc), 'snow', 40, 0, True); m8.rev([(0, -.65), (R, -.65)], (0, 0, zc), 'trim', 8, q8)
    m8.rev([(0, 5.2), (.30, 5.15), (.55, 4.9), (.78, 4.1), (.95, 3.1), (1.22, 2.35), (1.50, 2.0), (1.42, 1.98), (.6, 2.6), (0, 3.0)], (0, 0, z0 + .55), 'dark', 28); boxes(m8, Fr((-ap + .4, .16, z0 + 5.75), (0, 1)), [(-2 * ap + .8, 0, 0, .34, -.32, 0)], 'metal')
    dome = [(5.02, .20), (5.12, .75), (5.02, 1.5), (4.70, 2.5), (4.10, 3.5), (3.25, 4.3), (2.40, 4.85), (1.95, 5.1)]; m8.rev(dome, (0, 0, zc), 'slate', 8, q8, False); Zd = np.linspace(.3, 5.05, 26); revsnow(m8, [(np.interp(z_, [p[1] for p in dome], [p[0] for p in dome]) * .955, z_) for z_ in Zd], (0, 0, zc), .22, 72, 5, .62, a0=q8, wind=.62)
    for k in range(8): an = q8 + k * math.pi / 4; tube(m8, [(r_ * math.cos(an), r_ * math.sin(an), zc + z_ + .02) for r_, z_ in dome], .10, 'slate', 6)
    for k in range(4):      # round windows low in the dome
        an = k * math.pi / 2; N = np.array([math.sin(an), -math.cos(an), 0]); f = Fr(N * 4.98 + np.array([0, 0, zc + 1.55]), N); q = np.arange(25) * 2 * math.pi / 24; m8.grid(np.stack([f.p(r_ * np.cos(q), r_ * np.sin(q), d) for r_, d in ((.80, -1.8), (.80, .12), (.88, .16), (.88, .30), (.60, .30), (.56, .14))]), 'slate', smooth=False); m8.put(np.vstack([f.p(.58 * np.cos(q), .58 * np.sin(q), .15), f.p(0, 0, .15)]), [(i, i + 1, 25, 25) for i in range(24)], 'glass', np.vstack([np.stack([.58 * np.cos(q), .58 * np.sin(q) + .6], -1), [(0, .6)]])[np.array([(i, i + 1, 25, 25) for i in range(24)])], [(1.31 + .1 * k, .4, .503)] * 24, [(1.16, 1.16, 1.0)] * 24); t = np.linspace(.35, math.pi - .35, 14); hh = .20 * np.sin(t) ** 1.3; m8.grid(np.stack([f.p((.87 + e_ * hh) * np.cos(t), (.87 + e_ * hh) * np.sin(t), d) for e_, d in ((0, .29), (.9, .26), (1, -.2), (.8, -1.0))]), 'snow')
    zd = zc + 5.1; m8.rev([(2.0, -.05), (2.18, .05), (2.18, .28), (1.62, .34), (1.62, 2.25), (1.75, 2.35), (2.25, 2.62), (2.28, 2.85), (1.9, 2.95)], (0, 0, zd), 'slate', 16, 0, False); m8.rev([(2.17, .26), (2.18, .40), (1.62, .52)], (0, 0, zd), 'snow', 24)
    for k in range(8): an = k * math.pi / 4; N = np.array([math.sin(an), -math.cos(an), 0]); f = Fr(N * 1.60 + np.array([0, 0, zd + 1.32]), N); q = np.arange(17) * math.pi / 8; m8.grid(np.stack([f.p(r_ * np.cos(q), r_ * np.sin(q), d) for r_, d in ((.44, 0), (.44, .10), (.30, .10), (.28, .04))]), 'trim', smooth=False); m8.put(np.vstack([f.p(.29 * np.cos(q), .29 * np.sin(q), .05), f.p(0, 0, .05)]), [(i, i + 1, 17, 17) for i in range(16)], 'glass', None, [(1.55, .4, .503)] * 16, [(.6, .6, 1.0)] * 16)
    needle = [(2.05, 2.90), (1.42, 3.35), (.98, 4.3), (.72, 5.8), (.50, 8.0), (.30, 10.6), (.12, 13.2), (.05, 14.6)]; m8.rev(needle, (0, 0, zd), 'slate', 16); revsnow(m8, [(np.interp(z_, [p[1] for p in needle], [p[0] for p in needle]), z_) for z_ in np.linspace(2.95, 9.5, 24)], (0, 0, zd), .13, 32, 12, .58, wind=.6); m8.rev([(2.26, 2.80), (2.28, 2.98), (1.8, 3.12)], (0, 0, zd), 'snow', 28)
    for zz, q in ((11.2, .40), (13.0, .29), (14.5, .20)): m8.rev([(q * math.sin(a), -q * math.cos(a)) for a in np.linspace(0, math.pi, 11)], (0, 0, zd + zz), 'metal', 16); m8.rev([(q * .95, q * .30), (q * .85, q * .75), (q * .4, q * 1.10), (0, q * 1.18)], (0, 0, zd + zz), 'snow', 12)
    m8.rev([(.04, 14.5), (.03, 16.6), (0, 16.7)], (0, 0, zd), 'metal', 6)
    # the stair turret, on the left corner only
    x, y = -7.30, -5.60; rt = 1.42; m8.rev([(.05, 128.2), (.5, 129.2), (1.05, 131.0), (1.35, 132.3), (rt + .12, 132.5), (rt + .12, 132.9), (rt, 133.0), (rt, 146.4), (rt + .16, 146.6), (rt + .16, 146.95), (rt, 147.05), (rt, 158.0), (rt + .16, 158.2), (rt + .16, 158.55), (rt, 158.65), (rt, 178.3), (rt + .12, 178.5), (rt + .30, 178.9), (rt + .32, 179.2), (rt, 179.25)], (x, y, 0), 'wall', 20, 0, False); cap = [(rt + .26, 179.2), (rt + .20, 179.8), (1.28, 180.8), (.78, 182.0), (.42, 183.4), (.18, 185.4), (.05, 187.2)]; m8.rev(cap, (x, y, 0), 'slate', 20); revsnow(m8, cap, (x, y, 0), .20, 32, 44, .55, wind=.5); m8.rev([(.0, 186.9), (.16, 187.05), (.20, 187.25), (.14, 187.45), (.03, 187.55), (.02, 188.6), (0, 188.6)], (x, y, 0), 'metal', 10)
    for zz in (132.9, 146.95, 158.55): m8.rev([(rt + .15, zz - .02), (rt + .15, zz + .12), (rt - .02, zz + .24)], (x, y, 0), 'snow', 20)
    for i, zz in enumerate(np.arange(134.6, 177.5, 3.4)): an = -.9 + i * .62; an = (an + 1.3) % 2.6 - 1.3; N = np.array([math.sin(an), -math.cos(an), 0]); f = Fr(np.array([x, y, zz]) + N * (rt - .03), N); boxes(m8, f, [(-.33, .33, -.10, 0, 0, .16), (-.33, -.20, 0, 1.25, 0, .10), (.20, .33, 0, 1.25, 0, .10), (-.33, .33, 1.25, 1.42, 0, .13)], 'trim'); m8.put(f.p([-.2, .2, .2, -.2], [0, 0, 1.25, 1.25], .05), [(0, 1, 2, 3)], 'glass', [[(-.2, 0), (.2, 0), (.2, 1.25), (-.2, 1.25)]], [(1.2 + .06 * i, .5, .503)], [(.4, 1.25, 1.0)]); snowbars(m8, f, [(-.32, .32, 0, .08, .05, .16)])
    m8.obj('towertop', c, mt, (CLOCK.x, CLOCK.y, 0), TURN); q = Quaternion((0, 0, 1), TURN); lamp('belfry', c, Vector((CLOCK.x, CLOCK.y, z0 + 6.9)), 'POINT', None, 1500, .3, (1, .62, .28))

def clocktower(c, mats):
    r = rng('tower'); mb = MB(.503, 1.2); mb.smoke = []; Z = CLOCK.z; b = 5.5
    # shaft with corner buttresses that step back as they rise
    for k, f in enumerate(square(mb, b, 0)):
        openings(mb, f, 2 * b, 78, 146, [], [], 0, r); 
        for z0, z1, w, o in ((78, 112, 2.0, 1.0), (112, 132, 1.8, .75), (132, 157, 1.6, .5)):
            boxes(mb, f, [(-o, w, z0, z1, -.5, o), (2 * b - w, 2 * b + o, z0, z1, -.5, o)], 'wall'); boxes(mb, f, [(-o - .06, w + .06, z1 - .16, z1 + .10, -.5, o + .08), (2 * b - w - .06, 2 * b + o + .06, z1 - .16, z1 + .10, -.5, o + .08)], 'trim'); snowbars(mb, f, [(-o, w, z1 + .1, .30, 0, o + .06), (2 * b - w, 2 * b + o, z1 + .1, .30, 0, o + .06)], k=6, seed=k)
        for z, h in ((117, 6.5), (134.5, 7.5)): lancet(mb, f.sub(0, 0, .02), b, z, 1.0, h, r, .30, lit=(k == 0 and z < 130), round_=True)
        for u in (3.7, 7.3): lancet(mb, f.sub(0, 0, .02), u, 148.5, 2.1, 7.3, r, .46, louvre=True, trimw=.34, round_=True)
        openings(mb, f, 2 * b, 146, 158, [], [], 0, r); q = np.arange(b * 2 - 3.6) + 2.0; boxes(mb, f, np.stack([q - .19, q + .19, 0 * q + 157.0, 0 * q + 157.7, 0 * q, 0 * q + .40], -1), 'trim')
    course(mb, b + .02, 129.5, .32, .5, .25, 1); course(mb, b + .02, 146.6, .40, .6, .30, 2); course(mb, b, 158.4, .85, 1.0, .34, 3)
    # clock stage
    h = 6.05
    for k, f in enumerate(square(mb, h, 0)):
        # stone ring round the face: the wall is a plate with a round hole
        n = 72; a = np.arange(n + 1) * 2 * math.pi / n; cu, cz = h, Z; R0 = 4.62
        t = np.maximum(np.abs(np.cos(a)) / h, np.abs(np.sin(a)) / 8.3); sq = np.stack([cu + np.cos(a) / t, np.where(np.sin(a) > 0, Z + np.sin(a) / t * (7.3 / 8.3), Z + np.sin(a) / t * (9.5 / 8.3))], -1); ci = np.stack([cu + R0 * np.cos(a), cz + R0 * np.sin(a)], -1); mb.grid(np.stack([f.p(sq[:, 0], sq[:, 1], 0), f.p(ci[:, 0], ci[:, 1], 0)]), 'wall', smooth=False, uv=np.stack([sq, ci]))
        rr = [(4.62, 0), (5.30, .0), (5.30, .14), (5.12, .30), (4.86, .30), (4.74, .16), (4.60, .16), (4.55, -.32)]; mb.grid(np.stack([f.p(cu + q * np.cos(a), cz + q * np.sin(a), d) for q, d in rr[1:]]), 'trim', smooth=False)
        # snow lying in the lower and on the upper curve of the ring
        a2 = np.linspace(.42, math.pi - .42, 40); hh = .30 * np.sin(a2) ** 1.5 * (.7 + .6 * vn(a2 * 4, 0 * a2, k)); mb.grid(np.stack([f.p(cu + (5.29 + e * hh) * np.cos(a2), cz + (5.29 + e * hh) * np.sin(a2), d) for e, d in ((0, .0), (.9, .02), (1, .12), (.75, .20), (0, .17))]), 'snow')
        a3 = -np.linspace(.75, math.pi - .75, 36); hh = .24 * np.sin(-a3) ** 2; mb.grid(np.stack([f.p(cu + (4.57 - e * hh) * np.cos(a3), cz + (4.57 - e * hh) * np.sin(a3), d) for e, d in ((0, -.28), (1, -.26), (.9, -.05), (.4, .10), (0, .14))]), 'snow')
        for u in (0, 2 * h): boxes(mb, f, [(u - .62, u + .62, 158.6, 175.2, -.6, .34)], 'wall'); 
        quoins(mb, f.sub(-.62, 0, .34), 1.24, 159, 175, r); 
        quoins(mb, f.sub(2 * h - .62, 0, .34), 1.24, 159, 175, r)
        q = np.arange(0, 2 * h + .1, .75); boxes(mb, f, np.stack([q - .16, q + .16, 0 * q + 174.3, 0 * q + 175.0, 0 * q, 0 * q + .55], -1), 'trim')
        for su in (0, 1):    # four carved corner panels
            for zz in (160.2, 172.4): u = 1.0 if su == 0 else 2 * h - 1.0; boxes(mb, f, [(u - .38, u + .38, zz - .4, zz + .75, 0, .10)], 'trim')
    course(mb, h, 175.6, .95, 1.0, .40, 9)
    tower_top(c, mats, mb, r)
    o = mb.obj('clocktower', c, mats, (CLOCK.x, CLOCK.y, 0), TURN); q = Quaternion((0, 0, 1), TURN)
    # the face: milk glass lit from inside, iron bars, marks
    n = q @ Vector((0, -1, 0)); base = Vector((CLOCK.x, CLOCK.y, 0)) + n * (h - .30); H_ = {}
    with NewMat('c_dial') as m:
        x, y, z = xyz(nd('ShaderNodeTexCoord', 'Object')); rad = M('SQRT', x * x + z * z); an = M('ARCTAN2', x, z); nn = noise(vec(x, z, 0.0), .55, 3.0); seg12 = ab(fr_(an * (12 / (2 * math.pi)) + 100.5) - .5) * rad * (2 * math.pi / 12); bars = mx(1.0 - step(seg12, .022, .040), 1.0 - step(ab(rad - 1.62), .02, .04)) * (rad < 3.0); bars = mx(bars, mx(1.0 - step(ab(rad - 3.0), .03, .055), 1.0 - step(ab(rad - 4.28), .025, .045)))
        lum = (1.30 - .40 * step(rad, .4, 4.6) + (nn - .5) * .22) * (1.0 - bars * .86); rim = step(rad, 4.36, 4.50); em = tint(mix(step(rad, .5, 4.5), (1, .875, .66), (1, .82, .55)), lum * (1.0 - rim * .96) * 1.18); m.out(surf((.10, .10, .095), .25, 0, em, None, .5))
    m.m['nohaze'] = 0; v = revolve([(.001, 0), (4.60, 0)], 96); dial = add('clockface', mesh('clockface', *v), c, base + Vector((0, 0, Z)), q, None, m.m); ink = plain_ink(); V, Fc = [], []
    for i in range(60):
        a = i * math.pi / 30; big = i % 5 == 0; w, l, r0 = (.17 if i % 15 else .24, .92, 3.20) if big else (.055, .34, 3.72); bv, bf = box(w * 2, .10, l, (0, -.06, r0 + l / 2)); ca, sa = math.cos(a), math.sin(a); V.append(np.stack([bv[:, 0] * ca + bv[:, 2] * sa, bv[:, 1], -bv[:, 0] * sa + bv[:, 2] * ca], -1)); Fc.append(bf + 8 * i)
    add('clockmarks', mesh('clockmarks', np.concatenate(V), np.concatenate(Fc)), c, base + Vector((0, 0, Z)), q, None, ink)
    def hand(name, P, y, th): n_ = len(P); vv = [(x, yy, z) for yy in (y, y - th) for x, z in P]; ff = [tuple(range(n_, 2 * n_))] + [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)]; ob = add(name, mesh(name, vv, ff), c, base + Vector((0, 0, Z)), q, None, ink); return dyn(ob)
    sym = lambda R: R + [(-x, z) for x, z in R[::-1]]
    H_['h'] = hand('hand_h', sym([(.20, -.95), (.26, -.6), (.17, 0), (.17, 1.45), (.50, 1.85), (.16, 2.42), (.02, 2.95)]), -.16, .08); H_['m'] = hand('hand_m', sym([(.17, -1.2), (.22, -.8), (.13, 0), (.13, 2.6), (.25, 2.95), (.10, 3.35), (.015, 4.05)]), -.28, .08); H_['s'] = hand('hand_s', sym([(.17, -1.55), (.17, -.95), (.045, -.80), (.045, 4.18), (.0, 4.22)]), -.40, .05)
    add('hub', mesh('hub', *revolve([(0, -.50), (.24, -.50), (.30, -.42), (.30, 0)], 24)), c, base + Vector((0, 0, Z)), q, None, ink); return H_, q, n
def plain_ink():
    with NewMat('c_ink') as m: m.out(surf((.012, .012, .013), .45, .3, None, None, .4))
    return m.m

def cathedral(c, mats, loc, rz, s=1.0):
    """long nave, two towers with stone needles; most of it a dark shape on the hill with a few warm windows"""
    r = rng('dom'); mb = MB(.41, 1.2); mb.smoke = []; W, L, Hw = 11.0, 52.0, 19.0
    for x in (-1, 1):
        f = Fr((x * W / 2, 0 if x > 0 else L, 0), (x, 0)); openings(mb, f, L, -14, Hw, [], [], 1, r)
        for k in range(8): u = 3.6 + k * 6.4; lancet(mb, f, u, 6.5, 2.3, 9.5, r, .35, lit=True); boxes(mb, f, [(u + 2.6, u + 3.8, -14, 15.5, 0, 2.0), (u + 2.7, u + 3.7, 15.5, 18.5, 0, 1.0)], 'wall'); snowbars(mb, f, [(u + 2.6, u + 3.8, 15.5, .5, .9, 2.0), (u + 2.7, u + 3.7, 18.5, .4, 0, 1.0)]); pinnacle(mb, *(f.p(u + 3.2, 0, 1.5)[:2]), 15.5, .9, 4.6, k)
        profile(mb, f, 0, L, [(0, Hw - .8), (.4, Hw - .2), (.4, Hw), (0, Hw)], 'trim')
    a = 1.55; o = .4; z = Hw - o * a
    roofside(mb, (W / 2 + o, 0, z), (W / 2 + o, L, z), (0, L, Hw + W / 2 * a), (0, 0, Hw + W / 2 * a), .3, 1.1, 5, .12); roofside(mb, (-W / 2 - o, L, z), (-W / 2 - o, 0, z), (0, 0, Hw + W / 2 * a), (0, L, Hw + W / 2 * a), .3, 1.1, 6, .12); mb.put([(-W / 2, 0, Hw), (W / 2, 0, Hw), (0, 0, Hw + W / 2 * a)], [(0, 1, 2, 2)], 'wall'); mb.put([(-W / 2, L, Hw), (W / 2, L, Hw), (0, L, Hw + W / 2 * a)], [(0, 1, 2, 2)], 'wall')
    f = Fr((-W / 2, 0, 0), (0, -1)); openings(mb, f, W, -14, Hw, [], [], 1, r); lancet(mb, f, W / 2, 0, 3.2, 7, r, .5); n = 28; aa = np.arange(n + 1) * 2 * math.pi / n; mb.grid(np.stack([f.p(W / 2 + q * np.cos(aa), 14 + q * np.sin(aa), d) for q, d in ((3.4, 0), (3.4, .4), (2.8, .5), (2.7, .1))]), 'trim', smooth=False); mb.put(np.vstack([f.p(W / 2 + 2.7 * np.cos(aa), 14 + 2.7 * np.sin(aa), .08), f.p(W / 2, 14, .08)]), [(i, i + 1, n + 1, n + 1) for i in range(n)], 'glass', None, [(.37, .5, .41)] * n, [(1.1, 1.6, 0)] * n)
    for sx, ht in ((-1, 0), (1, 1.6)):
        cx = sx * (W / 2 + 3.2); s_ = 3.9; T_ = 41 + ht
        for k, f0 in enumerate(square(mb, s_, 0)):
            f = Fr(f0.O + np.array([cx, 1.5, 0]), f0.N); openings(mb, f, 2 * s_, -14, T_, [], [], 1, r); boxes(mb, f, [(-.7, 1.0, -14, T_ - 9, -.4, .7), (2 * s_ - 1.0, 2 * s_ + .7, -14, T_ - 9, -.4, .7), (-.4, .8, T_ - 9, T_, -.4, .4), (2 * s_ - .8, 2 * s_ + .4, T_ - 9, T_, -.4, .4)], 'wall'); snowbars(mb, f, [(-.7, 1.0, T_ - 9, .5, .3, .75), (2 * s_ - 1.0, 2 * s_ + .7, T_ - 9, .5, .3, .75)])
            for u in (2.6, 5.2): lancet(mb, f, u, T_ - 12, 1.5, 9.5, r, .3, louvre=True)
            lancet(mb, f, s_, 13, 1.3, 9, r, .3, lit=k == 0); 
            for zz in (12, 26, T_): profile(mb, f, 0, 2 * s_, [(0, zz - .5), (.5, zz - .1), (.5, zz + .05), (0, zz + .1)], 'trim'); snowbars(mb, f, [(-.4, 2 * s_ + .4, zz + .05, .3, 0, .5)], k=8, seed=k)
        for x in (-1, 1):
            for y in (-1, 1): pinnacle(mb, cx + x * (s_ - .1), 1.5 + y * (s_ - .1), T_, 1.1, 7.0, int(3 + x + y))
        sp = [(s_ - .1, 0), (s_ * .55, 11.5), (s_ * .22, 22), (.10, 28.5)]; mb.rev(sp + [(0, 28.6)], (cx, 1.5, T_), 'trim', 8, math.pi / 8, False); revsnow(mb, sp, (cx, 1.5, T_), .16, 24, 8 + sx, .55, a0=math.pi / 8); mb.rev([(.08, 28), (.35, 28.6), (.08, 29.2), (.05, 31.5), (0, 31.5)], (cx, 1.5, T_), 'metal', 6)
        for k in range(8):       # carved knobs up the edges of the needle
            t = np.linspace(.06, .92, 13); rr = np.interp(t * 28.5, [p[1] for p in sp], [p[0] for p in sp]) + .05; an = math.pi / 8 + k * math.pi / 4; e = .20; boxes(mb, Fr((cx, 1.5, T_), (0, -1)), np.stack([rr * math.cos(an) - e, rr * math.cos(an) + e, t * 28.5 - e, t * 28.5 + e, -rr * math.sin(an) - e, -rr * math.sin(an) + e], -1), 'trim')
    return mb.obj('cathedral', c, mats, loc, rz)

def opera(c, mats, loc, rz):
    """a domed house: columns, a drum with tall windows, a copper dome under snow, a lantern"""
    r = rng('opera'); mb = MB(.62, 1.2); mb.smoke = []; W = 34; H = 19
    for k, f in enumerate(square(mb, W / 2, 0)):
        cl = [(3.4 + 4.53 * i, 1.7) for i in range(7)]; openings(mb, f, W, -12, H, cl, [(1.2, 3.6), (7.2, 5.4)], 1, r, 3, .4)
        for i in range(8): u = 1.15 + 4.53 * i; tube(mb, f.p([u, u, u], [6.2, 10, 14.6], .55), [.42, .42, .34], 'trim', 10); boxes(mb, f, [(u - .55, u + .55, 14.6, 15.1, -.1, 1.05), (u - .55, u + .55, 5.7, 6.2, -.1, 1.05)], 'trim')
        profile(mb, f, 0, W, [(0, 5.2), (1.0, 5.3), (1.1, 5.7), (0, 5.75)], 'trim'); profile(mb, f, 0, W, [(0, 15.1), (1.0, 15.1), (1.0, 16.4), (1.5, 16.9), (1.6, 17.3), (0, 17.4)], 'trim'); snowbars(mb, f, [(-1.5, W + 1.5, 17.3, .4, 0, 1.6), (0, W, 5.72, .2, 0, 1.0)], k=30, seed=k); q = np.arange(.5, W, .7); boxes(mb, f, np.stack([q - .12, q + .12, 0 * q + H - 1.4, 0 * q + H - .3, 0 * q - .3, 0 * q], -1), 'trim'); boxes(mb, f, [(0, W, H - .3, H, -.4, .1)], 'trim'); snowbars(mb, f, [(0, W, H, .3, -.4, .1)], k=30, seed=9 + k)
    pad(mb, -W / 2, W / 2, -W / 2, W / 2, H - 1.4, .45, 3)
    R = 9.4; n = 16
    for k in range(n): a = k * 2 * math.pi / n; w = 2 * R * math.tan(math.pi / n); N = (math.cos(a), math.sin(a)); U = np.array([-N[1], N[0]]); O = np.array(N) * R - U * w / 2; f = Fr((*O, 0), N); openings(mb, f, w, H - 2, H + 9.5, [(w / 2, 1.5)], [(H + 1.5, 5.2)], 1, r, 1, .35); tube(mb, f.p([0, 0], [H, H + 8.4], .3), .32, 'trim', 8)
    mb.rev([(R, H + 8.2), (R + .9, H + 8.6), (R + 1.0, H + 9.3), (R - .3, H + 9.5)], (0, 0, 0), 'trim', 48); t = np.linspace(0, 1.38, 14); dome = [(R * .98 * math.cos(x), 1.18 * R * math.sin(x)) for x in t]; mb.rev(dome + [(0, dome[-1][1])], (0, 0, H + 9.4), 'metal', 48); revsnow(mb, dome, (0, 0, H + 9.4), .32, 120, 12, .22)
    revsnow(mb, [(R + .95, 0), (R + .4, .25), (R - .1, .3)], (0, 0, H + 9.25), .2, 48, 3, 0); z = H + 9.4 + dome[-1][1]
    for k in range(8): a = k * math.pi / 4; boxes(mb, Fr((1.5 * math.cos(a) - .13, 1.5 * math.sin(a) - .13, 0), (0, -1)), [(0, .26, z - .2, z + 3.4, -.26, 0)], 'trim')
    mb.rev([(1.9, z + 3.3), (2.0, z + 3.7), (1.75, z + 3.8), (1.2, z + 5.0), (.3, z + 5.8), (.12, z + 7.6), (0, z + 7.6)], (0, 0, 0), 'metal', 16); revsnow(mb, [(1.95, 3.7), (1.75, 3.85), (1.22, 5.0), (.32, 5.8)], (0, 0, z), .16, 24, 7, .2)
    return mb.obj('opera', c, mats, loc, rz), z

def tree(key, h=11.0, bare=True):
    """a bare winter tree with snow on the upper side of its branches"""
    r = rng('tree', key); mb = MB(); 
    def grow(p, d, L, rad, lev):
        n = 4; P = [np.array(p)]; q = np.array(d, float)
        for i in range(n): q = q + r.normal(size=3) * .13 + np.array([0, 0, .05 * lev]); q /= np.linalg.norm(q); P.append(P[-1] + q * L / n)
        R = np.linspace(rad, rad * .55, n + 1); tube(mb, P, R, 'dark', 6 if lev < 2 else 4)
        if lev >= 1 and rad > .008: S = np.array(P) + np.stack([0 * R, 0 * R, R * .75 + .012], -1); tube(mb, S, np.maximum(R * .95, .022) * np.array([.5] + [1] * (n - 1) + [.3]), 'snow', 4)
        if lev < 5:
            for i in range(int(r.integers(2, 4)) + (lev == 0) * 2):
                k = int(r.integers(2 if lev else 2, n + 1)); a = r.uniform(0, 6.28); perp = np.cross(q, (math.cos(a), math.sin(a), .3)); perp /= np.linalg.norm(perp); g = q * .62 + perp * r.uniform(.5, .9) + np.array([0, 0, .16]); grow(P[k], g / np.linalg.norm(g), L * r.uniform(.6, .8), R[k] * .62, lev + 1)
    grow((0, 0, -.2), (0, 0, 1), h * .30, h * .018, 0); return mb

def lamppost():
    mb = MB(); mb.rev([(.17, 0), (.17, .5), (.10, .7), (.075, 1.2), (.055, 4.6), (.09, 4.7), (.05, 4.8), (.05, 5.0)], (0, 0, 0), 'metal', 10); mb.rev([(.10, 5.0), (.12, 5.04), (0, 5.05)], (0, 0, 0), 'metal', 8); mb.rev([(.30, 5.66), (.26, 5.78), (.10, 5.92), (.03, 6.1), (0, 6.1)], (0, 0, 0), 'metal', 10); revsnow(mb, [(.31, 5.68), (.27, 5.79), (.11, 5.93)], (0, 0, 0), .10, 14, 2, 0)
    for k in range(4): a = k * math.pi / 2; tube(mb, [(.11 * math.cos(a), .11 * math.sin(a), 5.02), (.28 * math.cos(a), .28 * math.sin(a), 5.66)], .012, 'metal', 4)
    return mb

def turret(c, mats, x, y, z0, z1, R=2.9, seed=0, hid=.503, kind=1.0):
    """round corner tower of a house: windows all round, bell roof with snow, iron tip"""
    r = rng('turret', seed); mb = MB(hid, kind); mb.smoke = []; n = 12
    for k in range(n):
        a = k * 2 * math.pi / n; w = 2 * R * math.tan(math.pi / n); N = (math.cos(a), math.sin(a)); U = np.array([-N[1], N[0]]); f = Fr((*(np.array(N) * R - U * w / 2), 0), N); fl_ = int((z1 - z0) / 3.4); rows = [(z1 - 3.4 * (q + 1) + .75, 2.0) for q in range(fl_)][::-1]; openings(mb, f, w, z0, z1, [(w / 2, .82)] if k % 2 == 0 else [], rows if k % 2 == 0 else [], 0, r, 2, .18)
    for z in np.arange(z1 - 3.4 * int((z1 - z0) / 3.4), z1, 3.4): mb.rev([(R + .02, -.1), (R + .22, 0), (R + .22, .16), (R, .2)], (0, 0, z), 'trim', 36); revsnow(mb, [(R + .21, .15), (R + .1, .2), (R, .22)], (0, 0, z), .09, 48, int(z), 0)
    mb.rev([(R, -.9), (R + .15, -.7), (R + .2, -.35), (R + .55, -.1), (R + .6, .1), (R + .3, .14)], (0, 0, z1), 'trim', 48); bell = [(R + .55, .1), (R + .1, .7), (R * .74, 1.7), (R * .56, 2.9), (R * .40, 4.1), (R * .20, 5.4), (.10, 7.0)]; mb.rev(bell, (0, 0, z1), 'slate', 36); revsnow(mb, [(np.interp(q, [p[1] for p in bell], [p[0] for p in bell]), q) for q in np.linspace(.1, 6.8, 30)], (0, 0, z1), .24, 60, 21 + seed, 0)
    mb.rev([(.10, 6.9), (.22, 7.1), (.24, 7.35), (.05, 7.6), (.03, 9.2), (0, 9.2)], (0, 0, z1), 'metal', 10); return mb.obj('turret', c, mats, (x, y, 0), .13)

def fir(key, h=14.0):
    """a spruce under snow: drooping layers with ragged edges"""
    r = rng('fir', key); mb = MB(); tube(mb, [(0, 0, -.5), (0, 0, h * .97)], [h * .016, .02], 'dark', 5); n = 11
    for k in range(n):
        q = k / (n - 1); z = h * (.10 + .84 * q); R = h * .20 * (1 - q) ** .85 + .12; m = 18; a = np.arange(m + 1) * 2 * math.pi / m + r.random(); j = np.where(np.arange(m + 1) % 2, 1.0, .58) * (1 + .22 * r.normal(size=m + 1)); j[-1] = j[0]; zz = r.normal(size=m + 1) * .10; zz[-1] = zz[0]
        P = [np.stack([R * e * jj * np.cos(a), R * e * jj * np.sin(a), z + dz + zz * e], -1) for e, jj, dz in ((.02, 1, h * .085), (.55, 1, h * .012), (1, j, -h * .040))]; mb.grid(np.stack(P), 'slate'); mb.grid(np.stack([P[0] + (0, 0, .10), P[1] + (0, 0, .16), P[1] * .3 + P[2] * .7 + (0, 0, .07)]) * np.array([.94, .94, 1]), 'snow')
    return mb
