"""City: the crossroads under the ledge, its two halves that fold down like a hatch, and everything that stands on it. The road pattern is painted by rules into two small data
pictures (worn, slush, snow depth / paint, stones, prints); the mesh and the material read the same pictures, so tracks, snow and rails stay together when the road turns."""
from parts.city_house import *
from parts import city_mat as cm
import timeline as tl
X0, X1, Y0, Y1 = -48.0, 48.0, -38.0, 10.0; ZR = 92.0; HX, HY0, HY1 = 11.0, -33.0, -11.0; HMAX = .5; KERB = .15
R_ = {}

# ------------------------------------------------------------------ painting
def line(p0, p1): return ('l', np.array(p0, float), np.array(p1, float))
def arc(c, r, a0, a1): return ('a', np.array(c, float), r, math.radians(a0), math.radians(a1))
def lateral(seg, X, Y):
    """distance sideways from the middle of the lane, distance along it, inside or not"""
    if seg[0] == 'l': a, b = seg[1], seg[2]; L = np.linalg.norm(b - a); u = (b - a) / L; s = (X - a[0]) * u[0] + (Y - a[1]) * u[1]; return (X - a[0]) * -u[1] + (Y - a[1]) * u[0], s, (s >= -.1) & (s <= L + .1)
    _, c, r, a0, a1 = seg; th = np.arctan2(Y - c[1], X - c[0]); lo, hi = min(a0, a1), max(a0, a1); m = (th - lo) % (2 * math.pi); s = m * r; w = 1 if a1 > a0 else -1; return (r - np.hypot(X - c[0], Y - c[1])) * w, s if w > 0 else (hi - lo) * r - s, m <= hi - lo + .005
def length(sg): return np.linalg.norm(sg[2] - sg[1]) if sg[0] == 'l' else abs(sg[4] - sg[3]) * sg[2]
E, W_, N_, S_ = -27.6, -16.2, 5.0, -5.0       # lanes: eastward, westward (y), northward, southward (x)
def routes():
    """(pieces, number of cars, how much they wander, strength)"""
    big, sml = 13.0, 6.6; f = 300.0
    return [([line((-48, E), (48, E))], 11, .20, 1.0), ([line((48, W_), (-48, W_))], 10, .22, 1.0), ([line((-48, -30.5), (48, -30.9))], 3, .30, .55), ([line((48, -13.2), (13.0, -13.3))], 2, .30, .5),
            ([line((-48, E), (N_ - big, E)), arc((N_ - big, E + big), big, -90, 0), line((N_, E + big), (N_, f))], 5, .34, .8), ([line((48, W_), (N_ + sml, W_)), arc((N_ + sml, W_ + sml), sml, -90, -180), line((N_, W_ + sml), (N_, f))], 5, .26, .9),
            ([line((S_, f), (S_, W_ + sml)), arc((S_ - sml, W_ + sml), sml, 0, -90), line((S_ - sml, W_), (-48, W_))], 5, .26, .9), ([line((S_, f), (S_, E + big)), arc((S_ + big, E + big), big, 180, 270), line((S_ + big, E), (48, E))], 5, .34, .8),
            ([line((N_ + .4, -8), (N_ + .2, f))], 7, .24, .9), ([line((S_ - .2, f), (S_ - .4, -8))], 7, .24, .9),
            ([line((-16, -12.6), (6.5, -31.0)), line((6.5, -31.0), (22, -31.3))], 1, .1, .55), ([arc((-1.5, -21.5), 7.2, 20, 250)], 1, .1, .42)]
def rails():
    """centre lines of the tram tracks"""
    r1, r2, yc = 16.0, 19.4, -4.3
    return [[line((-60, -20.3), (60, -20.3))], [line((-60, -23.7), (60, -23.7))], [line((1.7, yc), (1.7, 300))], [line((-1.7, yc), (-1.7, 300))], [arc((17.7, yc), r1, 180, 270)], [arc((-17.7, yc), r1, 0, -90)], [arc((-17.7, yc), r2, 0, -90)], [arc((17.7, yc), r2, 180, 270)]]
HOLES = [(2.75, -25.35, .36), (-6.6, -29.4, .33), (-14.6, -18.4, .36), (8.2, -14.4, .33), (19.0, -29.2, .36)]
CONE = (3.5, -26.05)

def painted(*a):
    """paint, but only once for every version of the rules"""
    import hashlib; src = open(__file__, encoding='utf8').read(); src = src[src.index('# ------------------------------------------------------------------ painting'):src.index('\ndef picture(')]; d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'city', 'cache'); os.makedirs(d, exist_ok=True); f = os.path.join(d, f'{a[-1]}_{hashlib.md5((src + str(a)).encode()).hexdigest()[:10]}.npz')
    if not os.path.exists(f): A, B = paint(*a); t = f'{f[:-4]}_{os.getpid()}.npz'; np.savez(t, A=np.round(A * 65535).astype(np.uint16), B=np.round(np.clip(B, 0, 1) * 255).astype(np.uint8)); os.replace(t, f)
    z = np.load(f); return z['A'].astype(np.float32) / 65535, z['B'].astype(np.float32) / 255
def soft_(X, Y, sx, sy, seed, n, ox=0.0, q=6):
    """slow noise, worked out on every sixth point and filled in between"""
    h, w = X.shape; i = np.append(np.arange(0, w - 1, q), w - 1); j = np.append(np.arange(0, h - 1, q), h - 1); S = fbm(X[np.ix_(j, i)] * sx + ox, Y[np.ix_(j, i)] * sy, seed, n).astype(np.float32); a = np.arange(w); k = np.minimum(a // q, len(i) - 2); f = ((a - i[k]) / (i[k + 1] - i[k])).astype(np.float32); S = S[:, k] * (1 - f) + S[:, k + 1] * f; a = np.arange(h); k = np.minimum(a // q, len(j) - 2); f = ((a - j[k]) / (j[k + 1] - j[k])).astype(np.float32)[:, None]; return S[k] * (1 - f) + S[k + 1] * f
def paint(x0, x1, y0, y1, W, Hh, key):
    x = (np.arange(W, dtype=np.float32) + .5) / W * (x1 - x0) + x0; y = (np.arange(Hh, dtype=np.float32) + .5) / Hh * (y1 - y0) + y0; X, Y = np.meshgrid(x, y); r = rng('road', 'cross')      # the same tracks in both pictures, or they jump where the crossing meets the avenue
    wa = (soft_(X, Y, .10, .10, 71, 2) - .5) * .9; wb = (soft_(X, Y, .10, .10, 72, 2, 9.0) - .5) * .9; Xw, Yw = X + wa, Y + wb; wear = np.zeros_like(X); used = np.zeros_like(X); rut = np.zeros_like(X)
    for segs, n, wan, st in routes():
        off = r.normal(size=n) * wan; ph = r.uniform(0, 9, n); fq = r.uniform(.05, .11, n); ap = r.uniform(.3, 1.0, n) * st; s0 = 0.0; tot = sum(length(q) for q in segs)
        for sg in segs:
            d, s, ins = lateral(sg, Xw, Yw); s = s + s0; s0 += length(sg); ins &= np.abs(d) < 2.6
            if not ins.any(): continue
            iy, ix = np.nonzero(ins); d, s = d[ins], s[ins]; w = np.zeros_like(d)
            for k in range(n): t = np.abs(np.abs(d - off[k] - .12 * np.sin(s * fq[k] * 6.28 / 2 + ph[k])) - .74); w += ap[k] * np.clip((.135 - t) / .045 + .5, 0, 1)
            w *= np.clip(np.minimum(s, tot - s) / 2.5, 0, 1); wear[iy, ix] = np.maximum(wear[iy, ix], 0) + w * .75; used[iy, ix] += np.exp(-(d / 1.15) ** 4) * st * min(1, n / 5)
    rail = np.zeros_like(X); strip = np.zeros_like(X)
    for (sg,) in rails(): d, s, ins = lateral(sg, X, Y); a = np.abs(np.abs(d) - .7175); rail = np.maximum(rail, ins * np.clip(1.25 - a / .13, 0, 1)); strip = np.maximum(strip, ins * sm((1.35 - np.abs(d)) / .25))
    bare = 1 - np.exp(-wear * 1.15); bare = np.maximum(bare, rail * .95)
    # where the snow was never touched, where people walk, where the plough left its ridge
    side = ((Y < HY0) | ((Y > HY1) & (np.abs(X) > HX))).astype(np.float32); lum = soft_(X, Y, 1.1, 1.1, 73, 3, q=3); soft = soft_(X, Y, .35, .35, 74, 3); lum2 = lum * .7 + .3 * soft_(X, Y, 3.3, 2.2, 77, 2, q=2)
    h = .115 * (.7 + .6 * soft) * (1 - .62 * np.clip(used, 0, 1)) * (1 - .45 * strip)
    e1 = np.abs(Y - (HY0 + .75)); ridge = np.exp(-(e1 / .42) ** 2) * (Y > HY0) * (np.abs(X) > .0); e2 = np.abs(Y - (HY1 - .75)); ridge = np.maximum(ridge, np.exp(-(e2 / .42) ** 2) * (Y < HY1) * (np.abs(X) > 16.5)); e3 = np.abs(np.abs(X) - (HX - .7)); ridge = np.maximum(ridge, np.exp(-(e3 / .42) ** 2) * (np.abs(X) < HX) * (Y > -6)); zeb = [(12.8, 16.2, HY0, HY1), (-16.2, -12.8, HY0, HY1), (-HX, HX, -10.4, -7.0)]
    walk = np.zeros_like(X)
    for a, b, c, d in zeb: walk = np.maximum(walk, sm((X - a + .5) / .8) * sm((b + .5 - X) / .8) * sm((Y - c + .5) / .8) * sm((d + .5 - Y) / .8))
    ridge *= (1 - walk * .95); h = h + ridge * (.10 + .34 * lum); h *= 1 - .6 * walk; bare = np.maximum(bare * (1 - .8 * ridge), walk * np.clip(.42 + (lum2 - .5) * 2.2, .08, .85))
    yp = np.where(Y < HY0, Y + 34.6, np.where(np.abs(X) > 15, Y + 9.0, np.abs(X) - 13.0)); tread = side * np.exp(-(yp / .95) ** 4); h = np.where(side > 0, .10 * (.7 + .6 * soft) * (1 - .60 * tread), h); bare = np.where(side > 0, tread * np.clip((lum2 - .47) * 2.6, 0, .42), bare)
    # foot prints: single walkers that leave the beaten path
    foot = np.zeros_like(X); px = W / (x1 - x0); py = Hh / (y1 - y0)
    if key == 'cross':
        W_k = [((-9, -34.5), (-4.0, -7.5)), ((12, -34), (3.6, -26.6)), ((3.4, -26.7), (9.5, -34)), ((-20, -33.6), (-17.5, -9)), ((24, -8.5), (20, -33.5)), ((-36, -34), (-29, -9)), ((8, -8), (13.5, -33.6)), ((-2.5, -8), (-10.2, -21)), ((-10.2, -21), (-13.5, -33.5)), ((34, -34), (38, -9))]
        for a, b in W_k:
            a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); u = (b - a) / L; n = int(L / .68); wob = r.uniform(0, 6)
            for k in range(n):
                s = k * .68; sd = (.11 if k % 2 else -.11) + .5 * math.sin(s * .25 + wob) + r.normal() * .02; c = a + u * s + np.array([-u[1], u[0]]) * sd; i, j = int((c[0] - x0) * px), int((c[1] - y0) * py); q = int(.32 * px) + 1
                if i < q or j < q or i > W - q - 1 or j > Hh - q - 1: continue
                xx, yy = X[j - q:j + q, i - q:i + q] - c[0], Y[j - q:j + q, i - q:i + q] - c[1]; al, ac = xx * u[0] + yy * u[1], -xx * u[1] + yy * u[0]; f = np.clip(1.6 - np.hypot(al / .155, ac / .062), 0, 1); foot[j - q:j + q, i - q:i + q] = np.maximum(foot[j - q:j + q, i - q:i + q], f)
        n = 5200; fx = r.uniform(x0, x1, n); ow = r.random(n) < .55; fy = np.where(ow, -34.6 + r.normal(size=n) * .62, -9.0 + r.normal(size=n) * .5); g = r.uniform(0, 6.28, n) * .12 + np.where(r.random(n) < .5, 0, math.pi)
        for k in range(n):
            i, j = int((fx[k] - x0) * px), int((fy[k] - y0) * py); q = int(.24 * px) + 1
            if i < q or j < q or i > W - q - 1 or j > Hh - q - 1 or (fy[k] > -20 and abs(fx[k]) < HX): continue
            u = (math.cos(g[k]), math.sin(g[k])); xx, yy = X[j - q:j + q, i - q:i + q] - fx[k], Y[j - q:j + q, i - q:i + q] - fy[k]; f = np.clip(1.6 - np.hypot((xx * u[0] + yy * u[1]) / .15, (-xx * u[1] + yy * u[0]) / .06), 0, 1) * .8; foot[j - q:j + q, i - q:i + q] = np.maximum(foot[j - q:j + q, i - q:i + q], f)
    h = h * (1 - .72 * foot) * (1 - .93 * np.clip(bare * 1.25, 0, 1)); 
    for a, b, q in HOLES: d = np.hypot(X - a, Y - b); dd = d + (lum - .5) * .35; m = np.clip((q + .24 - dd) / .16, 0, 1); bare = np.maximum(bare, m); h *= 1 - np.clip((q + .22 - dd) / .2, 0, 1)
    d = np.hypot(X - CONE[0], Y - CONE[1]); h = np.maximum(h * np.clip(d / .4, .15, 1), .15 * np.exp(-((d - .50) / .15) ** 2) * (.5 + lum)); bare *= np.clip((d - .5) / .5, 0, 1)
    pt = np.zeros_like(X)
    for a, b, c, d in zeb[:2]: pt = np.maximum(pt, (X > a + .2) * (X < b - .2) * (((Y - c) % 1.0) < .5))
    a, b, c, d = zeb[2]; pt = np.maximum(pt, (Y > c + .2) * (Y < d - .2) * (((X - a) % 1.0) < .5) * (np.abs(X) < HX - .6))
    dash = ((X % 6.0) < 3.0) * (np.abs(X) > 18); pt = np.maximum(pt, np.maximum((np.abs(Y + 29.25) < .06) * dash, (np.abs(Y + 14.8) < .06) * dash)); pt = np.maximum(pt, (np.abs(np.abs(X) - 17.4) < .2) * (((X > 0) & (Y > -18.5)) | ((X < 0) & (Y < -25.5))) * (Y < HY1 - .4) * (Y > HY0 + .4) * (side == 0)); pt = pt * (1 - side)
    slush = np.clip(used * .75 + .35 * strip + walk * .55 + tread * .55, 0, 1) * (.55 + .6 * soft_(X, Y, .6, .6, 75, 3)); stones = np.maximum(strip, side * .5)
    A = np.stack([bare, slush, np.clip(h / HMAX, 0, 1)], -1); B = np.stack([pt.astype(np.float32), stones, foot], -1); return A.astype(np.float32), B.astype(np.float32)
def picture(name, A):
    h, w = A.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=False); im.colorspace_settings.name = 'Non-Color'; q = np.ones((h, w, 4), np.float32); q[..., :3] = np.clip(A, 0, 1); im.pixels.foreach_set(q.ravel()); im.update(); im.pack(); return im
def look(A, win, x, y, k):
    """read a channel of a painted field at places (x, y)"""
    x0, x1, y0, y1 = win; h, w = A.shape[:2]; u = np.clip((np.asarray(x, float) - x0) / (x1 - x0) * w - .5, 0, w - 1.001); v = np.clip((np.asarray(y, float) - y0) / (y1 - y0) * h - .5, 0, h - 1.001); i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; i2, j2 = np.minimum(i + 1, w - 1), np.minimum(j + 1, h - 1); Q = A[..., k]
    return (Q[j, i] * (1 - a) + Q[j, i2] * a) * (1 - b) + (Q[j2, i] * (1 - a) + Q[j2, i2] * a) * b

# ------------------------------------------------------------------ materials
def tex(im, x, y, win):
    n = G.nt.nodes.new('ShaderNodeTexImage'); n.image = im; n.interpolation = 'Linear'; n.extension = 'EXTEND'; feed(n.inputs[0], vec((x - win[0]) * (1 / (win[1] - win[0])), (y - win[2]) * (1 / (win[3] - win[2])))); return xyz(V(n.outputs[0]))
def road(name, ia, ib, win):
    """attribute rc: where this piece of road lies when the hatch is shut"""
    with NewMat(name) as m:
        p = attr('rc'); x, y, z = xyz(p); bare, slush, dep = tex(ia, x, y, win); pt, stones, foot = tex(ib, x, y, win); n = noise(p, 1.1, 5.0, .66); f = noise(p, 7.0, 4.0, .68); g = noise(p, 38.0, 2.0, .6); nb = near(14, 46); fn = near(8, 26); big = noise(p, .16, 3.0, .6)
        b = step(bare + (n - .5) * .42 + (f - .5) * .46 - foot * .06, .36, .62); thin = step(bare + (f - .5) * .5, .12, .45)
        # snow: clean, trodden, brown slush beside the wheels
        sn_ = tint(cm.SNOW, (n - .5) * .16 + .97); dirty = mix(step(f, .35, .7), (.20, .165, .135), (.36, .325, .29)); c = mix(sat(slush * .95 + thin * .45 + (n - .5) * .35) * .86, sn_, dirty); c = tint(c, 1.0 - foot * .42); c = tint(c, step(big, .32, .68) * .20 + .86); lumps = noise(p, 2.6, 4.0, .62); c = tint(c, step(lumps, .25, .75) * .30 + .80)
        # asphalt with repairs and cracks, or worn stones between the rails
        patch = step(noise(p, .23, 1.0), .56, .565); asp = tint(mix(patch, (.030, .030, .032), (.019, .019, .021)), g * .7 * fn + (n * .5 + .55)); u, v = x * (1 / .19), y * (1 / .125); row = fl(v); uu = u + M('MODULO', row, 2.0) * .5; rr = white(fl(uu), row, 3.0)[0]; jt = mx(step(ab(fr_(uu) - .5), .40, .47), step(ab(fr_(v) - .5), .36, .46)); sett = tint((.052, .049, .046), rr * .9 + .5); sett = mix(jt * .75 * nb, sett, (.075, .075, .08)); stn = (stones > .72); asp = mix(stn, asp, sett); su, sv = x * (1 / .62), y * (1 / .62); sj = mx(step(ab(fr_(su) - .5), .465, .49), step(ab(fr_(sv) - .5), .465, .49)); slab = tint((.105, .102, .098), white(fl(su), fl(sv), 5.0)[0] * .5 + .72 - sj * .45); asp = mix((stones > .3) * (stones < .7), asp, slab)
        asp = mix(pt * step(f + n * .5, .50, .72) * .92, asp, (.43, .42, .39)); c = mix(b, c, asp); c = mix(pt * (1.0 - b) * thin * .35, c, (.74, .73, .70)); wet = step(n * .6 + big * .4, .36, .60); r_ = mix_(b, .90, mix_(wet, .46, .13))
        tread_ = sn((x + y * .35) * 74.0) * sn((y - x * .35) * 60.0) * sat(slush * 1.4) * (1.0 - b) * nb; hgt = dep * HMAX * (1.0 - b) * .8 + lumps * .075 * (1.0 - b) + tread_ * .008 + (f - .5) * .034 * (1.0 - b * .75) * nb + (n - .5) * .05 * (1.0 - b) + (g - .5) * .006 * fn + b * stn * (1.0 - jt) * .006 * nb - foot * .03
        m.out(surf(c, r_, 0, tint(VM('MULTIPLY', c, cm.AMBER), .012), bump(hgt, 1.0, .9), mix_(b, .22, .55)))
    return m.m
def mix_(f, a, b): return f * (b - a if not isinstance(b, V) else (b - a)) + a
def layers():
    """the cut through the road: asphalt, stones, gravel, concrete, steel at the bottom"""
    with NewMat('c_cut') as m:
        p = attr('rc'); x, y, z = xyz(p); n = noise(p, 2.2, 4.0, .65); d = (92.0 - z) + (n - .5) * .10; c = ramp(d * (1 / 1.25), [(0, (.020, .020, .022)), (.13, (.060, .055, .050)), (.28, (.115, .090, .062)), (.46, (.125, .120, .112)), (.84, (.030, .026, .024))], 'CONSTANT'); f = noise(p, 9.0, 4.0, .7); m.out(surf(tint(c, f * 1.1 + .4), .82, 0, None, bump(f, .06, .9), .3))
    return m.m
def mats():
    M_ = {}; M_['cut'] = layers(); M_['kerb'] = cm.plain('c_kerb', (.16, .155, .15), .8, 0, .5, 4.0); M_['rail'] = cm.plain('c_rail', (.42, .42, .43), .24, 1.0, .25, 2.0); M_['iron'] = cm.plain('c_iron', (.05, .048, .046), .42, .7, .5, 8.0); M_['rubber'] = cm.plain('c_rubber', (.016, .016, .017), .7, 0, .4, 9.0)
    with NewMat('c_cone') as m:
        p = nd('ShaderNodeTexCoord', 'Object'); x, y, z = xyz(p); w = step(z, .30, .305) * (1.0 - step(z, .42, .425)) + step(z, .50, .505) * (1.0 - step(z, .58, .585)); n = noise(p, 9.0, 4.0, .65); c = tint(mix(w, (.74, .115, .022), (.68, .67, .63)), n * .4 + .80); c = mix(step(n + (.35 - z) * .6, .62, .8) * .6, c, (.09, .07, .055)); m.out(surf(c, .48, 0, None, None, .45))
    M_['cone'] = m.m
    with NewMat('c_carpaint') as m: r = nd('ShaderNodeObjectInfo', 'Random'); p = nd('ShaderNodeTexCoord', 'Object'); c = ramp(r, [(0, (.020, .022, .026)), (.25, (.105, .018, .014)), (.42, (.16, .16, .165)), (.6, (.018, .032, .055)), (.8, (.020, .040, .028))], 'CONSTANT'); d = step(noise(p, 2.0, 4.0, .7) + (.55 - xyz(p)[2]) * .7, .45, .8); m.out(surf(mix(d * .7, c, (.17, .15, .13)), mix_(d, .22, .7), 0, None, None, .5))
    M_['paint'] = m.m; M_['cglass'] = cm.plain('c_carglass', (.006, .008, .010), .10, 0, .3); return M_

# ------------------------------------------------------------------ meshes
def patch_(name, X, Y, Z, c, mat, loc=(0, 0, 0)):
    """a grid of road; X, Y as in the closed state"""
    P = np.stack([X, Y, Z], -1).astype(np.float32); n, m = X.shape; i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); k = i * m + j; F = np.stack([k, k + m, k + m + 1, k + 1], -1).reshape(-1, 4); q = P.reshape(-1, 3)
    a, b, d = q[F[0]][:3]; F = F if np.cross(b - a, d - a)[2] > 0 else F[:, ::-1]; me = mesh(name, q - np.array(loc, np.float32), F, True); at = me.attributes.new('rc', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', q.ravel()); return add(name, me, c, loc, mat=mat)
def solid(name, V_, F, c, mat, loc=(0, 0, 0), smooth=False):
    V_ = np.asarray(V_, np.float32).reshape(-1, 3); me = mesh(name, V_ - np.array(loc, np.float32), F, smooth); at = me.attributes.new('rc', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', V_.ravel()); return add(name, me, c, loc, mat=mat)
def bars(A):
    """boxes from rows of (x0, x1, y0, y1, z0, z1)"""
    A = np.asarray(A, float).reshape(-1, 6); ix = np.array([(i >> 2 & 1, i >> 1 & 1, i & 1) for i in range(8)]); P = np.stack([A[:, [0, 1]][:, ix[:, 0]], A[:, [2, 3]][:, ix[:, 1]], A[:, [4, 5]][:, ix[:, 2]]], -1); f = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)]); return P.reshape(-1, 3), (np.arange(len(A))[:, None, None] * 8 + f).reshape(-1, 4)
def sweep(name, path, prof, c, mat, loc=(0, 0, 0)):
    """prof [(side, up)] along a level path [(x, y)]"""
    p = np.asarray(path, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; s = np.stack([-t[:, 1], t[:, 0]], -1); q = np.asarray(prof, float); P = np.concatenate([p[:, None] + s[:, None] * q[None, :, :1], np.repeat(q[None, :, 1:], len(p), 0)], -1); n, m = P.shape[:2]; i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); k = i * m + j; return solid(name, P, np.stack([k, k + 1, k + m + 1, k + m], -1).reshape(-1, 4), c, mat, loc)
KP = [(0, -.3), (0, KERB + .02), (.03, KERB + .045), (.27, KERB + .05), (.30, -.1)]
ZH = ZR - 1.2; OC = HX * math.tan(math.pi / 8)      # height of the hinges; half the length of one side of the opening
def xmax(y): return np.minimum(HX, HX + OC - np.abs(np.asarray(y) + 22))
def within(x, y): return (np.abs(x) < HX) & (np.abs(y + 22) < HX) & (np.abs(x) + np.abs(y + 22) < HX + OC)
def tooth(y): return .34 * np.where(((np.asarray(y) - HY0) / 2.2 + .25) % 1.0 < .5, 1.0, -1.0)
def front_y(x): d = np.clip(np.abs(x) - HX, 0, 3.0); return HY1 + 3.0 - np.sqrt(np.maximum(9.0 - (3.0 - d) ** 2, 0))
def along(sg, step_=.06):
    if sg[0] == 'l': n = int(np.linalg.norm(sg[2] - sg[1]) / step_) + 1; return sg[1] + (sg[2] - sg[1]) * np.linspace(0, 1, n)[:, None]
    a = np.linspace(sg[3], sg[4], int(abs(sg[4] - sg[3]) * sg[2] / step_) + 1); return sg[1] + sg[2] * np.stack([np.cos(a), np.sin(a)], -1)

def build_road(c, seg, hm):
    R_.clear(); R_['mats'] = hm; t0 = time.time(); win = (X0, X1, Y0, Y1); A, B = painted(*win, 3072, 1536, 'cross'); m = road('c_road', picture('road_a', A), picture('road_b', B), win); M_ = mats(); win2 = (-15.0, 15.0, 10.0, 300.0); A2, B2 = painted(*win2, 512, 4096, 'avenue'); m2 = road('c_avenue', picture('avenue_a', A2), picture('avenue_b', B2), win2); print(f'[city] road painted in {time.time() - t0:.1f} s'); hz = lambda x, y: ZR + look(A, win, x, y, 2) * HMAX
    g = lambda a, b, s: np.linspace(a, b, int(round((b - a) / s)) + 1)
    # fixed road: left and right arm, mouth of the avenue, the avenue
    for a, b in ((X0, -HX), (HX, X1)): X, Y = np.meshgrid(g(a, b, .14), g(HY0, HY1, .14), indexing='ij'); patch_('arm', X, Y, hz(X, Y), c, m)
    X, Y = np.meshgrid(g(-14.5, 14.5, .14), g(HY1, Y1, .14), indexing='ij'); patch_('mouth', X, Y, hz(X, Y), c, m); X, Y = np.meshgrid(g(-15, 15, .3), g(Y1, 300, .6), indexing='ij'); patch_('avenue', X, Y, ZR + .02 + look(A2, win2, X, Y, 2) * HMAX, c, m2)
    # pavements with kerb stones, rounded at the two corners
    X, Y = np.meshgrid(g(X0, X1, .14), g(FACADE_Y - .3, HY0 - .28, .14), indexing='ij'); patch_('pave', X, Y, hz(X, Y) + KERB, c, m)
    for s in (-1, 1):
        u, v = np.meshgrid(np.concatenate([g(HX + .02, HX + 3, .06), g(HX + 3.1, X1, .14)]), np.linspace(0, 1, 30), indexing='ij'); fy = front_y(u) + .26; Y = fy + (-6.9 - fy) * v; patch_('pave', s * u, Y, hz(s * u, Y) + KERB, c, m); X, Y = np.meshgrid(g(HX + .26, 15.05, .12), g(-7, Y1, .14), indexing='ij'); patch_('pave', s * X, Y, hz(s * X, Y) + KERB, c, m); X, Y = np.meshgrid(g(HX + .26, 15.05, .3), g(Y1, 300, .6), indexing='ij'); patch_('pave', s * X, Y, ZR + KERB + .02 + look(A2, win2, s * X, Y, 2) * HMAX, c, m2)
        q = np.linspace(0, math.pi / 2, 14); pth = np.concatenate([[(X1, HY1)], np.stack([HX + 3 - 3 * np.sin(q), HY1 + 3 - 3 * np.cos(q)], -1), [(HX, 0.0), (HX, 300)]]); pth[:, 0] *= s; k = s; sweep('kerb', pth, [(a_ * -k, b_ + ZR) for a_, b_ in KP], c, M_['kerb'])
    sweep('kerb', [(X0, HY0 - .001), (X1, HY0 - .001)], [(-a_, b_ + ZR) for a_, b_ in KP], c, M_['kerb'])
    # four corners of the crossing that stay: the opening has eight sides, like the shaft below it
    for sx in (-1, 1):
        for sy in (-1, 1): u, v = np.meshgrid(np.linspace(0, 1, 48), np.linspace(0, 1, 48), indexing='ij'); x = OC + (HX - OC) * u; d = (HX + OC - x) + (HX - (HX + OC - x)) * v; X, Y = sx * x, -22 + sy * d; patch_('corner', X, Y, hz(X, Y), c, m)
    # the two leaves. They hang on hinges at the bottom edge of the slab, so that the road surface ends up 1.2 m inside the shaft wall
    leaf = {}
    for s in (-1, 1):
        piv = (s * HX, -22.0, ZH); em = bpy.data.objects.new(f'leaf{s}', None); c.objects.link(em); em.rotation_mode = 'QUATERNION'; em.location = piv; leaf[s] = em; R_.setdefault('leaf', []).append((em, s)); dyn(em)
        jump = [y for k in range(-1, 24) for y in (HY0 + 2.2 * (k * .5 + .25) - 2.2 * .5,) if HY0 < y < HY1]; ys = np.unique(np.concatenate([g(HY0, HY1, .11)] + [[y - .002, y + .002] for y in jump] + [[-22 - OC, -22 + OC]])); U, Y = np.meshgrid(np.concatenate([[0, .004, .010], np.linspace(.02, 1, 100)]), ys, indexing='ij'); e = tooth(Y) + s * .003; X = e + (s * xmax(Y) - e) * U; Z = hz(X, Y); Z[0] = np.minimum(Z[0], ZR + .01); Z[1] = ZR + (Z[1] - ZR) * .75
        top = patch_(f'leafroad{s}', X, Y, Z, c, m, piv); e0 = tooth(ys) + s * .003; rim = np.concatenate([np.stack([e0, ys], -1), np.stack([s * xmax(ys), ys], -1)[::-1]]); n = len(rim); zt = np.concatenate([Z[0], Z[-1][::-1]]); V_ = np.concatenate([np.column_stack([rim, zt]), np.column_stack([rim, 0 * zt + ZH])]); i = np.arange(n); j = (i + 1) % n; cut = solid(f'leafcut{s}', V_, np.stack([i, j, j + n, i + n], -1), c, M_['cut'], piv)
        q = len(ys); i = np.arange(q - 1); under = solid(f'leafunder{s}', np.concatenate([np.column_stack([e0, ys, 0 * ys + ZH]), np.column_stack([s * xmax(ys), ys, 0 * ys + ZH])]), np.stack([i, i + 1, i + q + 1, i + q], -1), c, M_['cut'], piv); yb = np.linspace(HY0 + 1.4, HY1 - 1.4, 8); P, F = bars([(min(s * .5, s * (float(xmax(y)) - .4)), max(s * .5, s * (float(xmax(y)) - .4)), y - .16, y + .16, ZH - .40, ZH) for y in yb] + [(min(s * .42, s * .9), max(s * .42, s * .9), HY0 + .6, HY1 - .6, ZH - .45, ZH)]); rib = solid(f'leafribs{s}', P, F, c, M_['iron'], piv)
        P, F = bars([(s * HX - .13, s * HX + .13, y - .55, y + .55, ZH - .13, ZH + .13) for y in np.linspace(-22 - OC + .9, -22 + OC - .9, 4)]); hin = solid(f'hinge{s}', P, F, c, M_['iron'], piv)
        for o in (top, cut, under, rib, hin): o.parent = em; o.location = (0, 0, 0)
    # the steel frame the leaves lie on, under the snow until they open
    an = np.arange(9) * math.pi / 4 + math.pi / 8; rc_ = lambda r: np.stack([r / math.cos(math.pi / 8) * np.cos(an), -22 + r / math.cos(math.pi / 8) * np.sin(an)], -1); prof = [(11.02, ZR - .55), (11.02, ZR - .03), (10.74, ZR - .03), (10.74, ZR - .20), (10.86, ZR - .22), (10.86, ZR - .55)]; P = np.stack([np.column_stack([rc_(r), np.full(9, z)]) for r, z in prof]); i, j = np.meshgrid(np.arange(len(prof) - 1), np.arange(8), indexing='ij'); k = i * 9 + j; solid('rim', P, np.stack([k, k + 1, k + 10, k + 9], -1).reshape(-1, 4), c, M_['iron'])
    # rails, cut where the road splits
    def owner(p): ins = within(p[:, 0], p[:, 1]); return np.where(ins, np.where(p[:, 0] > tooth(p[:, 1]), 2, 1), 0)
    n = 0
    for (sg,) in rails():
        for o_ in (-.7175, .7175):
            p = along(sg); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; p = p + np.stack([-t[:, 1], t[:, 0]], -1) * o_; w = owner(p); cutp = np.nonzero(np.diff(w))[0] + 1; inn = -1 if o_ > 0 else 1
            for a, b in zip(np.concatenate([[0], cutp]), np.concatenate([cutp, [len(p)]])):
                if b - a < 3: continue
                q = p[a:b]; k = np.unique(np.concatenate([np.arange(0, len(q), 6 if sg[0] == 'a' else 40), [len(q) - 1]])); own = int(w[a]); loc = (0, 0, 0) if own == 0 else (HX if own == 2 else -HX, -22.0, ZH); ob = sweep('rail', q[k], [(-.032, ZR - .02), (-.030, ZR + .014), (.030, ZR + .014), (.032, ZR - .02)], c, M_['rail'], loc); n += 1
                if own: ob.parent = leaf[1 if own == 2 else -1]; ob.location = (0, 0, 0)
    # manhole covers
    for a, b, q in HOLES:
        mb = MB(); mb.rev([(q + .09, .002), (q + .09, .016), (q + .01, .018), (q + .005, .004), (q - .01, .004), (q - .012, .016), (q * .62, .016), (q * .60, .006), (q * .50, .006), (q * .48, .016), (0, .016)], (0, 0, 0), 'metal', 28, smooth=False); k = np.arange(16) * math.pi / 8; me = mb.mesh('hole'); [me.materials.append(M_['iron']) for _ in MATS]; own = bool(within(a, b)); ob = add('hole', me, c, (a, b, ZR))
        if own: s = 1 if a > 0 else -1; ob.parent = leaf[s]; ob.location = (a - s * HX, b + 22, ZR - ZH)
    # the cone
    mb = MB(); w_ = .19; mb.rev([(.150, .035), (.142, .05), (.030, .70), (.030, .715), (.016, .72), (.014, .66)], (0, 0, 0), 'wall', 32); q = [(-w_, -w_), (w_, -w_), (w_, w_), (-w_, w_)]; mb.put([(x, y, z) for z in (0, .035) for x, y in q], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], 'dark'); mb.rev([(.034, .70), (.050, .725), (.044, .765), (.022, .785), (0, .79)], (0, 0, 0), 'snow', 16)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): mb.rev([(.075, .0), (.06, .03), (.03, .045), (0, .05)], (sx * .125, sy * .125, .03), 'snow', 10)
    me = mb.mesh('cone'); sn_ = R_['mats']['snow']; [me.materials.append(M_['cone'] if k == 'wall' else M_['rubber'] if k == 'dark' else sn_) for k in MATS]; ob = add('cone', me, c, (CONE[0] - HX, CONE[1] + 22, ZR - ZH + .015), (math.radians(1.5), math.radians(-2), .5), 1.40); ob.parent = leaf[1]
    return M_

# ------------------------------------------------------------------ cars, tram, wires, lamps
def car(kind=0):
    """a parked car under snow: one height field with a rounded plan; flat parts carry snow with a ragged edge, steep parts are paint or glass"""
    L, W, hb, hr = [(4.5, 1.80, .80, 1.44), (4.05, 1.72, .84, 1.50), (4.9, 1.92, .98, 1.86)][kind]; mb = MB(); r = rng('car', kind); a = np.linspace(-math.pi / 2, math.pi / 2, 150); x = L / 2 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .72; v = np.sin(np.linspace(-math.pi / 2, math.pi / 2, 57)); v = np.sign(v) * np.abs(v) ** .8; X, Vv = np.meshgrid(x, v, indexing='ij'); u = X / (L / 2); wv = np.abs(Vv)
    plan = W / 2 * np.maximum(1 - np.abs(u) ** 7.0, 0) ** (1 / 4.2) * (1 - .05 * np.abs(u) ** 2); bow = .055 * wv ** 2 * np.sign(u); hood = hb * (1 - .13 * np.clip(u, 0, 1) ** 2.4 - .05 * np.clip(-u, 0, 1) ** 2) * (1 - .32 * np.clip((np.abs(u) - .90) / .10, 0, 1) ** 2) * (1 - .05 * wv ** 3)
    fr0, fr1, rr1, rr0 = [(.44, .12, -.42, -.76), (.48, .18, -.70, -.93), (.62, .38, -.86, -.95)][kind]; uc = u + .075 * wv ** 2 * (u > -.1) - .05 * wv ** 2 * (u <= -.1); cab = np.clip(np.minimum((fr0 - uc) / (fr0 - fr1), (uc - rr0) / (rr1 - rr0)), 0, 1); cab = cab ** .85; roof = hood + (hr - hood) * cab * np.clip(1.0 - np.clip((wv - .70) / .27, 0, 1) ** 1.7, 0, 1) * (1 - .05 * wv ** 2); edge = np.clip((1 - wv) / .05, 0, 1) ** .5; Z = .28 + (roof - .28) * edge; Yy = Vv * plan
    gx, gy = np.gradient(Z, x, axis=0), np.gradient(Z, axis=1) / (np.gradient(Yy, axis=1) + 1e-6); sl = np.hypot(gx, gy); rag = (fbm(X * 3.1 + 7, Yy * 3.1, 60 + kind, 3) - .5) * 1.5 + (vn(X * 11, Yy * 11, 66 + kind) - .5) * .35; flat = sm((.80 + rag - sl) / .5); T = .15 * (.70 + .6 * vn(X * 1.3, Yy * 1.3, 30 + kind)); Zs = Z + T * flat - .03; P = np.stack([X, Yy, Z], -1); n, m = X.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); k = (i * m + j).reshape(-1); F = np.stack([k, k + m, k + m + 1, k + 1], -1); q_ = lambda A: A.reshape(-1)[F].mean(1); zc, cf, wc, uf = q_(Z), q_(cab), q_(wv), q_(uc); ho = q_(hood); pil = (np.abs(wc - .80) < .035) | ((np.abs(uf + .16) < .018) & (wc > .80)); gl = (zc > ho + .05) & (cf > .10) & (zc < hr - .085) & ~pil; P_ = P.reshape(-1, 3); mb.put(P_, F[~gl], 'wall', smooth=True); mb.put(P_, F[gl], 'glass', smooth=True); on = q_(T * flat) > .012; mb.put(np.stack([X, Yy, Zs], -1).reshape(-1, 3), F[on], 'snow', smooth=True)
    for sx in (-1, 1):
        for sy in (-1, 1): cx, cy = sx * L * .315, sy * (W / 2 - .12); a = np.linspace(0, 2 * math.pi, 17); mb.grid(np.stack([np.stack([cx + r_ * np.cos(a), 0 * a + cy + d, .32 + r_ * np.sin(a)], -1) for r_, d in ((.0, sy * .10), (.20, sy * .10), (.31, sy * .11), (.32, -sy * .1))]), 'dark')
    for sy in (-1, 1): boxes(mb, Fr((L / 2 - .02, sy * W * .36 - .16, 0), (1, 0)), [(0, .32, .56, .72, -.1, .015)], 'frame'); boxes(mb, Fr((-L / 2 + .02, sy * W * .36 + .16, 0), (-1, 0)), [(0, .32, .62, .78, -.1, .015)], 'metal'); boxes(mb, Fr((L * .14, sy * (W / 2) - .02, 0), (1, 0)), [(-.10 if sy < 0 else 0, .0 if sy < 0 else .10, .88, 1.0, -.1, .06)], 'metal')
    return mb
def tram(lit=True):
    """one tram car: rounded roof with snow, a band of lit windows"""
    L, W, H_ = 14.5, 2.35, 3.15; mb = MB(); s = np.linspace(-L / 2, L / 2, 40); nose = W / 2 * (1 - .32 * np.clip((np.abs(s) - (L / 2 - 1.5)) / 1.5, 0, 1) ** 2.2); q = [(0.0, .35), (0.0, 1.32), (-.02, 1.36), (-.03, 2.34), (.01, 2.38), (.02, 2.62), (-.10, 2.85), (-.45, 3.04), (-.85, 3.12)]
    for sy in (-1, 1):
        P = np.stack([np.stack([s, sy * np.maximum(nose + o * (1 if o > -.09 else 1), .02), 0 * s + z], -1) for o, z in q]); P = P[:, ::sy]; mb.grid(P[:3], 'wall', smooth=False); mb.grid(P[4:], 'wall', smooth=True); mb.grid(P[2:5], 'frame', smooth=False)
        x = np.arange(-L / 2 + 1.5, L / 2 - 1.4, 1.28); f = Fr((-sy * L / 2 * -1 if sy > 0 else -L / 2, sy * (W / 2 - .03), 0), (0, sy)); f = Fr((L / 2 if sy > 0 else -L / 2, sy * (W / 2 - .03), 0), (0, sy)); boxes(mb, f, [(L / 2 + a - .07, L / 2 + a + .07, 1.32, 2.36, -.05, .045) for a in x], 'wall'); boxes(mb, f, [(L / 2 + a - .03, L / 2 + a + .03, 1.98, 2.02, -.05, .0) for a in x], 'wall') if 0 else None
    for e in (-1, 1):
        f = Fr((e * L / 2, -e * nose[0], 0), (e, 0)); w = 2 * nose[0]; boxes(mb, f, [(0, w, .35, 1.30, -.3, .02), (0, w, 2.36, 2.85, -.3, .02), (0, .08, 1.3, 2.36, -.3, .02), (w - .08, w, 1.3, 2.36, -.3, .02)], 'wall'); mb.put(f.p([.08, w - .08, w - .08, .08], [1.3, 1.3, 2.36, 2.36], 0), [(0, 1, 2, 3)], 'frame'); boxes(mb, f, [(w * .5 - .16, w * .5 + .16, .82, 1.04, 0, .05)], 'slate')
    X, Y = np.meshgrid(np.linspace(-L / 2 + .15, L / 2 - .15, 44), np.linspace(-1, 1, 11), indexing='ij'); hw = np.interp(X[:, 0], s, nose)[:, None] - .06; Z = 3.12 - .52 * np.abs(Y) ** 3.2 + .15 * (.7 + .6 * vn(X, Y * 1.2, 5)) * (1 - np.abs(Y) ** 6) - .05; mb.grid(np.stack([X, Y * hw, Z], -1), 'snow'); tube(mb, [(-.9, 0, 3.15), (.5, 0, 3.9), (-.4, 0, 5.05)], .035, 'metal', 5); boxes(mb, Fr((-.5, -.75, 5.03), (0, -1)), [(0, .12, 0, .05, -1.5, 0)], 'metal'); boxes(mb, Fr((-L / 2 + .6, -.9, .1), (0, -1)), [(0, L - 1.2, 0, .4, -1.8, 0)], 'dark'); return mb

def street_life(c, mats_, M_, seg):
    r = rng('street life'); pal = dict(wall=M_['paint'], glass=M_['cglass'], snow=mats_['snow'], dark=M_['rubber'], frame=cm.plain('c_carlamp', (.55, .55, .52), .2, 0, .2), metal=cm.plain('c_cartrim', (.05, .008, .006), .3, 0, .2), trim=mats_['trim'], slate=mats_['slate']); K = [car(k).obj(f'car{k}', c, pal) for k in range(3)]
    for o in K: o.hide_render = True
    def put(k, x, y, a): o = bpy.data.objects.new('car', K[k].data); c.objects.link(o); o.rotation_mode = 'QUATERNION'; o.location = (x, y, ZR + .02); o.rotation_quaternion = Quaternion((0, 0, 1), math.radians(a)); return o
    for x, k in ((-45, 0), (-39.6, 1), (-34.2, 2), (-24.4, 0), (-19.2, 1), (20.6, 1), (25.8, 0), (31.4, 0), (41.8, 2)): put(k, x + r.normal() * .2, -31.45 + r.normal() * .10, r.normal() * 1.5)
    for x, k in ((22.2, 0), (27.3, 2), (38.6, 1), (43.8, 0), (-22.5, 1), (-27.9, 0), (-33.4, 0), (-43.7, 1)): put(k, x + r.normal() * .2, -12.35 + r.normal() * .10, 180 + r.normal() * 1.5)
    for s in (-1, 1):
        for y in np.arange(3, 60, 5.5):
            if r.random() < .75: put(int(r.integers(0, 3)), s * 9.75 + r.normal() * .06, y + r.normal() * .2, 90 * s + r.normal() * 1.2)
    # a car that was turning in from the avenue, and a tram: both caught in the stopped second, lamps on
    put(0, S_ - .1, -4.2, -90); 
    for d in (-.62, .62): lamp('headlamp', c, (S_ - .1 + d, -6.35, ZR + .68), 'SPOT', (S_ - .1 + d * 1.6, -20, ZR - .3), 480, .05, (1, .90, .74), 62, 1.0)
    put(1, 32.5, W_, 180)
    for d in (-.62, .62): lamp('headlamp', c, (30.3, W_ + d, ZR + .68), 'SPOT', (16, W_ + d * 1.6, ZR - .3), 400, .05, (1, .93, .80), 62, 1.0)
    with NewMat('c_tramglass') as m: p = nd('ShaderNodeTexCoord', 'Object'); x, y, z = xyz(p); n = noise(p, 1.7, 2.0); m.out(surf((.02, .02, .02), .12, 0, tint(vec(1.0, .66, .33), (step(z, 1.2, 2.5) * .8 + .35) * (n * 1.6 + .1) * (1.0 - .75 * step(noise(vec(x, 0.0, 3.0), 1.9, 1.0), .56, .62) * (1.0 - step(z, 1.9, 2.1))) * 5.0), None, .5))
    with NewMat('c_tram') as m2: p = nd('ShaderNodeTexCoord', 'Object'); x, y, z = xyz(p); n = noise(p, 2.4, 4.0, .65); c_ = mix((z > 1.18) * (z < 2.7), (.115, .020, .014), (.42, .37, .26)); m2.out(surf(mix(step(n + (.9 - z) * .35, .50, .8) * .7, c_, (.15, .13, .115)), .38, 0, None, None, .5))
    t = dict(pal, wall=m2.m, frame=m.m, slate=glow('c_tramlamp', (1, .86, .62), 40)); tram().obj('tram', c, t, (-26.5, -23.7, ZR + .02)); lamp('headlamp', c, (-19.0, -23.7, ZR + 1.0), 'SPOT', (-2, -23.7, ZR - .8), 1300, .10, (1, .86, .62), 58, 1.0)
    for y in (-26.2, -21.2): lamp('tramglow', c, (-26.5, y, ZR + 1.9), 'AREA', (-26.5, y * 2 + 23.7, ZR + .4), 90, 2.4, (1, .66, .33))
    # wires
    mb = MB(); w = .017
    for y in (-20.3, -23.7): x = np.linspace(-48, 48, 97); tube(mb, np.stack([x, 0 * x + y, 97.75 - .10 * np.abs(np.sin(x * math.pi / 19))], -1), w, 'metal', 4)
    for s in (-1, 1): y = np.linspace(-4, 60, 40); tube(mb, np.stack([0 * y + s * 1.7, y, 97.7 + 0 * y], -1), w, 'metal', 4)
    for x in (-38, -19, -9.5, 9.5, 19, 38): y = np.linspace(-37, -7, 21); q = (y + 22) / 15; tube(mb, np.stack([0 * y + x, y, 99.0 + 1.5 * q * q], -1), w, 'metal', 4); snowbars(mb, Fr((x + .01, -7, 0), (1, 0)), [(a, a + 1.4, 99.0 + 1.5 * ((-7 - a - .7 + 22) / 15 * -1) ** 2 * 1.0 + .01, .03, -.03, .012) for a in np.arange(.8, 28, 1.5) if r.random() < .5]) if 0 else None
    # lamps hung over the crossing on those wires
    for x, y in ((-9.5, -18.2), (9.5, -18.2), (-38, -22), (38, -22), (-19, -28.5), (19, -28.5)):
        z = 99.0 + 1.5 * ((y + 22) / 15) ** 2; mb.rev([(.05, 0), (.06, -.16), (.13, -.20), (.36, -.34), (.37, -.37), (.33, -.35), (.10, -.24)], (x, y, z), 'metal', 20); mb.rev([(.33, -.325), (.22, -.21), (.12, -.13), (.05, -.10)], (x, y, z), 'snow', 14); lamp('hanging', c, (x, y, z - .36), 'SPOT', (x, y, 90), 560 if abs(x) < 30 else 430, .16, cm.AMBER, 138, .85)
    mb.obj('wires', c, mats_)

def build_glow(c):
    """the light under the road: warm, from far below, let out by the opening"""
    L = lamp('below', c, (0, -22, 80.6), 'AREA', (0, -22, 100), 1.0, 13.0, (1, .43, .135), spread=130); L.visible_camera = False; L.visible_glossy = False; R_['below'] = L.data; dynval(L.data, 'energy')
def pose(t):
    if 'leaf' in R_:
        for e, s in R_['leaf']: e.rotation_quaternion = Quaternion((0, 1, 0), -s * tl.hatch(t))
    if 'below' in R_: h = tl.hatch(t); R_['below'].energy = 3900 * min(1, math.sin(min(h, 1.5708)) * 1.6) + .01
