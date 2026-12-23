"""Falling water as drops that know their whole way down, and the ice beside it. Used by land/water.py.
Every drop of a fall leaves the lip in one of a few ropes, falls free, may strike ledges on the way, and bursts at the foot. Where it is at any moment is a plain
function of that moment (src/water.py, fall_at), so any frame can be made alone and nothing flickers."""
import math
import numpy as np
import shape as S, noise as N
fbm, smooth, G = N.fbm2, S.smooth, 9.81
def lip_line(at, T, n, e0, W):
    """How far forward the edge of the cliff lies for each place across the fall (metres along the flow)."""
    a = np.linspace(-W, W, 81); u = np.linspace(-14, 14, 281); A, U = np.meshgrid(a, u, indexing="ij"); x, y = at[0] + T[0] * U + n[0] * A, at[1] + T[1] * U + n[1] * A; k = S.K_at(x, y); on = k >= e0; first = np.where(on.any(1), 280 - np.argmax(on[:, ::-1], 1), 140); f = u[first]; med = np.median(f[25:56]); f = np.clip(f, med - 3.5, med + 3.5); return a, np.convolve(np.pad(f, 4, mode="edge"), np.ones(9) / 9, "valid")
def ropes(r, W, H, n_big, n_small):
    """Centre, half width, share of the water, speed over the lip, how deep its notch is, ledges (height share, push outwards, sideways scatter)."""
    n = n_big + n_small; big = np.zeros(n, bool); big[:n_big] = True; c = np.concatenate([r.permutation(np.linspace(-.78, .78, n_big + 1) + r.uniform(-.16, .16, n_big + 1))[:n_big], r.uniform(-1, 1, n_small)]); c[n_big:] = np.where(r.random(n_small) < .55, c[r.integers(0, n_big, n_small)] + r.normal(0, .20, n_small), c[n_big:]); c = np.clip(c, -1, 1) * W
    w = np.concatenate([np.array([.34, .20, .12, .085, .06, .05])[:n_big] * r.uniform(.85, 1.2, n_big), r.uniform(.014, .06, n_small)]) * W; o = []
    for i in range(len(c)):
        led = [(f, r.uniform(.5, 2.0), r.uniform(.25, 1.0)) for f in np.sort(r.uniform(.18, .85, r.integers(0, 3) if big[i] else r.integers(1, 4)))]; o.append((c[i], w[i], w[i] * (1.6 if big[i] else .8), r.uniform(1.6, 2.9) if big[i] else r.uniform(.5, 1.5), r.uniform(0, .05) * H + (0 if big[i] else .02 * H), led))
    return o
def drops(seed, at, T, n, e0, ztop, zfoot, W, count, size, n_big=3, n_small=6):
    """Everything about every drop: up to five stretches of way (start time, place and speed), when it is gone, which rope, its size."""
    r = np.random.default_rng(seed); H = ztop - zfoot; R = ropes(r, W, H, n_big, n_small); a, f = lip_line(at, T, n, e0, W); share = np.array([q[2] for q in R]); k = r.choice(len(R), count, p=share / share.sum()); o = np.zeros((count, 5, 7), "f4"); o[..., 0] = 1e9; life = np.zeros(count)
    for i, (c, w, _, v, notch, led) in enumerate(R):
        q = np.flatnonzero(k == i); m = len(q); stray = r.random(m) < .85; s = np.where(stray, r.normal(0, 1.15, m), np.clip(r.normal(0, .50, m), -1.15, 1.15)); cc = c + s * w; uu = np.interp(cc, a, f) + r.uniform(-.1, .3, m); z = ztop - notch - .10 * (1 - s * s) * 0 + r.normal(0, .03, m) + .04 * H * 0; t = np.zeros(m); vu = np.maximum(v * (1 - .25 * np.minimum(s * s, 2)) + r.normal(0, .12, m) + stray * r.normal(0, .5, m), .3); vc = s * r.uniform(.10, .45) + r.normal(0, .10, m) + stray * r.normal(0, .55, m); vz = -.25 + r.normal(0, .1, m)
        for j, (fr, push, scat) in enumerate(led + [(1.0, 0, 0)]):
            o[q, j] = np.stack([t, uu, cc, z, vu, vc, vz], 1); zz = zfoot + H * (1 - fr) + (.02 * H * np.sin(cc * 3 + i) if fr < 1 else 0); drop = np.maximum(z - zz, .01); dt = (vz + np.sqrt(vz * vz + 2 * G * drop)) / G; t = t + dt; uu = uu + vu * dt; cc = cc + vc * dt; hit = np.abs(vz - G * dt); z = zz + 0 * z
            miss = r.random(m) < .35; vu = np.where(miss, vu, push * r.uniform(.4, 1.5, m)); vc = np.where(miss, vc, vc * .5 + scat * r.normal(0, .8, m)); vz = np.where(miss, vz - G * dt, hit * r.uniform(-.25, .16, m))
        j += 1; up = np.abs(r.normal(0, 1, m)) * .16 * hit + .3; o[q, j] = np.stack([t, uu, cc, z, r.normal(.5, .9, m) * (.4 + .06 * hit), r.normal(0, 1.0, m) * (.4 + .06 * hit), up], 1); life[q] = t + 2 * up / G * r.uniform(.5, 1.05, m)
    out = np.minimum(1, .65 + .9 * r.random(count) ** 3); return dict(way=o, life=life.astype("f4"), start=r.random(count).astype("f4"), luck=r.random(count).astype("f4"), rope=k.astype("f4"), size=(size * out).astype("f4"), at=np.array([at[0], at[1]]), along=T, across=n)
def sheets(seed, at, T, n, e0, ztop, zfoot, W, px, n_big=3, n_small=6):
    """Every rope of water as a few thin curtains, one behind the other, that slide over the lip, fall free and are thrown out by the ledges they hit.
    Per point: metres across the lip, seconds since the lip, a number per curtain; and place within the curtain (-1..1), share of the height, how thick the water is. The threads and gaps are painted on by src/water.py,
    in seconds since the lip, so they stretch as the water speeds up and move by themselves with time. Returns points, faces, two attributes."""
    r = np.random.default_rng(seed); H = ztop - zfoot; R = ropes(np.random.default_rng(seed), W, H, n_big, n_small); a, f = lip_line(at, T, n, e0, W); V, F_, A, B, k = [], [], [], [], 0
    R = [(*q, 0) for q in R]
    for i, (c, w, share, v, notch, led, film) in enumerate(R):
        for lay in range(1 if film else 3 if share > .1 * W else 2):
            wide = 1.25 if film else (1.5, 1.05, .8)[lay]; vv = v * (.75, 1.0, 1.35)[lay] * (.6 if film else 1); ts, us, zs, side = [], [], [], []; t0, u0, z0, vu, vz, g0 = 0.0, 0.0, ztop - notch, vv, -.15, 0.0
            for m in np.linspace(-1.3, 0, 8)[:-1]: ts.append(m); us.append(vv * m); zs.append(ztop - notch + .02 - .10 * (1 + m / 1.3) ** 3); side.append(0.0)
            for j, (fr, push, scat) in enumerate(list(led) + [(1.0, 0, 0)]):
                fr = min(fr * r.uniform(.96, 1.04), 1.0) if fr < 1 else 1.0; zz = zfoot - .3 + (H + .3) * (1 - fr); drop = max(z0 - zz, .05); dt = (vz + math.sqrt(vz * vz + 2 * G * drop)) / G; m = max(4, int(drop / max(1.3 * px, .10)) + 2); q = np.linspace(0, 1, m)[:-1 if fr < 1 else None] ** .75 * dt
                ts += list(t0 + q); us += list(u0 + vu * q); zs += list(z0 + vz * q - G / 2 * q * q); side += list(g0 + (.05 + .22 * scat) * q); t0 += dt; u0 += vu * dt; g0 += (.05 + .22 * scat) * dt; z0 = zz; hit = abs(vz - G * dt); vu = (.35 * vu + push * r.uniform(.6, 1.2)) if fr < 1 else vu; vz = -min(1.6, .22 * hit)
            ts, us, zs, side = map(np.array, (ts, us, zs, side)); ns = max(7, int(2 * w * wide / max(1.5 * px, .12))); s = np.linspace(-1, 1, ns); S_, J = np.meshgrid(s, np.arange(len(ts))); t = ts[J]; h = np.clip((ztop - zs[J]) / H, 0, 1)
            cx = c + S_ * w * wide * (1 + side[J] * (1.0 if not film else .15)) + .05 * w * np.array(fbm(t * 2.2 + 3 * lay, 0 * t + 5.1 * i, 1.0, 2, 760)).reshape(t.shape) * h; lip = np.interp(c + S_ * w * wide, a, f); curl = .16 * w * (1 - S_ * S_) * np.minimum(h * 3, 1) * (0 if film else 1); fold = (.10 + .10 * h) * np.array(fbm((c + S_ * w) * 1.0, 0 * t + 9.1 * i + lay, .55, 3, 761)).reshape(t.shape) * (1 + 2 * h)
            u = lip + us[J] * (1 - .22 * S_ * S_) + (.10 + .22 * lay) * (1 - .6 * film) + curl + fold; z = zs[J] - .12 * S_ * S_ * notch - (.10 * H * (1 - (.6 + .8 * np.abs(np.array(fbm(c + S_ * w * wide, 0 * t + 2.2 * lay, .8, 3, 762)).reshape(t.shape)))) * 0); P = np.stack([at[0] + T[0] * u + n[0] * cx, at[1] + T[1] * u + n[1] * cx, z], -1)
            nr, nc = t.shape; q = np.arange(nr * nc).reshape(nr, nc); F_.append(np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4) + k); k += nr * nc; V.append(P.reshape(-1, 3)); A.append(np.stack([c + S_ * w * wide, t, np.full(t.shape, r.random())], -1).reshape(-1, 3)); B.append(np.stack([S_, h, np.full(t.shape, .16 if film else (.75, 1.0, .85)[lay] * min(1.0, .55 + .9 * share / (.2 * W)))], -1).reshape(-1, 3))
    return tuple(np.concatenate(q).astype(d) for q, d in ((V, "f4"), (F_, "i4"), (A, "f4"), (B, "f4")))
def tube(P, r, sides, tone):
    """A closed tapering column along the points P."""
    m = len(P); a = np.linspace(0, 2 * math.pi, sides, endpoint=False); w = 1 + .20 * np.cos(2 * a + tone * 9) + .12 * np.cos(3 * a + tone * 31); V = P[:, None] + np.stack([np.cos(a) * w, np.sin(a) * w, 0 * a], -1)[None] * r[:, None, None]; i = np.arange(m * sides).reshape(m, sides); F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4); return V.reshape(-1, 3), F
def ice(seed, at, T, n, e0, ztop, zfoot, W, px, scale, count, gap, tiers=1, belly=0.0, spread=.25):
    """Columns of ice hung on the cliff. gap: list of (centre, half width) the running water keeps free. tiers: how many storeys. Returns points, faces and a tone and height for each point."""
    r = np.random.default_rng(seed); H = ztop - zfoot; a, f = lip_line(at, T, n, e0, W * (1 + spread)); V, F, C, k = [], [], [], 0; lev = np.linspace(0, 1, tiers + 1)[:-1] * .82 + r.uniform(-.03, .03, tiers) * (np.arange(tiers) > 0)
    cl = np.sort(r.uniform(-1, 1, max(3, int(count ** .5 / 2)))); cw = r.uniform(.04, .16, len(cl))
    for i in range(count):
        g = r.integers(0, tiers); j = r.integers(0, len(cl)); c = (np.clip(cl[j] + r.normal(0, cw[j]), -1, 1) if r.random() < .75 else r.uniform(-1, 1)) * W * (1 + spread * lev[g])
        if any(abs(c - q) < h for q, h in gap): continue
        rad = scale * (.25 + (1.0 if tiers > 1 else .6) * r.random() ** 2.6) * (1 + .5 * lev[g]); low = r.random() < (.0 if tiers == 1 else .30 + .5 * lev[g]); L = min(1.0 - lev[g], (1.0 if low else (r.uniform(.08, .30) + .55 * r.random() ** 3 if tiers == 1 else r.uniform(.10, 1.5 / tiers)) * (.4 + .6 * min(1, rad / scale)))); m = max(5, int(L * H / max(2.0 * px, rad * .9))); t = np.linspace(0, 1, m); z = ztop - (lev[g] + t * L) * H + r.uniform(-.2, .5) * rad; h01 = np.clip((ztop - z) / H, 0, 1)
        cx = c + .30 * rad * np.array(fbm(t * L * H, 0 * t + 3.3 * i + seed, 4 * rad + 2, 3, 741)); u = np.interp(cx, a, f) + r.uniform(-.2, .9) * rad + .2 * scale + belly * np.sin(np.pi * np.clip(h01, 0, 1) ** .8) * (1 - (c / (W * (1 + spread))) ** 2) + r.uniform(0, .6) * scale * lev[g]
        prof = (np.clip(1 - t, 0, 1) ** .7 if not low else 1 + .7 * t ** 3) * (1 + .30 * np.array(fbm(t * L * H, 0 * t + 7.7 * i + seed, 1.5 * rad + .5, 3, 742))) * np.clip(.35 + t * m * .45, 0, 1); P = np.stack([at[0] + T[0] * u + n[0] * cx, at[1] + T[1] * u + n[1] * cx, z], -1); tone = r.random(); v, q = tube(P, np.maximum(rad * prof, .02), 7 if rad / px < 2.5 else 10, tone); V.append(v); F.append(q + k); k += len(v); C.append(np.stack([np.full(len(v), tone), np.repeat(h01, len(v) // m)], -1))
    return (np.concatenate(V).astype("f4"), np.concatenate(F).astype("i4"), np.concatenate(C).astype("f4")) if V else None
