"""bubbles, drifting snow of plankton, air under the ice, light curtains from the two lines"""
from mats import *
from ice import zb, zq, clue_d
import sub
def build(c):
    q = np.random.default_rng(66)
    # curtains: moonlight falling through the two scored lines, bent by the water
    m = np.array([.777, -.384, .499]); hz = unit(m[:2]); L_ = np.array([-hz[0] * .652, -hz[1] * .652, -.758]); b = B("h", "u")
    for a, e in LINES:
        u, h = np.meshgrid(np.linspace(0, 1, 60), np.linspace(0, 1, 30), indexing="ij"); x = a[0] + (e[0] - a[0]) * u; y = a[1] + (e[1] - a[1]) * u; z = zb(x, y, False) + .004; V = np.stack([x, y, z], -1) + h[..., None] * .40 * L_; V = V.reshape(-1, 3); b.add((V, grid(60, 30)), h=h.ravel(), u=u.ravel())
    n = N("moonlight in the water"); t = n.t; h, u = attr(n, "h"), attr(n, "u"); T = n("Value"); T.outputs[0].default_value = 0; key(T.outputs[0], "default_value", [(-2, 0.0), (56, 58.0)]); st = noise(n, comb(t, u * 26.0, h * .6, X(t, T.outputs[0]) * .10), 1.0, 4, .6); wide = noise(n, comb(t, u * 6.0, h * .3, X(t, T.outputs[0]) * .06), 1.0, 2); fa = (h * -3.6).exp() * (1.0 - h.ss(.55, 1.0)) * (u * 12.0).clamp() * ((1.0 - u) * 12.0).clamp()
    k = fa * (st * 1.2 - .25).max(0.0) * (wide * 1.4 + .1); fc = X(t, n("LayerWeight", None, Blend=.5).outputs["Facing"]); k = k * (1.0 / (1.06 - fc)).min(4.0) * .20
    mt = off(n.out(n("AddShader", None, i0=n("BsdfTransparent"), i1=n("Emission", None, Color=(.36, .92, .86), Strength=k)))); o = b.build("moon curtains", c, mt); o.visible_shadow = False; o.visible_diffuse = False
    # plankton
    b = B("ph", "rnd"); V0, F0 = sph(1, 6, 4); k = 0
    while k < 2600:
        p = q.uniform(-.75, .75, 3); r = np.linalg.norm(p); 
        if r > .73 or p[2] > .24 or p[2] < -.40 + .16 * p[1] / .7: continue
        k += 1; s = np.exp(q.normal(np.log(.00054), .36)); b.add((V0 * s * q.uniform(.6, 1.3, 3) + p, F0), 0, ph=q.uniform(0, 6.28), rnd=q.random())
    n = N("plankton"); r = attr(n, "rnd"); cc = tinted(n, (.50, .56, .50)); o = b.build("plankton", c, wet(n, glow(n, n("AddShader", None, i0=n("BsdfDiffuse", None, Color=cc), i1=n("BsdfTranslucent", None, Color=cc)), (.10, .34, .28), r * .05)))
    g = GN("drift"); ph, r = g.attr("ph"), g.attr("rnd"); t = g.time; g.offset((t * .16 + ph).sin() * .045 + (t * .9 + ph * 3.0).sin() * .0022, (t * .13 + ph * 2.0).sin() * .035 + (t * .7 + ph * 5.0).cos() * .002, (t * .11 + ph * 1.3).cos() * .040 + (t * 1.1 + ph * 4.0).sin() * .002); g.on(o)
    # air caught under the ice
    A = air(); b = B(); 
    for i in range(150):
        a, r = q.uniform(0, 6.28), .70 * np.sqrt(q.random()); x, y = r * np.cos(a), r * np.sin(a)
        if clue_d(np.array([x]), np.array([y]))[1][0] < .03: continue
        s = np.exp(q.normal(np.log(.0065), .6)); z = zq(x, y); V, F = sph(1, 26, 12); an = np.arctan2(V[:, 1], V[:, 0]); V = V * (s * (1 + .35 * np.sin(an * 2 + i) + .18 * np.sin(an * 3 + i * 2.2)))[:, None]; V[:, 2] = V[:, 2] / np.maximum(1, s / .0024) * 1.0; b.add((V + (x, y, z - .0004), F))
    b.build("air under the ice", c, A)
    # bubbles from the boat: every one rises, wobbles, comes to rest under the ice, shrinks away and starts again
    b = B("ph", "tb", "sz", "zc", "rv", vec=("loc", "org")); V0, F0 = sph(1, 14, 9); per = 8.0; n_ = 150
    for i in range(n_):
        burst = i % 5; tb = -per + per * (i / n_) + q.uniform(0, .10) if burst else -per + per * (int(i / n_ * 7) / 7) + q.uniform(0, .35); s = np.exp(q.normal(np.log(.0021), .42)); o_ = np.array((-.118, .004, .012) if burst > 1 else (-.018, -.004, .088)) * sub.SCALE; xe = float(sub.sx(max(tb + (per if tb < -4 else 0), -1.4))) + o_[0]; zc = float(zb(np.array([xe - .01]), np.array([sub.SY + .01]))[0]) - s * .5 - .001; b.add((V0, F0), ph=q.uniform(0, 6.28), tb=tb, sz=s, zc=zc, rv=.055 + 9.0 * s + q.uniform(0, .012), loc=V0, org=np.array(o_) + q.normal(size=3) * .0022)
    o = b.build("bubbles", c, A); g = GN("rise"); ph, tb, sz, zc, rv = [g.attr(a) for a in ("ph", "tb", "sz", "zc", "rv")]; lx, ly, lz = g.attr("loc", "FLOAT_VECTOR"); ox, oy, oz = g.attr("org", "FLOAT_VECTOR"); t = g.time; age = (t - tb) % per; t0 = (t - age).max(-1.45)
    x0 = (1.0 - ((t0 + 1.5) / -5.2).exp()) * .33 - .265 + ox; z0 = (1.0 - ((t0 + 1.5) / -5.0).exp()) * .040 - .125 + oz; up = age * rv; zz = (z0 + up).min(zc); arr = (z0 + up - zc).ss(-.004, .010); mv = (1.0 - arr); size = sz * age.ss(0.0, .22) * (1.0 - age.ss(per - 1.1, per)) * (up * .8 + 1.0)
    wob = up.ss(.0, .05) * mv; wx, wy = (age * 7.0 + ph).sin() * .0042 * wob + (ph * 3.0).sin() * .030 * up, (age * 6.1 + ph * 2.0).cos() * .0042 * wob + (ph * 5.0).sin() * .030 * up
    sq = 1.0 - arr * .45 + (age * 15.0 + ph).sin() * .14 * mv; g.position(x0 + wx + lx * size * (1.12 - sq * .12) + arr * (ph * 7.0).sin() * .010, wy + oy + sub.SY + ly * size, zz + lz * size * sq * .82); g.on(o)
