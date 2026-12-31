"""The old tortoise and its den. ./W -p -m 3 -t 4 src/wallb/build_tortoise.py [body] [den] [h=.008]"""
import sys
from sd import *
from sd import J, along1, body1, cell1, fbm1, noise1, ridge1, smax, smin, sst

arg = sys.argv[1:]
opt = dict(a.split("=") for a in arg if "=" in a)
hb, hh = float(opt.get("h", .008)), float(opt.get("hh", .016))
Y = 1.55
# frame of the shell: middle, turned up at the front by PITCH degrees
SC, PITCH = np.array([-.82, Y, -.36]), 13.
SR = rot((0, 1, 0), -PITCH)                                              # columns: forward, left, up of the shell in the room
SA = np.array([.76, .56, .58])                                           # half axes of the dome


def scutes():
    """middles of the plates in (u along -1..1, a = angle from the top in quarter turns -1..1), and their size"""
    C = []
    for u in (-.80, -.43, .0, .43, .80):
        C.append((u, .0))
    for u in (-.66, -.22, .22, .64):
        for s in (-1, 1):
            C.append((u, s * .50))
    for k in range(9):
        for s in (-1, 1):
            C.append((-.92 + 1.84 * k / 8, s * .97))
    return np.array(C)


NECK = np.array([(-.38, Y, -.23), (-.18, Y - .01, -.19), (.04, Y - .02, -.115), (.22, Y - .03, .005), (.36, Y - .035, .105)])
NR = np.array([.215, .170, .128, .110, .104])


def flesh():
    B = Body()
    B.line(NECK, NR, .04, 1, 8)
    h = np.array([.44, Y - .04, .125])
    R = rot((0, 1, 0), 16)
    B.ball(h, (.145, .098, .100), .04, 2, R)                                 # head
    B.ball(h + R @ (.09, 0, -.012), (.095, .072, .066), .04, 2, R)             # beak
    B.ball(h + R @ (.05, 0, -.055), (.120, .070, .040), .03, 2, R)             # lower jaw
    B.ball(h + R @ (.045, -.066, .034), (.040, .026, .032), .025, 2, R)        # brows over the eyes
    B.ball(h + R @ (.045, .066, .034), (.040, .026, .032), .025, 2, R)
    # legs: near front claw on the keys, far one beside it, hind legs carry
    B.line([(-.42, Y - .34, -.36), (-.18, Y - .42, -.42), (.10, Y - .36, -.40), (.34, Y - .27, -.375)], [.165, .135, .108, .092], .05, 3)
    B.ball((.38, Y - .26, -.385), (.095, .085, .050), .04, 3)
    B.line([(-.42, Y + .34, -.36), (-.22, Y + .40, -.62), (-.16, Y + .40, -1.08)], [.165, .145, .135], .05, 3)
    for s in (-1, 1):
        B.line([(-1.22, Y + s * .30, -.62), (-1.28, Y + s * .38, -.85), (-1.24, Y + s * .38, -1.10)], [.19, .165, .150], .05, 3)
    B.ball((-1.48, Y, -.72), (.12, .07, .07), .05, 3)                         # tail
    B.ball((-.75, Y, -.56), (.62, .44, .20), .06, 4)                          # belly plate
    return B, h, R


@nb.njit(**J)
def shell1(x, y, z, SC, SR, SA, C):
    """distance to the shell, scute number, nearness of a seam"""
    dx, dy, dz = x - SC[0], y - SC[1], z - SC[2]
    u = SR[0, 0]*dx + SR[1, 0]*dy + SR[2, 0]*dz
    v = SR[0, 1]*dx + SR[1, 1]*dy + SR[2, 1]*dz
    w = SR[0, 2]*dx + SR[1, 2]*dy + SR[2, 2]*dz
    lift = .10*sst(.35, .95, u/SA[0])                                         # saddle: the front edge rises over the neck
    w0 = w - lift*(1 - min(1.0, abs(v)/SA[1]))
    k0 = np.sqrt((u/SA[0])**2 + (v/SA[1])**2 + (w0/SA[2])**2)
    k1 = np.sqrt((u/SA[0]**2)**2 + (v/SA[1]**2)**2 + (w0/SA[2]**2)**2)
    d = k0*(k0-1)/max(k1, 1e-6)
    pu = u/SA[0]
    pa = np.arctan2(v/SA[1], max(w0/SA[2], -.2)) / 1.5708
    d1, d2, who = 9.0, 9.0, 0
    q = .02*noise1(x*8, y*8, z*8, 5)
    for i in range(len(C)):
        e = np.sqrt(((pu - C[i, 0])*1.0)**2 + ((pa - C[i, 1])*.86)**2) + q
        if e < d1:
            d2 = d1; d1 = e; who = i
        elif e < d2:
            d2 = e
    seam = d2 - d1                                                            # 0 on a seam
    ring = seam + .012*noise1(x*14, y*14, z*14, 6)
    dome = .030*sst(.0, .30, seam)
    groove = .016*np.exp(-(seam/.018)**2)
    fr = ring*26
    f = fr - np.floor(fr)
    rings = .0042*(sst(0, .75, f) - sst(.75, 1., f))*sst(.32, .06, seam)
    d = d - dome + groove - rings - .010*noise1(x*5, y*5, z*5, 7) - .0035*fbm1(x*24, y*24, z*24, 8, 3, .5)
    chip = sst(.35, .6, noise1(x*7, y*7, z*7, 11))*.008
    d += chip
    # flared rim, cut open below
    rim = .035*np.exp(-((w + .06)/.07)**2)
    d -= rim
    inner = (k0 - .90)*min(SA[1], SA[2])
    d = smax(d, -inner, .02)
    d = smax(d, -(w + .14 + .03*noise1(u*9, v*9, 0.5, 9)), .03)
    return d, float(who), seam


@nb.njit(parallel=True, **J)
def shellf(P, out, SC, SR, SA, C):
    for i in nb.prange(len(P)):
        out[i] = shell1(P[i, 0], P[i, 1], P[i, 2], SC, SR, SA, C)[0]


@nb.njit(parallel=True, **J)
def shella(P, out, SC, SR, SA, C):
    for i in nb.prange(len(P)):
        out[i, 0], out[i, 1], out[i, 2] = shell1(P[i, 0], P[i, 1], P[i, 2], SC, SR, SA, C)


@nb.njit(parallel=True, **J)
def fleshf(P, out, A, L, HC, HR):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        d, who = body1(x, y, z, A)
        if abs(d) > .10:
            out[i] = d
            continue
        r, s = along1(x, y, z, L)
        neck = sst(.0, .06, s)*sst(1.0, .93, s)*sst(.30, .22, r)
        if neck > 0:                                                         # folds: rings that slant and split, long sagging pleats below
            low = sst(.02, -.10, z - (L[0, 2] + (L[-1, 2]-L[0, 2])*s))
            wv = s*17 + 1.1*noise1(x*5, y*5, z*5, 1) + .5*noise1(x*14, y*14, z*14, 2)
            f = wv - np.floor(wv)
            fold = sst(.0, .35, f)*sst(1., .72, f)
            wv2 = s*43 + 2.0*noise1(x*9, y*9, z*9, 3)
            f2 = wv2 - np.floor(wv2)
            fine = 1 - abs(2*f2 - 1)
            d -= neck*(.0165*fold*(1 + .6*low) + .0035*fine - .008)
            d -= neck*low*.020*(1 - abs(noise1(x*3, y*16, z*2, 4))*2)
        c1, c2, rr = cell1(x*26, y*26, z*26, 12)
        c3, c4, r3 = cell1(x*70, y*70, z*70, 13)
        big = 1 - neck
        d -= big*(.0050*sst(.0, .22, c2 - c1) - .003 + .003*rr) + .0016*sst(0, .25, c4 - c3)
        dx, dy, dz = x-HC[0], y-HC[1], z-HC[2]
        u = HR[0, 0]*dx + HR[1, 0]*dy + HR[2, 0]*dz
        v = HR[0, 1]*dx + HR[1, 1]*dy + HR[2, 1]*dz
        w = HR[0, 2]*dx + HR[1, 2]*dy + HR[2, 2]*dz
        if abs(u) < .25 and abs(v) < .15 and abs(w) < .16:                     # mouth line, eye sockets, nostrils
            m = w + .020 + .010*np.cos(u*24) - .12*u*u
            d += .013*np.exp(-(m/.0042)**2)*sst(-.02, .03, u)
            e = np.sqrt((u-.050)**2 + (abs(v)-.088)**2 + (w-.018)**2)
            d = smax(d, .0265 - e, .008)
            n = np.sqrt((u-.178)**2 + (abs(v)-.017)**2 + (w-.022)**2)
            d = smax(d, .006 - n, .003)
        out[i] = d - .0012*noise1(x*120, y*120, z*120, 14)


@nb.njit(parallel=True, **J)
def den(P, out):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        n = noise1(x*1.1, y*1.1, z*.8, 41)*.20 + noise1(x*2.6, y*2.6, z*2.0, 42)*.07
        side = 2.02 - abs(x) + n*.7*sst(.0, .8, y)
        back = 2.95 - y + n
        flo = z + 1.10 - .10*n - .13*sst(1.2, 2.1, abs(x))*sst(.2, 1.2, y) - .12*sst(2.2, 3.0, y)
        cei = 1.02 - z + n*.8*sst(.0, .8, y) - .35*sst(1.0, 2.1, abs(x))
        d = smin(smin(side, back, .5), smin(flo, cei, .5), .35)
        d = min(min(d, 2.10 - abs(x)), min(min(3.55 - y, z + 1.175), 1.165 - z))
        q = z*13 + 1.4*noise1(x*1.3, y*1.3, z*2, 43) + .10*x*13                 # layers washed out of the sandstone
        lay = noise1(np.floor(q)*3.1, x*.7, y*.7, 44)
        lay1 = noise1((np.floor(q)+1)*3.1, x*.7, y*.7, 44)
        f = q - np.floor(q)
        wall = sst(.02, .16, flo)
        d += wall*(.045*(lay + (lay1-lay)*sst(.55, 1., f)) + .012*noise1(x*8, y*8, z*22, 45)) + .006*fbm1(x*22, y*22, z*30, 46, 3, .5)
        d -= (1 - wall)*.012*np.sin((x*.8 + y*.35 + .12*noise1(x*3, y*3, 0., 47))*46)*sst(-.2, .4, noise1(x*1.4, y*1.4, 0., 48))
        sx, sy, sz = x + .62, y - .24, z - 1.12                                  # the crack through which the sun falls
        k = min(max(sx*.336 + sy*.793 - sz*.766, 0.), .75)
        rr = np.sqrt((sx - .336*k)**2*.35 + (sy - .793*k)**2 + (sz + .766*k)**2)
        d = max(d, .16 + .30*k - rr)
        # the mouth of the den: a low wide arch in the back wall, behind head and screen
        if y > 1.9:
            gx, gz = x - .62 + .06*noise1(z*3, y*2, .3, 49), z + .62 + .05*noise1(x*3, y*2, .7, 50)
            q = np.sqrt((gx/1.18)**2 + (max(gz, 0.)/1.16)**2)
            arch = max((q - 1)*1.1, -gz)
            d = smax(d, -arch - .03*noise1(x*7, y*7, z*7, 51), .06)
        d = min(d, min(2.112 - abs(x), 1.186 - abs(z)))
        out[i] = d if y > .055 else max(d, .055 - y)


@nb.njit(parallel=True, **J)
def deskf(P, out):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        r = .05*noise1(x*3, y*3, z*3, 61) + .02*noise1(x*9, y*9, z*16, 62)
        top = max(max(abs(x - 1.02) - .82, abs(y - 1.50) - .47) + r, max(z + .425 - .004*noise1(x*9, y*9, 0., 63), -(z + .535)))
        leg = max(max(abs(x - 1.10) - .50, abs(y - 1.56) - .30) + r*1.6 + .05*np.sin(z*9), abs(z + .83) - .32)
        q = z*30 + 1.5*noise1(x*2, y*2, z*2, 64)
        lay = noise1(np.floor(q)*2.7, x, y, 65)
        d = smin(top, leg, .06) + .014*lay*sst(-.425, -.45, z) + .004*fbm1(x*30, y*30, z*30, 66, 3, .5)
        out[i] = d


if __name__ == "__main__":
    if not arg or "body" in arg:
        C = scutes()
        V, F = mesh_sdf(shellf, (-1.75, .85, -.75), (.10, 2.25, .45), hb, args=(SC, SR, SA, C))
        V, F = parts(V, F, .02)
        M, N = smoother(V, F), normals(V, F)
        a = np.empty((len(V), 3)); shella(np.ascontiguousarray(V), a, SC, SR, SA, C)
        save("tortoise_shell", V=V, F=F, N=N, cav=cavity(V, F, 5, M, N), who=a[:, 1], seam=a[:, 2])
        B, h, R = flesh()
        A = B.table()
        L = catmull(NECK, 6)
        V, F = mesh_sdf(fleshf, (-1.75, .85, -1.2), (.75, 2.3, .40), hb * .8, args=(A, L, h, R))
        V, F = parts(V, F, .02)
        M, N = smoother(V, F), normals(V, F)
        save("tortoise_flesh", V=V, F=F, N=N, cav=cavity(V, F, 4, M, N), part=which(V, A))
    if not arg or "den" in arg:
        for nm, f, lo, hi, h in (("den", den, (-2.119, .04, -1.191), (2.119, 3.7, 1.191), hh), ("desk", deskf, (.05, .9, -1.2), (2.05, 2.1, -.35), hb * 1.2)):
            V, F = mesh_sdf(f, lo, hi, h)
            V, F = parts(V, F, .002)
            M, N = smoother(V, F), normals(V, F)
            save(f"tortoise_{nm}", V=V, F=F, N=N, cav=.5 * cavity(V, F, 5, M, N) + .5 * cavity(V, F, 20, M, N))
