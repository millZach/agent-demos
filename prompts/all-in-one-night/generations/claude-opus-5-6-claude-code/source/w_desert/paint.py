"""the two painted pictures, each made once: -- sky  or  -- cut   (blender -b -P paint.py -- sky)"""
import sys; sys.path.insert(0, "/root/work/christmas/w_desert"); from land import *
W = "/root/work/christmas/w_desert/"
def save_exr(A, path):
    h, w = A.shape[:2]; im = bpy.data.images.new("p", w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = "Linear Rec.709"; px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(A, 0, 12); im.pixels.foreach_set(px.ravel()); s = bpy.context.scene; r = s.render.image_settings; r.file_format = "OPEN_EXR"; r.color_mode = "RGB"; r.color_depth = "16"; r.exr_codec = "ZIP"; s.view_settings.view_transform = "Raw"; im.save_render(path, scene=s)
def sky(path, n=2600):
    f32 = np.float32; g = np.linspace(-.79, .79, n, dtype=f32); X, Z = np.meshgrid(g, g, indexing="xy"); rng = np.random.default_rng(12); hz = .012; e = Z - hz; up = np.clip(e/.75, 0, 1); col = np.zeros((n, n, 3), f32)
    top, mid, low = [np.array(q) for q in ((.0013, .0040, .0160), (.0032, .0095, .0300), (.0125, .0220, .0460))]
    for c in range(3): col[..., c] = top[c] + (mid[c]-top[c])*np.exp(-up/.36) + (low[c]-mid[c])*np.exp(-up/.10)
    col *= (1 + .6*np.exp(-((X+.62)**2 + (Z-.24)**2)/.13))[..., None]
    k = 2; Xs, Zs = X[::k, ::k], Z[::k, ::k]; big_ = lambda A: np.kron(A, np.ones((k, k), f32))[:n, :n]                         # clouds of the milky way at half size
    d = np.array([-.62, .785]); q = (Xs-.30)*d[0] + (Zs-.05)*d[1]; p = (Xs-.30)*d[1] - (Zs-.05)*d[0] + .03*fbm(Xs, Zs, 3, 100, 3); cl = np.clip(.62 + .75*fbm(Xs, Zs, 7, 110, 6, .58), 0, 2.2); dust = ss(.02, .55, fbm(Xs+.4, Zs, 8, 120, 6, .6)*.5 + .62 - 7*np.abs(p+.012+.02*fbm(Xs, Zs, 6, 130, 3)))
    core = np.exp(-(p/.105)**2)*(.55 + .75*np.exp(-((q-.10)/.26)**2)); mw = core*cl*(1-.80*dust)*ss(.0, .20, Zs-hz); warm = np.exp(-(p/.05)**2); w2 = big_(core*np.clip(cl, 0, 1.4)*(1-.7*dust)); sm = lambda A: (A + np.roll(A, 1, 0) + np.roll(A, 1, 1) + np.roll(A, (1, 1), (0, 1)))/4
    mw, warm = sm(big_(mw)), sm(big_(warm))
    for c, (a, b) in enumerate(((.0330, .0120), (.0325, .0030), (.0420, .0)) ): col[..., c] += mw*(a + b*warm)
    xy = rng.uniform(-.785, .785, (30000, 2)); pi_ = np.clip(((xy + .79)/1.58*(n-1)).astype(int), 0, n-1); xy = xy[(rng.random(len(xy)) < (.20 + w2[pi_[:, 1], pi_[:, 0]])*.55) & (np.hypot(*xy.T) < .785) & (xy[:, 1] > hz)]; m = np.clip(.022*(rng.random(len(xy))+1e-4)**(-.78), .02, 4.5); T = rng.random(len(xy)); tc = np.stack([.70 + .50*T, .84 + .08*np.sin(3*T), 1.30 - .65*T], 1); ext = np.clip((xy[:, 1]-hz)/.16, 0, 1)**.8
    for (x, z), b, c, ex in zip(xy, m, tc, ext):
        s_ = 1.0 + .26*np.log10(b/.02); r = int(3*s_)+2; cx, cz = (x+.79)/1.58*(n-1), (z+.79)/1.58*(n-1); i, j = int(cx), int(cz)
        if r < i < n-r-1 and r < j < n-r-1: yy, xx = np.mgrid[j-r:j+r+1, i-r:i+r+1]; col[j-r:j+r+1, i-r:i+r+1] += (np.exp(-((xx-cx)**2 + (yy-cz)**2)/(2*s_*s_))[..., None]*c*b*ex*1.15).astype(f32)
    # far dunes: every one drawn whole, back to front, moonlit flank left, dark slip face right of a winding crest
    hazec = np.array([.0100, .0180, .0385]); lo_, hi_ = int((-.32+.79)/1.58*(n-1)), int((.13+.79)/1.58*(n-1)); XX, ZZ = X[lo_:hi_], Z[lo_:hi_]; C = col[lo_:hi_]; gx = X[0]; below = ss(.001, -.001, ZZ-hz)[..., None]; C[:] = C*(1-below) + below*hazec*.8
    wz = fbm(XX[::2, ::2]*1.0, ZZ[::2, ::2]*2.5, 13, 500, 3).astype(f32); wz = np.kron(wz, np.ones((2, 2), f32))[:XX.shape[0], :XX.shape[1]]
    for r, (h0, amp, cnt, air) in enumerate([(.010, .016, 15, .80), (.001, .024, 12, .62), (-.014, .034, 9, .42), (-.040, .050, 7, .22), (-.085, .066, 6, .08)]):
        for cx in rng.permutation(np.linspace(-.80, .80, cnt)) + rng.normal(0, .02, cnt):
            H = amp*rng.uniform(.55, 1.30); dn = .012 + 1.1*amp; wl, wr = (H+dn)*rng.uniform(3.0, 4.2), (H+dn)*rng.uniform(1.8, 2.4); u = gx - cx; t = np.where(u < 0, np.clip(1+u/wl, 0, 1)**1.25, np.clip(1-u/wr, 0, 1)**1.12); ridge_ = h0 - dn + (H+dn)*t
            on_ = t > 0; ii = np.where(on_)[0]
            if len(ii) < 4: continue
            a, b = ii[0], ii[-1]+1; Zq = ZZ[:, a:b]; tz = ridge_[None, a:b]; dz = tz - Zq; m = ss(-.0005, .0005, dz); f = np.clip((h0 + H - Zq)/(H+.03), 0, 1.6); edge = cx + wr*(.10*np.sin(f*6.0 + r + cx*9) + .34*f**1.2) - gx[None, a:b]; lit = ss(-.0009, .0009, edge)
            tone = (.18 + .82*lit)*(1 + .20*wz[:, a:b])*(1 + .10*np.sin((Zq*1.0 + (gx[None, a:b]-cx)*.12 + .003*wz[:, a:b])*2100*(.02/amp)))*np.exp(-np.clip(dz, 0, 1)/(1.3*amp)); aa = np.clip(air + .30*np.clip(dz/(1.6*amp), 0, 1), 0, 1)[..., None]
            c = np.array([.0270, .0460, .0860])*tone[..., None] + np.array([.0008, .0016, .0042]); C[:, a:b] = C[:, a:b]*(1-m[..., None]) + m[..., None]*(c*(1-aa) + hazec*aa)
    for k in range(6):                                                                                       # caravan on the second row
        cx, cz = .318 + k*.0125 + rng.normal(0, .001), .0175 + .0006*np.sin(k)
        for ox, oz, a, b in ((0, .0032, .0030, .0015), (0, .0050, .0012, .0012), (.0034, .0052, .0008, .0016), (.0040, .0066, .0010, .0005), (-.0018, .0008, .0004, .0024), (.0018, .0008, .0004, .0024)): m_ = (((XX-cx-ox)/a)**2 + ((ZZ-cz-oz)/b)**2) < 1; C[m_] = [.0012, .0018, .0036]
    for lx, lz, b in ((.312, .0225, 2.4), (.375, .0232, 1.5), (-.52, -.004, .8)):
        r2 = (X-lx)**2 + (Z-lz)**2; col += ((np.exp(-r2/(2*.0011**2))*b + np.exp(-r2/(2*.010**2))*b*.022)[..., None]*np.array([1.0, .42, .10])).astype(f32)
    save_exr(col, path)
def cut(path, w=4096, h=1152):
    """sand behind glass, front half of the globe. across: azimuth -180..0 degrees, up: elevation -90..-14 degrees. colour in rgb, relief as grey in cut_h"""
    f32 = np.float32; rng = np.random.default_rng(31); az_ = np.linspace(-np.pi, 0, w, dtype=f32); el = np.linspace(-np.pi/2, np.radians(-14), h, dtype=f32); A, E = np.meshgrid(az_, el, indexing="xy"); X = (A + np.pi/2)*.70; Z = .784*np.sin(E); n2 = lambda f, sd, o=3: np.kron(fbm(X[::2, ::2], Z[::2, ::2], f, sd, o).astype(f32), np.ones((2, 2), f32))
    edges = [-.80, -.700, -.598, -.478, -.375, -.18]; pal = np.array([(.52, .385, .250), (.61, .475, .325), (.53, .385, .245), (.63, .490, .330), (.68, .530, .360)]); C = np.zeros((h, w, 3), f32); R1 = np.random.default_rng(3).uniform(-1, 1, 4096).astype(f32)
    line = lambda u: (lambda i, a: R1[i % 4096]*(1-a) + R1[(i+1) % 4096]*a)(np.floor(u).astype(int), ss(0, 1, u-np.floor(u))); wob = .012*n2(2.2, 600); rel = np.zeros((h, w), f32); Zw = Z + wob; rust, cream = np.array([.52, .265, .125]), np.array([.80, .64, .43])
    for k in range(5):                                                                                          # great sweeping sets of wind-laid sand, each cut off by the next, flattening out at its foot
        b0 = edges[k] + .012*noise(X, X*0+k, 2.6, 620+k); b1 = edges[k+1] + .012*noise(X, X*0+k+1, 2.6, 621+k); m = ss(-.0016, .0016, Zw-b0)*ss(-.0016, .0016, b1-Zw); T = np.clip((Zw-b0)/np.maximum(b1-b0, 1e-3), 0, 1); L = (b1-b0)*(2.3, 2.0, 2.6, 1.9, 1.7)[k]; u = X*(1, -1, 1, -1, 1)[k] + L*(T**.62) + .004*n2(9, 640+k, 2); s_ = line(u/.021+k*77)*.62 + line(u/.0085+50)*.42 + line(u/.0031+99)*.26
        t = np.clip(.52 + .42*s_, 0, 1)[..., None]; c = pal[k][None, None]*.80 + .20*(rust*(1-t) + cream*t); c = c*(1 + .035*s_)[..., None]; C += (m[..., None]*c).astype(f32); rel += m*(.05*s_)
    g1 = rng.normal(0, 1, (h, w)).astype(f32); g2_ = np.kron(rng.normal(0, 1, (h//2, w//2)).astype(f32), np.ones((2, 2), f32)); gr = .6*g1 + .6*(g2_ + np.roll(g2_, 1, 1))*.7; dark = rng.random((h, w)) > .985; C *= (1 + .135*gr)[..., None]; C[dark] *= .42; C[rng.random((h, w)) > .992] *= 1.55; rel += .16*gr
    C *= (1 + .10*n2(5, 660) + .12*n2(17, 661) + .20*n2(75, 662, 2))[..., None]; rel += .20*n2(75, 662, 2)
    fe = ss(.35, .75, n2(3.4, 680))*ss(-.70, -.50, Z)[...]; C = C*(1 - .12*fe[..., None]*np.array([.1, .40, .6]))                    # rusty patches
    def peb(cx, cz, a, b, th, c):
        i, j = int((cx/.70 + np.pi/2)/np.pi*(w-1)), int((np.arcsin(np.clip(cz/.784, -1, 1)) + np.pi/2)/(el[-1]+np.pi/2)*(h-1)); px, pz = .70*np.pi/w, .784*(el[-1]+np.pi/2)/h; r = int(max(a, b)*1.5/min(px, pz))+2
        if i < r or i > w-r-1 or j < r or j > h-r-1: return
        yy, xx = np.mgrid[-r:r+1, -r:r+1]; u, v = xx*px, yy*pz; p, q = u*np.cos(th)+v*np.sin(th), -u*np.sin(th)+v*np.cos(th); d = (np.abs(p/a)**2.4 + np.abs(q/b)**2.4)**(1/2.4); m = ss(1.06, .94, d); sh = ss(1.45, 1.0, d)*(1-m); S = (slice(j-r, j+r+1), slice(i-r, i+r+1)); dome_ = np.sqrt(np.clip(1-d*d, 0, 1)); t = 1 + .10*rng.normal(0, 1, d.shape) + .25*(q/b)
        C[S] = C[S]*(1-.55*sh[..., None]); C[S] = C[S]*(1-m[..., None]) + m[..., None]*np.asarray(c)*t[..., None]; rel[S] = rel[S]*(1-m) + m*(.25 + .9*dome_)
    stone = [(.34, .29, .25), (.50, .42, .34), (.22, .19, .18), (.78, .73, .66), (.46, .30, .21), (.28, .27, .28)]
    for zc, cnt, sz in ((-.462, 330, .0082), (-.655, 420, .0088)):
        for _ in range(cnt): a = sz*rng.uniform(.35, 1.0)**1.4*1.5; peb(rng.uniform(-1.05, 1.05), zc + rng.normal(0, .0055), a, a*rng.uniform(.55, .85), rng.normal(0, .35), stone[rng.integers(6)])
    for _ in range(900): a = .0014 + .0062*rng.random()**2.6; peb(rng.uniform(-1.05, 1.05), rng.uniform(-.76, -.33), a, a*.75, rng.uniform(0, 3), stone[rng.integers(6)])
    for _ in range(26):                                                                                        # old roots hanging down from the top
        x, z = rng.uniform(-.75, .75), rng.uniform(-.36, -.33); th = rng.normal(0, .3); r = rng.uniform(.0003, .0008)
        for s_ in range(rng.integers(60, 230)): peb(x, z, r*(1-s_/260)+.0002, r*(1-s_/260)+.0002, 0, (.13, .080, .045)); th += rng.normal(0, .07); x += np.sin(th)*.0008; z -= .0007
    wet = ss(-.60, -.77, Z + .02*n2(6, 690)); C *= (1 - .34*wet)[..., None]; C = np.clip(C, .01, .95)
    save_exr(np.stack([C[..., 0], C[..., 1], C[..., 2]], -1), path + "cut_c.exr"); np_h = np.clip(rel*.5+.35, 0, 1); save_exr(np.repeat(np_h[..., None], 3, -1), path + "cut_h.exr")
if __name__ == "__main__":
    clean(); k = sys.argv[-1]; sky(W+"sky2.exr") if k == "sky" else cut(W); print("== painted", k)
