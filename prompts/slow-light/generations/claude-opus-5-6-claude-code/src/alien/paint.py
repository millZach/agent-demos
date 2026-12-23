"""What the skin is like where: coat or bare, pale mask or dark, wet, creased, dusty, scarred. Worked out from the sculpt, a few numbers per point, read by the materials (skin.py) and by the coat (coat.py)."""
from kit import *
from body import EYES, SHOULDER, D1, to_hand
from head import EYE, EYE_R, HUB
MOUTH = ([0, .35, .8, 1.4, 2.0, 2.6, 3.2, 4], [-16.25, -16.5, -16.70, -16.80, -16.84, -16.80, -16.66, -16.4])
def hollow(f, V, N, hs):
    """0 on open skin, towards 1 down in a crease: how much of the space just outside the skin is taken by more skin."""
    o = np.zeros(len(V))
    for h, w in hs: o += w * (1 - np.clip(ev(f, V + N * h) / h, -.2, 1))
    return np.clip(o, 0, 1)
def lids(H, V):
    """Distance in cm from the edge of the nearest lid (0 at the edge and between the lids; 9 far from an eye)."""
    g = np.full(len(V), 9.)
    for sd in (1, -1):
        l, r, az, el = H.eye_frame(V, sd); t, up, lo = H.lid_edges(az); deg = math.pi / 180 * EYE_R; a = np.maximum(np.maximum(el - up, lo - el), 0) * deg; b = np.maximum(np.maximum(-57 - az, az - 54), 0) * deg; m = (r < 6.5) & (l[:, 1] > -.6); g[m] = np.minimum(g[m], np.hypot(a, b)[m] + np.maximum(r[m] - 4.4, 0) * .8)
    return g
def streaks(V, F, f, seed, n=6, step=.2):
    """Noise drawn out along the way the hair lies."""
    o = np.zeros(len(V))
    for k in range(-n, n + 1): o += noise(V + F * (k * step), f, seed)
    return o / o.std()
def mask(V, H, g, F):
    """The pale mask, 0 dark .. 1 pale: one broad patch round eye and brow, the snout, the cheekbone and the jaw. Between eye and snout a dark tear line stays, the crown, the hollow of the cheek and the throat stay dark. It thins out into single pale hairs, drawn into streaks along the coat. Not the same left and right."""
    ax, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; M = np.stack([ax, y, z], 1); R = V[:, 0] > 0; k = np.where(R, 1.0, .92)
    def band(L, w): C, _ = curve(L, 140); d, s = near(M, C); return 1 - d / (np.interp(s, np.linspace(0, 1, len(w)), w) * k)
    ex, ez = ax - 7.5, z - np.where(R, .9, 1.2); eye = np.where((y > -8.5) & (g < 8.9) | (y > -5), 1 - np.sqrt((ex / np.where(ex < 0, 3.5, 5.5)) ** 2 + (ez / np.where(ez > 0, 4.7, 4.6)) ** 2) / k, -1); brow = band(H.crest, [.05, .2, 1.1, 2.2, 2.2, 1.6, .5]); jaw = band(H.jaw, [.5, 1.3, 1.7, 1.7, 1.3, .5]); cheek = band(H.cheek, [.4, 1.2, 1.7, 1.6, .6])
    snout = np.where(y > 0, 1 - np.abs(ax + .12 * noise(V, .6, 77)) / (np.interp(z, [-16.3, -14.6, -12, -9.8, -7, -3, 1, 5, 7.5, 9.5, 11.6], [.05, .55, .85, 1.3, 1.95, 2.3, 2.05, 1.80, 1.45, .9, .1]) * k), -1)
    m = np.maximum.reduce([eye * 1.15, brow, snout, jaw * .9, cheek]); n = .30 * streaks(V, F, 1.1, 61) + .15 * streaks(V, F, 3.2, 67, 5, .1) + .34 * fbm(V, .34, 71, 4); p = smooth(-.30, .62, m + n * smooth(1.0, .1, m) - .05); core = 1 - .30 * smooth(-.1, .7, fbm(V, .5, 79, 4)) - .22 * smooth(.9, 1.9, noise(V, 1.9, 83) / .35)          # the pale is never one flat tone
    return p * core * smooth(.06, .34, g)
def near_ear(V, H):
    """1 on the thin skin of the ear roots, 0 on the skull."""
    o = np.zeros(len(V))
    for h in H.halo: d, r = h.field(V); o = np.maximum(o, smooth(.55, .25, d) * smooth(3.0, 4.6, r) * (H.form(V) > .25))
    return o
def head(V, N, H):
    """V in the head's own frame."""
    import coat; ax = np.abs(V[:, 0]); y, z = V[:, 1], V[:, 2]; M = np.stack([ax, y, z], 1); e1, e2 = fbm(V, .55, 3, 3), fbm(V, 2.2, 8, 2); g = lids(H, V); F = coat.flow_head(V + EYES, N); F = unit(F - (F * N).sum(1, keepdims=True) * N)
    tip = np.linalg.norm((V - A(0, 10.6, -15.6)) / A(1, 1, 1.15), axis=1); muz = smooth(8.6, 4.4, tip + 1.3 * e1 + .5 * e2); half = np.interp(z, [-9, -4, 2, 7, 10.5], [1.45, 1.5, 1.55, 1.4, .4]); strip = smooth(half + .6, half - .1, ax + .35 * e1 + .22 * e2) * smooth(11, 8.0, z + .9 * e1) * smooth(-.1, .3, N[:, 1]) * (y > 0)
    rim = smooth(1.15, .40, g + .22 * e2); rr = np.hypot(ax - HUB[0], z - HUB[2]); ear = smooth(4.4, 2.6, rr + .5 * e2); scar = np.zeros(len(V))
    for L, w in H.scars: d, s = near(V, curve(L, 60)[0]); scar = np.maximum(scar, smooth(w * 1.8, w * .7, d + .11 * e2 + .10 * noise(V, 1.3, 87)) * smooth(0, .22, s) * smooth(1, .75, s))
    crease = np.zeros(len(V))
    for L in H.fine + [q[0] for q in H.lidf] + [q[0] for q in H.folds]: crease = np.maximum(crease, np.exp(-(near(M, curve(L, 60)[0])[0] / .13) ** 2))
    bare = np.maximum.reduce([muz, strip, rim, ear, scar]); zm = np.interp(ax, *MOUTH); lip = smooth(.42, .10, np.abs(z - zm)) * smooth(7.2, 8.6, y); nose = smooth(.42, .12, near(M, curve(H.nos * A(1, 1, 1), 40)[0])[0]); split = smooth(.36, .08, near(M, curve(H.split, 40)[0])[0])
    wet = np.clip(np.maximum(smooth(.20, .04, g), np.maximum(.55 * lip, np.maximum(.75 * nose, .35 * split))), 0, 1); red = np.clip(np.maximum(.62 * smooth(.55, .06, g), np.maximum(.45 * lip, np.maximum(.35 * nose, .55 * ear))), 0, 1); under = smooth(.05, -.55, N[:, 2]) * smooth(-9.5, -12.5, z) * smooth(12.5, 9.5, y); chin = np.exp(-((z + 17.0) / 1.5) ** 2) * smooth(7.0, 9.0, y); pale = np.maximum(mask(V, H, g, F) * smooth(4.2, 8.8, tip + 1.3 * e1 + .4 * e2) * (1 - .8 * chin) * (1 - .92 * under), .6 * scar)          # the underside of the jaw and the throat stay dark: the sun finds them from behind
    L, _ = curve(H.ridge + A(1.30, 0, -.2) * A(1, 0, 1), 200); cav = hollow(H.field, V, N, ((.10, .40), (.32, .40), (1.0, .35))); patch = fbm(V, .38, 91, 4); dust = np.clip(smooth(.0, .8, N[:, 2]) * smooth(-.35, .8, patch + .5 * e2) * .55 + .55 * cav * smooth(-.3, .3, patch), 0, 1) * (1 - wet) * smooth(4.0, 8.5, tip + e1); worn = np.clip(smooth(.05, .5, fbm(V, .8, 95, 3)) * (.7 * strip + .4 * smooth(.5, -.1, near(M, curve(H.crest, 90)[0])[0] - .4)), 0, 1)
    th = np.arctan2(z - HUB[2], ax - HUB[0]); C_ = np.stack([np.cos(th) * 3, np.sin(th) * 3, 4. * np.sign(V[:, 0])], 1); rag = np.where((form_ear := near_ear(V, H)) > .5, (5.7 + 1.5 * noise(C_, .55, 107) + .9 * noise(C_, 2.1, 109) + .5 * noise(C_, 6., 111) - rr) / 1.6 + .5, 1.)
    return dict(skin=np.stack([1 - bare, wet, cav], 1), mark=np.stack([pale, red, muz], 1), life=np.stack([dust, scar, worn], 1)), dict(lid=g, rag=rag, tip=tip, ear=rr, crease=crease, deep=np.maximum(smooth(-10.5, -14.5, z) * smooth(9.0, 6.0, y), under))
def body(V, N, B):
    R = V.copy(); R[:, 0] = np.abs(R[:, 0]); q = to_hand(R); n_ = N * np.where(V[:, :1] < 0, A(-1, 1, 1), A(1, 1, 1)); from body import R_H; up = n_ @ R_H[1]; arm = (np.abs(q[:, 0]) < 17) & (np.abs(q[:, 1]) < 15) & (q[:, 2] > -62); e1 = fbm(V, .45, 13, 3); bare = np.where(arm, np.maximum(smooth(13.0, 17.0, q[:, 2] + 1.2 * e1), smooth(.25, -.45, up) * smooth(-9, -2, q[:, 2] + 2 * e1)), 0); bare = np.maximum(bare, smooth(12, 5, V[:, 2] + 2 * e1))
    cav = hollow(B.field, V, N, ((.25, .4), (.8, .4), (2.2, .35))); fold = hollow(B.field, V, N, ((1.6, .5), (4.5, .65))); patch = fbm(V, .30, 93, 5); dust = np.clip((.08 + .26 * smooth(-.1, .9, N[:, 2])) * smooth(-.7, .9, patch) + .35 * cav * smooth(-.5, .5, patch), 0, 1) * smooth(255, 225, V[:, 2])
    # fields of the coat: ash along the collar, the caps of the shoulders and the flanks, a dark breast, darkest in folds and at the throat. tone .2 = charcoal, below darker, above paler
    import coat; F = coat.flow_body(V, N); F = unit(F - (F * N).sum(1, keepdims=True) * N); ax, z = np.abs(V[:, 0]), V[:, 2]; s1, s2 = streaks(V, F, .42, 101, 6, .7), streaks(V, F, 1.3, 103, 5, .3); coll = np.exp(-((z - 219 + .12 * ax) / 6.5) ** 2) * (ax < 19); shou = smooth(11, 19, ax) * smooth(42, 25, ax) * smooth(190, 206, z); flank = smooth(6.5, 12, ax) * smooth(22, 16, ax) * smooth(100, 130, z) * smooth(204, 186, z); breast = np.exp(-(ax / 5.5) ** 2) * smooth(148, 170, z) * smooth(214, 202, z); s, ang = coat.arm_place(V); arm = smooth(20, 27, ax) * (z > 150); front = coat.round_arm(ang, -82, 62) * arm; sunny = coat.round_arm(ang, 168, 58) * arm; belly = smooth(9, 3, ax) * smooth(88, 108, z) * smooth(160, 142, z)
    tone = .19 + .50 * smooth(-.05, 1.0, .62 * coll + .50 * shou + .58 * flank + .40 * belly + .40 * front - .45 * sunny - .30 * breast + .24 * s1 + .13 * s2 + .30 * fbm(V, .07, 105, 3)); tone = tone * (1 - .8 * np.clip(fold * 1.5 - .15, 0, 1)) * (1 - .22 * breast) * (1 - .70 * smooth(234, 246, z) * smooth(-.2, .3, N[:, 1])); long = np.clip(np.maximum.reduce([coll, .85 * shou, .55 * flank, .4 * belly]), 0, 1)
    return dict(skin=np.stack([1 - bare, 0 * bare, cav], 1), mark=np.stack([.6 * np.clip(tone / .8 - .25, 0, 1) * (1 - bare), .25 * bare, bare], 1), life=np.stack([dust, 0 * bare, 0 * bare], 1)), dict(tone=tone, long=long)
