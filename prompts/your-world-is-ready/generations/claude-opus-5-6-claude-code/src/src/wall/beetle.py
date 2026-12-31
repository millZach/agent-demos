"""One beetle, 1 unit long, head towards +x, back +z, belly at z = 0. Six species, legs in different places. For Blender."""
import numpy as np

from wall import bl
from wall.bl import N, bpy, material, mesh, spline, tube, unit

# length of the parts, width, height, look: (elytra 0 metal green, 1 black, 2 bronze, 3 dark blue-black, 4 brown)
SPECIES = [dict(w=.56, h=.34, neck=.80, head=.17, pro=.24, col=(.045, .190, .050), col2=(.26, .150, .030), metal=.85, rough=.22, stri=.25, leg=.24, ant=.18),
           dict(w=.44, h=.27, neck=.74, head=.21, pro=.23, col=(.013, .013, .016), col2=(.025, .022, .040), metal=.35, rough=.20, stri=1.0, leg=.38, ant=.42),
           dict(w=.52, h=.32, neck=.84, head=.16, pro=.25, col=(.300, .125, .035), col2=(.080, .150, .045), metal=.88, rough=.26, stri=.5, leg=.26, ant=.2),
           dict(w=.40, h=.24, neck=.72, head=.20, pro=.22, col=(.030, .055, .085), col2=(.070, .035, .080), metal=.80, rough=.20, stri=.9, leg=.40, ant=.45),
           dict(w=.50, h=.33, neck=.86, head=.19, pro=.25, col=(.075, .028, .012), col2=(.030, .016, .010), metal=.15, rough=.24, stri=.7, leg=.27, ant=.22),
           dict(w=.54, h=.30, neck=.82, head=.17, pro=.25, col=(.030, .140, .095), col2=(.180, .190, .040), metal=.85, rough=.30, stri=.35, leg=.25, ant=.18)]


def mats():
    m = bpy.data.materials.get("BEETLE")
    if m:
        return m
    m, n = material("BEETLE")
    tone = n.node("ShaderNodeAttribute", attribute_name="tone", attribute_type="INSTANCER").outputs["Fac"]
    a, b = n.attr("c1", "Vector"), n.attr("c2", "Vector")
    s = n.attr("s", "Vector")
    me, ro, hard = n.sep(s)
    lw = n.node("ShaderNodeLayerWeight", {0: .45}).outputs[1]
    c = n.mix(a, b, n.math("ADD", n.math("MULTIPLY", lw, .85), n.math("MULTIPLY", n.math("SUBTRACT", tone, .5), .9), clamp=True))
    c = n.mix(c, n.mix((.45, .45, .45), (1.7, 1.6, 1.5), tone), 1, "MULTIPLY")
    co = n.attr("p", "Vector")
    d = n.noise(co, 60, 3, .7)
    dust = n.ramp(n.noise(co, 7, 4, .7), .55, .8, 0, .16)
    c = n.mix(c, (.16, .13, .09), dust)
    n.out(n.principled(Base_Color=c, Metallic=me, Roughness=n.math("ADD", ro, dust), Coat_Weight=.6, Coat_Roughness=.07, Normal=n.bump(d, .012, .25)))
    return m


def one(i, seed, legs=0):
    s = SPECIES[i]
    r = np.random.default_rng(seed)
    parts = []
    w, h = s["w"] / 2, s["h"]
    x1 = .5 - s["head"] * .8                                        # front of the pronotum
    x0 = x1 - s["pro"]                                              # elytra begin
    # elytra: half shells left and right of a seam, with striae
    nu, nv = 22, 21
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    X = x0 - u * (x0 + .5)
    wid = w * np.clip(1 - np.abs((u - .36) / .66) ** 2.6, 0, 1) ** .5 * 1.0
    wid[0] = w * .86
    hh = h * (.62 + .38 * np.sin(np.clip(u * 1.9 + .35, 0, np.pi) ** .9)) * np.clip(1 - np.maximum(u - .62, 0) / .39, 0, 1) ** .55
    for sd in (-1, 1):
        a = v * np.pi / 2 * 1.06                                    # 0 = seam, 1 = rim
        gro = .012 * s["stri"] * np.cos(v * np.pi * 2 * 6) * np.sin(np.pi * np.clip(u * 1.02, 0, 1)) ** .3
        Yy = sd * (np.sin(a) * (wid + gro) + .0035)
        Zz = .045 + np.cos(a) ** .82 * (hh - .045 + gro) if False else .045 + np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .82 * (hh - .045 + gro)
        P = np.stack([X, Yy, Zz], -1).reshape(-1, 3)
        I, K = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
        f = np.stack([I * nv + K, I * nv + K + 1, (I + 1) * nv + K + 1, (I + 1) * nv + K], -1).reshape(-1, 4)
        parts.append((P, f if sd < 0 else f[:, ::-1], 0))

    def dome(xa, xb, wa, wb, wm, ha, hb, kind, nu=9, nv=15, z=.05):
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
        W = (wa * (1 - u) + wb * u) + (wm - (wa + wb) / 2) * 4 * u * (1 - u)
        HH = (ha * (1 - u) + hb * u) * (1 - .0 * u)
        end = np.where((u < .001) | (u > .999), .93, 1.0)
        a = v * np.pi / 2 * 1.05
        P = np.stack([xa + (xb - xa) * u, np.sin(a) * W * end, z + np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8 * (HH * end - z)], -1).reshape(-1, 3)
        I, K = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
        f = np.stack([I * nv + K, (I + 1) * nv + K, (I + 1) * nv + K + 1, I * nv + K + 1], -1).reshape(-1, 4)
        cap = [[(nu - 1) * nv + k, (nu - 1) * nv + nv - 1 - k - 1, (nu - 1) * nv + nv - 1 - k, (nu - 1) * nv + nv - 1 - k] for k in range(nv // 2)]
        parts.append((P, f, kind))
        c = np.array([[xb + .004, 0, HH[-1, 0] * .5]])
        ring = P[(nu - 1) * nv:]
        parts.append((np.vstack([ring, c]), np.array([[k, nv, k + 1, k + 1] for k in range(nv - 1)]), kind))
    dome(x0 - .004, x1, w * .93, w * s["neck"] * .80, w * 1.0, h * .86, h * .60, 1)
    hw = w * s["neck"] * .62
    dome(x1 - .012, .47, hw, hw * .62, hw * .98, h * .50, h * .26, 2, 7, 13)
    # belly
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    parts.append((np.vstack([np.stack([.0 + .47 * np.cos(a), w * .86 * np.sin(a), 0 * a + .055], 1), [[0, 0, .01]]]), np.array([[20, (k + 1) % 20, k, k] for k in range(20)]), 3))

    def tb(p, rad, nv=5, kind=3, n=0):
        p = np.asarray(p, float)
        if n:
            p = spline(p, n)
        V, f = tube(p, np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(rad)), rad), nv)
        parts.append((V, f, kind))
    for sd in (-1, 1):                                              # eyes, feelers, jaws
        q = np.array([x1 + (.47 - x1) * .45, sd * hw * .86, h * .30])
        g = np.linspace(-np.pi / 2, np.pi / 2, 6)
        V, f = bl.lathe(np.c_[np.cos(g), np.sin(g)] * hw * .27, 8)
        parts.append((V + q, f, 4))
        b0 = np.array([.45, sd * hw * .60, h * .22])
        sw = r.uniform(.2, .9)
        tb([b0, b0 + s["ant"] * np.array([.35, sd * .35, .22]), b0 + s["ant"] * np.array([.75, sd * (.6 + .3 * sw), .16]), b0 + s["ant"] * np.array([1.0, sd * (.9 + .4 * sw), .02])], [.013, .010, .011, .015 if s["ant"] < .3 else .007], 5, 3, 8)
        tb([(.45, sd * .035, h * .16), (.505, sd * .040, h * .13), (.530, sd * .008, h * .12)], [.018, .013, .004], 5)
        for j, (xh, out, fw) in enumerate(((x1 - .10, .75, .75), (x0 - .10, 1.0, .05 - .25), (x0 - .24, .95, -.95))):   # front, middle, hind legs
            L = s["leg"] * (1, 1.05, 1.35)[j]
            ph = r.normal(0, .20)
            hip = np.array([xh, sd * w * .62, .055])
            dirv = np.array([fw * .75 + ph, sd * out, 0])
            dirv = dirv / np.linalg.norm(dirv)
            lift = r.uniform(.0, .25) * (r.random() < .3)
            kn = hip + dirv * L * .78 + (0, 0, L * .42)
            an = kn + unit(dirv + np.array([fw * .5, 0, 0])) * L * .72 + (0, 0, -L * .62 + lift)
            an[2] = max(an[2], .012)
            to = an + unit(dirv + np.array([fw * 1.0, 0, 0])) * L * .52
            to[2] = .008 + lift
            tb([hip, (hip + kn) / 2 + (0, 0, .012), kn], [.026, .034, .020], 6)
            tb([kn, an], [.020, .016], 5)
            tb([an, (an + to) / 2, to], [.010, .009, .006], 4)
            for z in (.35, .65, .9):                                # spines of the shin
                q = kn + (an - kn) * z
                tb([q, q + unit(dirv * .8 + np.array([0, 0, -.6])) * .035], [.006, .001], 3)
    VV, FF, K, b = [], [], [], 0
    for V, f, k in parts:
        f = np.asarray(f)
        VV.append(V); FF.append(f + b); K.append(np.full(len(V), k)); b += len(V)
    V, F, K = np.vstack(VV), np.vstack(FF), np.concatenate(K)
    c = np.array(s["col"])
    c1 = np.where((K == 0)[:, None], c, np.where((K == 1)[:, None], c * .8, np.where((K == 2)[:, None], c * .5, (.007, .006, .006))))
    c2 = np.where((K < 3)[:, None], np.array(s["col2"]), (.012, .010, .010))
    S = np.stack([np.where(K < 3, s["metal"], .1), np.where(K < 3, s["rough"], np.where(K == 4, .08, .32)), K * 0.0], 1)
    me = bl.mesh(f"BEETLE_{i}_{seed}", V, F, mats(), {"c1": c1, "c2": c2, "s": S, "p": V + seed}, True, _dummy())
    return me


_c = {}


def _dummy():
    n = "BEETLE_KINDS"
    return bpy.data.collections.get(n) or bpy.data.collections.new(n)


def kinds(variants=3):
    """collection with species x variants objects, in the order species * variants + variant"""
    c = _dummy()
    if len(c.objects):
        return c
    for i in range(len(SPECIES)):
        for k in range(variants):
            o = one(i, i * 10 + k)
            o.name = f"BEETLE_{i:02d}_{k}"
    return c
