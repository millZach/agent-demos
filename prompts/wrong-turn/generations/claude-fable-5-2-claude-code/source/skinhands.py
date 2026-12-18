"""Bare hands in the pilot's own skin. Proportions: middle finger about 0.85 of the palm length."""
from kit import *
A = lambda *v: np.array(v, float)
unit = lambda v: np.asarray(v, float) / max(1e-9, np.linalg.norm(v))

def digit(p, J, R, N):  # J: knuckle, joint, joint, tip; N: which way the back of the finger faces at each
    d = capsule(p, J[0], J[1], R[0], R[1])
    for a, b, ra, rb in zip(J[1:], J[2:], R[1:], R[2:]): d = U(d, capsule(p, a, b, ra, rb), .055)
    n = len(J); d = U(d, sphere(p, A(*J[-1]) - N[-1] * R[-1] * .16, R[-1] * .97), .05)  # soft pad under the fingertip
    for j in range(1, n - 1):
        d = U(d, sphere(p, A(*J[j]) + N[j] * R[j] * .08, R[j] * .955), .06); t = unit(A(*J[j + 1]) - A(*J[j - 1])); q = (p - V(*J[j])); s = q @ V(*t); o = np.clip((q @ V(*N[j])) / R[j], 0, 1); far = np.clip(2.1 - np.sqrt((q * q).sum(1)) / R[j], 0, 1)
        d = d + np.float32(.0034 * np.cos(s * 150) * np.exp(-(s / .038) ** 2) * o * far)  # skin folds on the back of the joint only
    return d
def hand(p, wrist, arm, F, R, NF, T, TR, NT, pad):
    """wrist point, direction up the forearm, four fingers, thumb, and the palm-side direction"""
    w, arm, pad = A(*wrist), unit(arm), unit(pad); side = A(*F[3][0]) - A(*F[0][0]); d = None
    for i in range(4): m = capsule(p, w + side * (i / 3 - .5) * .56, A(*F[i][0]), .145, R[i][0] * 1.12); d = m if d is None else U(d, m, .16)
    k = [A(*f[0]) for f in F]; mid = sum(k) / 4
    d = U(d, capsule(p, lerp(w, k[3], .25) + pad * .07, lerp(w, k[3], .80) + pad * .05, .125, .11), .12)  # heel of the hand
    d = U(d, capsule(p, w, w + arm * .62, .190, .200), .16)
    fs = None
    for J, r, n in zip(F, R, NF): f = digit(p, J, r, n); fs = f if fs is None else U(fs, f, .016)
    d = U(d, fs, .085)
    for i in range(4): d = U(d, sphere(p, A(*F[i][0]) + NF[i][0] * R[i][0] * .20, R[i][0] * .95), .10)  # knuckle row
    base = w + (A(*T[0]) - w) * .18 + pad * .04; th = U(capsule(p, base, T[0], .150, TR[0] * 1.12), digit(p, T, TR, NT), .07)
    return U(d, th, .10)
def lerp(a, b, k): return a + (b - a) * k

def nail(J, R, N):  # a thin curved plate set into the top of the fingertip
    e, dip = A(*J[-1]), A(*J[-2]); t = unit(e - dip); n = unit(N[-1] - t * (N[-1] @ t)); b = np.cross(t, n); r = R[-1]; c = e + t * r * .10; u = np.linspace(-1, 1, 17)[None, :]; v = np.linspace(-1, 1, 15)[:, None]
    half = .92 * np.sqrt(np.clip(1 - np.clip(v, -1, 0) ** 4 * .55, 0, 1)) * np.sqrt(np.clip(1 - np.clip(v, 0, 1) ** 6 * .45, 0, 1)); a = u * half; L = r * .56; lift = r * (np.sqrt(np.clip(1.10 - (a * .86) ** 2, 0, 1.2))) * (1 - .16 * np.clip(v, 0, 1) ** 2) - r * .035 - r * .10 * np.clip(-v - .55, 0, 1)
    return c + (a * r * .76)[..., None] * b + (v * L * np.ones_like(a))[..., None] * t + lift[..., None] * n

def fitted(J, R, N):
    g = nail(J, R, N); sh = g.shape; p, n = project(lambda q: digit(q, J, R, N), g.reshape(-1, 3), 10); u = np.linspace(-1, 1, 17)[None, :]; v = np.linspace(-1, 1, 15)[:, None]; edge = np.maximum(np.abs(u), np.maximum(-v, v * .72)); return (p + n * (.009 - .017 * edge ** 7).reshape(-1, 1)).reshape(sh)

def cyl(r, deg, z): a = math.radians(deg); return A(r * math.cos(a), -r * math.sin(a), z)
def grip_pose():  # left hand on the side of a mug that stands on the z axis
    F, R, N = [], [], []
    for z0, z1, a0, span, r in ((.262, .315, 20, 1.0, .112), (.060, .125, 24, 1.06, .117), (-.143, -.070, 23, 1.0, .112), (-.330, -.262, 17, .86, .098)):
        an = [a0, a0 + 41 * span, a0 + 69 * span, a0 + 88 * span]; rr = [.655, .625, .548, .412 + r * .80]; F.append([cyl(q, a, lerp(z0, z1, k)) for q, a, k in zip(rr, an, (0, .5, .85, 1))]); R.append([r * 1.08, r, r * .95, r * .86]); N.append([unit(cyl(1, a + o, .06)) for a, o in zip(an, (-14, 0, 8, 10))])
    T = [A(.70, .20, .315), A(.585, .00, .515), A(.440, -.135, .590)]; TR = [.140, .128, .112]; NT = [unit(A(.55, -.1, .8)), unit(A(.35, -.15, .9)), unit(A(.2, -.2, .95))]
    return dict(wrist=A(.845, .50, -.17), arm=A(.30, .86, -.40), F=F, R=R, NF=N, T=T, TR=TR, NT=NT, pad=A(-1, .1, 0))
def rest_pose(lift=(0, 0, 0, 0)):  # right hand lying relaxed on the desk, fingers loosely curled
    F, R, N = [], [], []
    for i, (x, y0, ln, r) in enumerate(((.300, -.10, .93, .112), (.098, -.17, 1.0, .117), (-.106, -.14, .94, .112), (-.295, -.03, .76, .098))):
        h = lift[i]; s = x * .36; P = [A(x, y0, .235), A(x + s * .36, y0 - .37 * ln, .295 + h * .55), A(x + s * .60, y0 - .60 * ln, .185 + h * .95), A(x + s * .70, y0 - .735 * ln, .075 + h * 1.15)]
        F.append(P); R.append([r * 1.08, r, r * .95, r * .86]); ax = A(1, 0, 0); N.append([unit(np.cross(ax, unit(P[min(3, j + 1)] - P[max(0, j - 1)]))) for j in range(4)]); N[-1] = [n if n[2] > 0 else -n for n in N[-1]]
    T = [A(.435, .20, .150), A(.585, -.085, .135), A(.600, -.315, .095)]; TR = [.140, .126, .110]; NT = [unit(A(.35, .1, .9)), unit(A(.45, .0, .88)), unit(A(.40, -.1, .9))]
    return dict(wrist=A(0, .62, .185), arm=A(0, 1, .03), F=F, R=R, NF=N, T=T, TR=TR, NT=NT, pad=A(0, 0, -1))
BOX = dict(grip=((-.45, -.95, -.62), (1.35, 1.25, .85)), rest=((-.58, -1.12, -.12), (.88, 1.30, .56)))

def flesh(name, pose):
    """Same skin as the face, flushed at knuckles and fingertips."""
    m = Mat(name, rough=.46, Subsurface_Weight=.28, Subsurface_Radius=(.9, .32, .18), Subsurface_Scale=.09, Specular_IOR_Level=.42); co = m.obj(); base = m.mix(m.ramp(m.noise(2.2, 5, co), [(.35, 0.), (.68, 1.)]), '#C98A66', '#B97455')
    pts = [(j, .17, .42) for j in [f[0] + n[0] * .08 for f, n in zip(pose['F'], pose['NF'])]] + [(f[1], .13, .36) for f in pose['F']] + [(f[3], .17, .50) for f in pose['F']] + [(pose['T'][-1], .18, .5)]
    for c, r, amt in pts: base = m.mix(m.math('MULTIPLY', m.ramp(m.math('DIVIDE', m.n('ShaderNodeVectorMath', 1, operation='DISTANCE', i0=co, i1=Vector(c)), r), [(.2, 1.), (1., 0.)]), amt), base, '#BC4F38')
    crack = m.ramp(m.n('ShaderNodeNewGeometry', 7), [(.40, 1.), (.485, 0.)]); base = m.mix(m.math('MULTIPLY', crack, .55), base, '#7A3322'); m.set(**{'Base Color': base, 'Roughness': m.ramp(m.noise(9, 4, co), [(.3, .38), (.7, .58)])}); m.bump(m.n('ShaderNodeTexVoronoi', Vector=co, Scale=60.), .14, .008); m.bump(m.noise(24, 6, co), .20, .012); return m.m
def build(kind, parent):
    pose = grip_pose() if kind == 'grip' else rest_pose(); o = sculpt('hand_' + kind, lambda p: hand(p, **pose), *BOX[kind], .0115, flesh('flesh_' + kind, pose), parent); nm = bpy.data.materials.get('nail')
    if not nm: q = Mat('nail', '#D9A088', .24, Subsurface_Weight=.2, Subsurface_Radius=(.6, .25, .15), Subsurface_Scale=.04, Coat_Weight=.35, Coat_Roughness=.15); nm = q.m
    N = []
    for J, r, n in list(zip(pose['F'], pose['R'], pose['NF'])) + [(pose['T'], pose['TR'], pose['NT'])]: g = grid('nail', fitted(J, r, n), nm, False, parent); so = g.modifiers.new('s', 'SOLIDIFY'); so.thickness = .012; so.offset = 0; N.append(g)
    return o, N
def project(fn, pts, steps=12):
    p = np.float32(pts); e = .004
    for _ in range(steps): d = fn(p); g = np.stack([fn(p + V(*(e * np.eye(3)[i]))) - fn(p - V(*(e * np.eye(3)[i]))) for i in range(3)], 1); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6); p = p - g * d[:, None]
    return p, g
def drum(H, lift):  # re-sculpt the resting hand with fingers raised
    o, N = H; pose = rest_pose(lift); n = sculpt('tmp', lambda p: hand(p, **pose), *BOX['rest'], .0135, o.data.materials[0]); old = o.data; o.data = n.data; bpy.data.objects.remove(n); bpy.data.meshes.remove(old)
    for g, J, r, q in zip(N, pose['F'], pose['R'], pose['NF']): g.data.vertices.foreach_set('co', np.float32(fitted(J, r, q)).ravel()); g.data.update()
