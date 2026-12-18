"""Leather work gloves and the robot's grippers."""
from kit import *

def crease(d, p, J, T, amp=.0085, w=.085, reach=.19):
    T = np.array(T) / np.linalg.norm(T); v = p - V(*J); m = (v * v).sum(1) < reach ** 2
    if not m.any(): return d
    v = v[m]; q = v @ V(*T); n = vnoise(np.stack([q * 34 + v[:, 0] * 5, v[:, 1] * 7 + q * 4, v[:, 2] * 7], 1), 9) * .7 + vnoise(np.stack([q * 70, v[:, 1] * 13, v[:, 2] * 13], 1), 3) * .3; d = d.copy(); d[m] += np.float32(amp * n * np.exp(-(q / w) ** 2)); return d
def finger(p, J, R):  # J: knuckle, middle joint, end joint, tip
    d = capsule(p, J[0], J[1], R[0], R[1])
    for a, b, ra, rb in zip(J[1:], J[2:], R[1:], R[2:]): d = U(d, capsule(p, a, b, ra, rb), .075)
    for j in (1, 2): d = crease(d, p, J[j], np.array(J[j + 1]) - np.array(J[j - 1]))
    return d
def hand_sdf(p, wrist, fingers, radii, thumb, tr, web=.05):
    d = None; W_ = np.array(wrist, float)
    for i, (J, R) in enumerate(zip(fingers, radii)):  # a fan of bones makes the back of the hand
        side = np.array(fingers[-1][0]) - np.array(fingers[0][0]); b = W_ + side * ((i - 1.5) / 3) * .52; m = capsule(p, b, J[0], .150, R[0] * 1.20); d = m if d is None else U(d, m, .10)
    d = U(d, capsule(p, W_ - (np.mean([f[0] for f in fingers], 0) - W_) * .35, W_, .185, .175), .12)
    F = None
    for J, R in zip(fingers, radii): f = finger(p, J, R); F = f if F is None else np.minimum(F, f)
    d = U(d, F, web); d = U(d, U(capsule(p, W_ * .65 + np.array(thumb[0]) * .35, thumb[0], .17, tr[0] * 1.25), finger(p, thumb, tr), .05), .09)
    for J, R in zip(fingers, radii): d = U(d, sphere(p, J[0], R[0] * 1.10), .05)  # knuckles
    return d
def project(fn, pts, steps=14):  # slide points onto the surface; returns points and normals
    p = np.float32(pts); e = .004
    for _ in range(steps):
        d = fn(p); g = np.stack([fn(p + V(*(e * np.eye(3)[i]))) - fn(p - V(*(e * np.eye(3)[i]))) for i in range(3)], 1); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6); p = p - g * d[:, None]
    return p, g
def stitches(name, fn, path, outward, material, parent, gap=.034, ln=.021):  # a row of waxed thread
    C = bez(path, 400) + np.array(outward) * .12; C, N = project(fn, C); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; at = np.arange(gap, s[-1], gap); S0 = np.stack([np.interp(at - ln / 2, s, C[:, i]) for i in range(3)], 1); S1 = np.stack([np.interp(at + ln / 2, s, C[:, i]) for i in range(3)], 1); n = np.stack([np.interp(at, s, N[:, i]) for i in range(3)], 1)
    k = np.linspace(0, 1, 6)[None, :, None]; hair(name, S0[:, None] + (S1 - S0)[:, None] * k + n[:, None] * (.0035 + .006 * np.sin(k * math.pi)), .0058, material, parent, 1.)

def leather():
    m = bpy.data.materials.get('glove2')
    if m: return m, bpy.data.materials['thread']
    m = Mat('glove2', rough=.5, Sheen_Weight=.12, Sheen_Roughness=.5, Coat_Weight=.10, Coat_Roughness=.35); co = m.obj(); pt = m.n('ShaderNodeNewGeometry', 7); worn = m.ramp(m.math('ADD', m.math('MULTIPLY', m.ramp(pt, [(.50, 0.), (.57, 1.)]), .55), m.math('MULTIPLY', m.noise(6, 7, co), .6)), [(.46, 0.), (.80, 1.)]); deep = m.ramp(pt, [(.40, 1.), (.49, 0.)])
    c = m.mix(m.ramp(m.noise(2.6, 6, co), [(.32, 0.), (.72, 1.)]), '#6E3F1D', '#47260F'); c = m.mix(m.math('MULTIPLY', worn, .75), c, '#B4793F'); c = m.mix(m.math('MULTIPLY', deep, .85), c, '#1C0D05'); m.set(**{'Base Color': c, 'Roughness': m.ramp(m.noise(5, 6, co), [(.3, .40), (.7, .64)])})
    m.bump(m.n('ShaderNodeTexVoronoi', Vector=co, Scale=52.), .16, .007); m.bump(m.noise(17, 6, co, dist=.8), .30, .016); m.bump(m.noise(95, 3, co), .10, .004)
    th = Mat('thread', '#D9C7A0', .75); return m.m, th.m

def cyl(r, deg, z): a = math.radians(deg); return (r * math.cos(a), -r * math.sin(a), z)
def grip_fn():  # hand round a mug on the z axis, coming up from below: slanted, uneven fingers, thumb over the rim
    F, R = [], []
    for z0, z1, mid, tip, kn, r in ((.205, .345, 50, 139, .700, .098), (.030, .180, 56, 146, .735, .103), (-.145, .002, 55, 133, .715, .099), (-.305, -.170, 46, 108, .670, .088)):
        F.append([cyl(kn, -4, z0), cyl(.640, mid, lerp(z0, z1, .50) + .02), cyl(.530, lerp(mid, tip, .58), lerp(z0, z1, .86)), cyl(.492, tip, z1)]); R.append([r * 1.10, r * 1.02, r * .97, r * .84])
    T, TR = [(.62, .33, .10), (.62, .14, .39), (.515, -.05, .565), (.385, -.17, .560)], [.140, .124, .114, .096]
    f = lambda p: hand_sdf(p, (.80, .50, -.30), F, R, T, TR); f.bones = (F, R); return f
lerp = lambda a, b, k: a + (b - a) * k
def rest_fn(lift=(0, 0, 0, 0)):  # right hand resting on the desk, fingertips free to drum
    F, R = [], []
    for i, (x, y0, ln, r) in enumerate(((.300, -.05, .90, .108), (.100, -.13, 1.0, .114), (-.103, -.10, .94, .109), (-.290, .02, .74, .096))):
        h = lift[i]; fan = x * .58; F.append([(x, y0, .165), (x + fan * .42, y0 - .33 * ln, .205 + h * .55), (x + fan * .68, y0 - .55 * ln, .105 + h), (x + fan * .78, y0 - .70 * ln, -.015 + h * 1.15)]); R.append([r * 1.08, r * 1.0, r * .96, r * .84])
    T, TR = [(.36, .26, .05), (.56, .02, .045), (.66, -.22, .030), (.655, -.38, .0)], [.145, .130, .120, .104]
    return lambda p: hand_sdf(p, (0., .60, .10), F, R, T, TR)

def gloves(M, G):
    lea, th = leather(); g = grip_fn(); o1 = sculpt('gloveR', g, (-.75, -.95, -.80), (1.2, 1.05, .85), .0105, lea, M)
    for a, b, c in (((.86, .30, -.10), (.80, .14, .02), (.74, .02, .125)), ((.88, .28, -.20), (.82, .12, -.10), (.76, .01, -.035)), ((.86, .26, -.30), (.80, .12, -.24), (.73, .0, -.195))): stitches('stR', g, [a, b, c], (1, -.15, 0), th, M)
    for J, R in zip(*g.bones):  # one seam per finger, projected onto that finger alone
        one = lambda p, J=J, R=R: U(U(capsule(p, J[0], J[1], R[0], R[1]), capsule(p, J[1], J[2], R[1], R[2]), .075), capsule(p, J[2], J[3], R[2], R[3]), .075); up = [np.array(q) + [0, 0, R[0] * .8] for q in (J[0], J[1], J[2], J[3])]; stitches('stF', one, up, (0, -.06, .05), th, M, .030, .018)
    r = rest_fn(); o2 = sculpt('gloveL', r, (-.6, -1.0, -.25), (.95, 1.1, .45), .0115, lea, G)
    for x in (.19, .0, -.185): stitches('stL', r, [(x * .72, .38, .28), (x * .9, .18, .30), (x, .02, .30)], (0, 0, 1), th, G)
    for P, pts, q in ((M, [(.845, .62, -.36), (.865, .70, -.385), (.885, .78, -.41)], .215), (G, [(0, .80, .09), (0, .89, .085), (0, .98, .08)], .215)): tube('hem', pts, q, lea, P, 60, 120, lambda v, a: 1 + .10 * v + .035 * np.sin(np.clip(v, 0, 1) * TAU * 1.5) ** 2 + .012 * np.sin(a * 5 + v * 3) + .008 * np.sin(a * 13))
    return o1, o2
def redrum(o, lift):  # re-sculpt the resting hand with fingers raised
    lea, _ = leather(); n = sculpt('tmp', rest_fn(lift), (-.6, -1.0, -.25), (.95, 1.1, .45), .0145, lea); old = o.data; o.data = n.data; bpy.data.objects.remove(n); bpy.data.meshes.remove(old)

def prong(a, k):  # the claw finger's path; k squeezes it shut
    c, s = math.cos(a), math.sin(a); q = 1 - .42 * k; return [(c * .09, s * .09, .06), (c * .21 * (1 - .12 * k), s * .21 * (1 - .12 * k), .20), (c * .22 * q, s * .22 * q, .36 + .02 * k), (c * .11 * (1 - .75 * k), s * .11 * (1 - .75 * k), .51)]
def padpath(a, k): c, s = math.cos(a), math.sin(a); q = 1 - .42 * k; return [(c * .20 * q, s * .20 * q, .34 + .02 * k), (c * .155 * (1 - .55 * k), s * .155 * (1 - .55 * k), .44 + .01 * k), (c * .10 * (1 - .75 * k), s * .10 * (1 - .75 * k), .505)]
def close(J, k):
    for a, f, pad in J:
        C = bez(prong(a, k), 40); R = np.interp(np.linspace(0, 1, 40), [0, .5, 1], [.052, .058, .04])
        for o, pts, n, seg, r in ((f, prong(a, k), 40, 20, R[:, None]), (pad, padpath(a, k), 24, 18, .062)):
            C = bez(pts, n); T, N, B = frames(C); u = np.arange(seg) / seg * TAU; o.data.vertices.foreach_set('co', np.float32(C[:, None] + (r * np.ones((n, seg)))[..., None] * (np.cos(u)[None, :, None] * N[:, None] + np.sin(u)[None, :, None] * B[:, None])).ravel()); o.data.update()
