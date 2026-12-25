"""the dunes: height function, sand mesh, sand cut against the glass"""
import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
RG = .784; S = .09                       # S: globe metres for one real metre
_g = {}
def noise(x, y, f, seed=0):
    """smooth value noise -1..1"""
    if seed not in _g: _g[seed] = np.random.default_rng(1000 + seed).uniform(-1, 1, (256, 256)).astype(np.float32)
    G = _g[seed]; u = x * f + 57.3; v = y * f + 91.7; i = np.floor(u).astype(int); j = np.floor(v).astype(int); a = u - i; b = v - j
    a = a*a*a*(a*(a*6-15)+10); b = b*b*b*(b*(b*6-15)+10); g = lambda p, q: G[p % 256, q % 256]
    return (g(i, j)*(1-a) + g(i+1, j)*a)*(1-b) + (g(i, j+1)*(1-a) + g(i+1, j+1)*a)*b
def fbm(x, y, f, seed=0, o=4, p=.5): return sum(noise(x + 3.1*k, y - 1.7*k, f * 2.03**k, seed + k) * p**k for k in range(o))
def ss(a, b, v): u = np.clip((v - a) / (b - a), 0, 1); return u*u*(3 - 2*u)
def spline(P, n=160):
    P = np.asarray(P, float); Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); out_ = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, n // (len(P)-1), endpoint=False)[:, None]; a, b, c, d = Q[i-1:i+3]
        out_.append(.5*((2*b) + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (-a+3*b-3*c+d)*t**3))
    return np.vstack(out_ + [P[-1:]])
# crests: x, y, height. windward side lies left of the walking direction (back to front seen from above: +1 = right side is the lee)
PEAK = (-.225, .485, .425)
FRONT = spline([PEAK, (-.232, .385, .318), (-.212, .285, .215), (-.240, .180, .130), (-.325, .100, .070), (-.430, .045, .030)], 200)
WEST = spline([PEAK, (-.36, .455, .335), (-.50, .38, .24), (-.62, .27, .16), (-.72, .14, .09)], 120)
EAST = spline([PEAK, (-.10, .575, .345), (.05, .60, .27), (.20, .66, .20), (.36, .68, .14)], 120)
HERO = np.vstack([EAST[::-1], FRONT[1:150]])                       # the crest the wind takes sand from
SEC = spline([(.78, .02, .06), (.66, .13, .15), (.55, .24, .22), (.47, .36, .27), (.49, .48, .29), (.42, .60, .22), (.30, .72, .12)], 200)
def ridge(x, y, arms, west, east):
    """sand at its angle of rest: upper envelope of cones that stand on the crest lines"""
    C = np.vstack(arms)[::2].astype(np.float32); X = np.stack([x.ravel(), y.ravel()], 1).astype(np.float32); O = np.empty(len(X), np.float32)
    for a in range(0, len(X), 40000):
        q = X[a:a+40000]; dx = q[:, None, 0] - C[None, :, 0]; dy = q[:, None, 1] - C[None, :, 1]; d = np.hypot(np.where(dx < 0, west*dx, east*dx), .70*dy); O[a:a+40000] = (C[None, :, 2] - d).max(1)
    return O.reshape(x.shape)
F0 = np.array([-.035, -.235]); TENT = np.array([.205, .085]); WATER = np.array([.475, -.255]); CAMELS = [(-.290, -.355), (-.485, -.130), (-.215, -.060)]
CAMROT = (np.radians(158), np.radians(52), np.radians(196))
MAN = np.array([.062, -.352])
def smax(a, b, k=.016): return np.logaddexp(a/k, b/k)*k
def base(x, y): return -.372 + .165*ss(-.72, .5, y) + .012*fbm(x, y, 3.1, 3, 3)
LEVEL = base(np.array([.475]), np.array([-.255]))[0] - .004
def big(x, y):
    """without ripples and prints"""
    b = base(x, y); wob = .006*fbm(x, y, 7, 230, 3); h = np.maximum(ridge(x + wob, y - wob, (FRONT, WEST, EAST), .60, .70), -.1); h2 = np.maximum(ridge(x + wob, y, (SEC,), .55, .70), -.1); ax_ = np.interp(y, FRONT[::-1, 1], FRONT[::-1, 0])
    ta = np.radians(-26); ka, kb = (x-TENT[0])*np.cos(ta) + (y-TENT[1])*np.sin(ta), -(x-TENT[0])*np.sin(ta) + (y-TENT[1])*np.cos(ta); dt_ = np.hypot(np.maximum(np.abs(ka)-.272, 0), np.maximum(np.abs(kb+.018)-.172, 0)); cap = 1.05*dt_ + .002; h = np.minimum(h, cap); h2 = np.minimum(h2, cap)
    lee = ss(.0, .012, x - ax_)*ss(.05, .12, y)*ss(.03, .07, h)*(1-ss(.50, .56, y)); l2 = 0*h
    far = sum(ss(c-.05, c, y + .02*np.sin(x*9+c*40)) * (1-ss(c, c+.09, y + .02*np.sin(x*9+c*40))) * hh for c, hh in ((.60, .06), (.70, .08)))
    z = b + smax(smax(h, h2, .010), 0*h, .020) - .014 + far*(np.maximum(h, h2) < .02)
    flat = 1-ss(.0, .085, dt_); zt = base(*TENT) + .004; z = z*(1-flat) + zt*flat           # tent stands on level ground
    w = np.exp(-(((x-WATER[0])/.140)**2 + ((y-WATER[1])/.100)**2)**1.6); z = z - .030*w; q_ = np.sqrt(((x-WATER[0])/.140)**2 + ((y-WATER[1])/.100)**2); L_ = LEVEL + .0035 - .05*np.clip(q_-1.22, 0, 9) - .09*np.clip(1.10-q_, 0, 9); z = np.where(q_ < 2.2, smax(z, L_, .0025), z)
    return z, np.clip(lee, 0, 1), h, w, flat
def runners():
    """the clue: two lines on the smooth windward face of the highest dune"""
    t = np.linspace(0, 1, 90)[:, None]; a, b, c = np.array([-.470, .175]), np.array([-.375, .215]), np.array([-.290, .370]); P = a*(1-t)**2 + 2*b*t*(1-t) + c*t*t
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = np.stack([-T[:, 1], T[:, 0]], 1); return [P + n*.021, P - n*.021], t[:, 0]
def prints(rng):
    """foot prints: camels' road from the left gap to the camp, feet between fire, tent and water. x, y, size, depth"""
    out_ = []
    for path, st, r, dp in (([(-.70, -.22), (-.56, -.31), (-.44, -.42), (-.30, -.44), (-.20, -.36)], .020, .0085, .0040), ([(-.03, -.17), (.05, -.10), (.13, -.03)], .013, .0052, .0028), ([(.05, -.25), (.18, -.30), (.30, -.29), (.37, -.27)], .013, .0052, .0028), ([(.17, -.09), (.27, -.18), (.36, -.24)], .013, .005, .0026), ([(-.10, -.30), (-.18, -.29), (-.25, -.24)], .013, .005, .0026), ([(-.05, -.32), (.06, -.44), (.22, -.52), (.36, -.55)], .014, .0052, .003)):
        P = spline(path, 400); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for k, s_ in enumerate(np.arange(0, L[-1], st)):
            i = min(np.searchsorted(L, s_), len(P)-2); d = P[i+1]-P[i]; d /= np.linalg.norm(d)+1e-9; n = np.array([-d[1], d[0]]); out_.append((*(P[i] + n*(1 if k % 2 else -1)*r*(.9 if r < .007 else 1.3) + rng.normal(0, r*.25, 2)), r*rng.uniform(.8, 1.15), dp*rng.uniform(.5, 1.1), d[0], d[1]))
    for _ in range(170):
        a = rng.uniform(0, 6.28); r = .055 + .10*rng.random(); d = rng.uniform(0, 6.28); out_.append((F0[0]+r*np.cos(a), F0[1]+r*np.sin(a)*.8, .005, rng.uniform(.0008, .0024), np.cos(d), np.sin(d)))
    return out_
def height(x, y, fine=True):
    z, lee, h, w, flat = big(x, y)
    if not fine: return z
    am_ = 1 - .68*ss(.30, .42, x)*ss(.05, .16, y); camp = np.exp(-(((x-.02)/.33)**2 + ((y+.17)/.21)**2)**2)
    lam = .0125; wn = np.radians(-24); u = x*np.cos(wn) + y*np.sin(wn) + .014*fbm(x, y, 5.0, 20, 3) + .10*z; ph = 2*np.pi*u/lam + 1.3*noise(x, y, 18, 31)
    am = .00105*am_*(1-lee)*(1-.85*camp)*(1-w)*(.55+.45*ss(-.5, .5, fbm(x, y, 4.2, 40, 2)))*ss(-.9, .1, fbm(x, y, 11, 44, 2)); z = z + am*(np.sin(ph) + .28*np.sin(2*ph + .9))
    z = z + lee*.0011*fbm(x*1.0, y*.25, 60, 50, 2)*(h > .03) + .0009*camp*fbm(x, y, 45, 55, 3)
    for (cx, cy), rot in zip(CAMELS, CAMROT):
        m = np.hypot(x-cx, y-cy) < .20
        if m.any(): a = (x[m]-cx)*np.cos(rot) + (y[m]-cy)*np.sin(rot) - .012; b = -(x[m]-cx)*np.sin(rot) + (y[m]-cy)*np.cos(rot); q = np.sqrt((a/.098)**2 + (b/.041)**2); wd = .55 + .45*np.clip(-(x[m]-cx)/.05, -1, 1); z[m] += .0165*wd*np.exp(-((q-1.0)/.24)**2)*(1+.3*noise(x[m], y[m], 40, 710)) - .004*np.exp(-q**4)
    for px, py, r, dp, dx, dy in prints(np.random.default_rng(5)):
        m = (np.abs(x-px) < 3.2*r) & (np.abs(y-py) < 3.2*r)
        if m.any(): a = (x[m]-px)*dx + (y[m]-py)*dy; b = -(x[m]-px)*dy + (y[m]-py)*dx; q = np.sqrt((a/(1.35*r))**2 + (b/(.8*r))**2); z[m] += dp*(-np.exp(-(q**4)) + .42*np.exp(-((q-1.32)/.3)**2))
    L, t = runners()
    for P in L:
        m = (x > -.56) & (x < -.22) & (y > .12) & (y < .50); q = np.stack([x[m], y[m]], 1); d = ((q[:, None] - P[None])**2).sum(2); i = d.argmin(1); d = np.sqrt(d.min(1)); f = ss(0, .10, t[i])*(1-ss(.90, 1, t[i])); r = .0052
        z[m] += f*(-.0060*np.exp(-(d/r)**4) + .0026*np.exp(-((d-1.7*r)/(.5*r))**2))
    return z
def zat(x, y): return float(height(np.array([[float(x)]]), np.array([[float(y)]]), False)[0, 0])
def sand_material():
    n = N("sand"); tc = n("TexCoord").outputs["Object"]; P = "/root/work/christmas/w_desert/props/"
    mp = lambda s_: n("Mapping", None, Vector=tc, Scale=(s_, s_, s_)).outputs[0]
    big_ = n("TexNoise", None, Vector=tc, Scale=7, Detail=4).outputs[0]; gr = n("TexNoise", None, Vector=tc, Scale=900, Detail=2, Roughness=.8).outputs[0]; me_ = n("TexNoise", None, Vector=tc, Scale=140, Detail=5, Roughness=.65).outputs[0]
    c1 = n.ramp(big_, [(.3, (.50, .335, .19)), (.7, (.63, .45, .275))]); c2 = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=.55); n.t.links.new(c1, c2.inputs[6]); n.t.links.new(n.ramp(gr, [(.32, (.42, .36, .30)), (.5, (.95, .93, .9)), (.72, (1.35, 1.3, 1.2))]), c2.inputs[7]); col = c2.outputs[2]
    ash = n("Attribute", dict(attribute_name="ash")).outputs["Fac"]; wet = n("Attribute", dict(attribute_name="wet")).outputs["Fac"]
    c3 = n("Mix", dict(data_type="RGBA"), i0=n.math("MULTIPLY", ash, n.ramp(me_, [(.3, .5), (.65, 1.0)]), True)); n.t.links.new(col, c3.inputs[6]); c3.inputs[7].default_value = (.035, .028, .024, 1)
    pale = n("Attribute", dict(attribute_name="pale")).outputs["Fac"]; c5 = n("Mix", dict(data_type="RGBA"), i0=n.math("MULTIPLY", pale, n.ramp(me_, [(.38, .15), (.6, 1.0)]), True)); n.t.links.new(c3.outputs[2], c5.inputs[6]); c5.inputs[7].default_value = (.34, .315, .29, 1); c3 = c5; c4 = n("Mix", dict(data_type="RGBA"), i0=wet); n.t.links.new(c3.outputs[2], c4.inputs[6]); c4.inputs[7].default_value = (.12, .072, .038, 1)
    hgt = n.math("ADD", n.math("MULTIPLY", gr, .35), n.math("MULTIPLY", me_, .65)); b = n("Bump", None, Height=hgt, Strength=.35, Distance=.0016)
    ro = n.math("SUBTRACT", .88, n.math("MULTIPLY", wet, .55)); return n.out(n("BsdfPrincipled", None, Base_Color=c4.outputs[2], Roughness=ro, Normal=b.outputs[0], **{"Specular_IOR_Level": .25, "Sheen_Weight": .08}))
JAR = (np.radians(-66), np.radians(-41)); FOS = (np.radians(-114), np.radians(-45.5)); BONE = (np.radians(-92), np.radians(-55))
def cut_material():
    n = N("sand cut"); W_ = "/root/work/christmas/w_desert/"; ob = n("TexCoord").outputs["Object"]; uv = n("UVMap", dict(uv_map="cut")).outputs[0]; im = n.image(W_+"cut_c.exr", "Linear Rec.709", uv); im.extension = "MIRROR"; hi = n.image(W_+"cut_h.exr", "Linear Rec.709", uv); hi.extension = "MIRROR"
    gr = n("TexNoise", None, Vector=ob, Scale=1100, Detail=2, Roughness=.8).outputs[0]; m = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=1.0); n.t.links.new(im.outputs[0], m.inputs[6]); n.t.links.new(n.ramp(gr, [(.3, .95), (.7, 1.55)]), m.inputs[7]); wet = n("Attribute", dict(attribute_name="edge")).outputs["Fac"]; c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=wet); n.t.links.new(m.outputs[2], c.inputs[6]); c.inputs[7].default_value = (.50, .44, .40, 1)
    b = n("Bump", None, Height=n.math("ADD", hi.outputs[0], n.math("MULTIPLY", gr, .22)), Strength=.75, Distance=.0022).outputs[0]; return n.out(n("BsdfPrincipled", None, Base_Color=c.outputs[2], Roughness=.88, Normal=b, **{"Specular_IOR_Level": .2}))
def build_land(c, n=1060):
    g = np.linspace(-RG, RG, n); X, Y = np.meshgrid(g, g, indexing="xy"); Z = np.full_like(X, -.3); ok = X**2 + Y**2 < (RG + .01)**2; q = height(X[ok][:, None].copy(), Y[ok][:, None].copy()); Z[ok] = q[:, 0]
    r3 = np.sqrt(X**2 + Y**2 + Z**2); inn = r3 <= RG; F = inn[:-1, :-1] | inn[1:, :-1] | inn[:-1, 1:] | inn[1:, 1:]
    rr = np.sqrt(X**2 + Y**2) + 1e-9; k = np.where(inn, 1, np.sqrt(np.maximum(RG**2 - Z**2, 0))/rr); X2, Y2 = X*k, Y*k; i = np.arange(n*n).reshape(n, n); Q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)[F]
    us, inv = np.unique(Q, return_inverse=True); V = np.stack([X2.ravel()[us], Y2.ravel()[us], Z.ravel()[us]], 1); o = quads("sand", V, inv.reshape(-1, 4), c, sand_material())
    x, y = V[:, 0], V[:, 1]; d = np.hypot(x-F0[0], (y-F0[1])); ash = np.exp(-(d/.066)**4) + .30*np.exp(-(d/.105)**2); wd = (((x-WATER[0])/.140)**2 + ((y-WATER[1])/.100)**2); wet = np.exp(-(wd/1.0)**2)
    for nm, v in (("ash", ash), ("wet", wet), ("pale", np.exp(-(d/.037)**4))): o.data.attributes.new(nm, "FLOAT", "POINT").data.foreach_set("value", np.clip(v, 0, 1).astype(np.float32))
    # the cut against the glass
    na, nr = 1400, 260; a = np.linspace(0, 2*np.pi, na, endpoint=False); ze = np.full(na, -.3)
    for _ in range(14): r = np.sqrt(RG**2 - ze**2); ze = .5*ze + .5*height((r*np.cos(a))[:, None], (r*np.sin(a))[:, None])[:, 0]
    e0 = np.arcsin(np.clip(ze/RG, -1, 1)); t = np.linspace(0, 1, nr)[:, None]; el = e0[None]*(1-t) + (-np.pi/2+.004)*t; A = np.broadcast_to(a, el.shape); R_ = np.full(el.shape, RG)
    for (aa, ee), wd_, dp in ((JAR, .070, .010), (FOS, .098, .0105)):
        dd = np.arccos(np.clip(np.sin(el)*np.sin(ee) + np.cos(el)*np.cos(ee)*np.cos(A-aa), -1, 1)); R_ = R_ - dp*np.exp(-(dd/wd_)**4)
    crumb = np.clip(noise(A*22, el*22, 3.0, 70), 0, 1)*np.exp(-t*nr/16); R_ = R_ - .0030*crumb - .0009*np.clip(noise(A*26, el*26, 2.0, 72), 0, 1); R_[0] = RG
    V = np.stack([R_*np.cos(el)*np.cos(A), R_*np.cos(el)*np.sin(A), R_*np.sin(el)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(nr-1), np.arange(na), indexing="ij"); p = i*na+j; p2 = i*na+(j+1) % na
    Q = np.stack([p, p+na, p2+na, p2], -1).reshape(-1, 4); o = quads("sand cut", V, Q, c, cut_material()); el0_ = -np.pi/2; el1_ = np.radians(-14); aq = A.reshape(-1)[Q.ravel()].reshape(-1, 4).copy(); aq[(aq.max(1)-aq.min(1)) > 3] = np.where(aq[(aq.max(1)-aq.min(1)) > 3] < 1, 2*np.pi, aq[(aq.max(1)-aq.min(1)) > 3])
    o.data.uv_layers.new(name="cut").data.foreach_set("uv", np.stack([(aq.ravel()-np.pi)/np.pi, (el.reshape(-1)[Q.ravel()]-el0_)/(el1_-el0_)], 1).astype(np.float32).ravel()); dz_ = (e0[None]-el)*RG; pool = np.exp(-(((A-np.radians(331))/.30)**2)); o.data.attributes.new("edge", "FLOAT", "POINT").data.foreach_set("value", np.clip(np.exp(-(dz_/(.006+.05*pool))**2)*(.35+.65*pool), 0, 1).astype(np.float32).ravel()); return a, ze
