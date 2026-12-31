"""The walrus and its room of ice. ./W -p -m 3 -t 4 src/wallb/build_walrus.py [body] [ice] [h=.010]"""
import sys
from sd import *
from sd import J, along1, body1, cell1, fbm1, noise1, ridge1, smax, smin, sst

arg = sys.argv[1:]
opt = dict(a.split("=") for a in arg if "=" in a)
hb, hh = float(opt.get("h", .009)), float(opt.get("hh", .016))
Y = 1.55
SPINE = np.array([(-1.45, Y, -.93), (-1.22, Y, -.62), (-1.02, Y, -.22), (-.86, Y, .10), (-.62, Y - .01, .34), (-.36, Y - .02, .40)])
SRAD = np.array([.24, .44, .52, .48, .375, .270])
HEAD = np.array([-.13, Y - .04, .375])
HR = rot((0, 0, 1), -12) @ rot((0, 1, 0), 24)                            # forward, left, up of the head: looks down to the keys


def skeleton():
    B = Body()
    B.line(SPINE, SRAD, .05, 1, 8)
    B.ball((-.78, Y, -.30), (.42, .46, .44), .12, 1)                          # chest and belly hang forward
    B.ball((-.86, Y, -.72), (.52, .52, .36), .12, 1)
    B.ball(HEAD, (.205, .185, .180), .06, 2, HR)
    B.ball(HEAD + HR @ (.150, -.072, -.050), (.120, .098, .100), .030, 3, HR)  # whisker pads
    B.ball(HEAD + HR @ (.150, .072, -.050), (.120, .098, .100), .030, 3, HR)
    B.ball(HEAD + HR @ (.150, 0, .045), (.095, .075, .050), .04, 2, HR)        # nose
    B.ball(HEAD + HR @ (.070, 0, -.145), (.105, .085, .055), .04, 2, HR)       # chin
    for s in (-1, 1):
        B.ball(HEAD + HR @ (.060, s * .130, .055), (.050, .040, .040), .03, 2, HR)
    # flippers: the near one on the edge of the desk, the far one on the ground, hind ones flat behind
    B.line([(-.62, Y - .40, .02), (-.42, Y - .52, -.24), (-.18, Y - .47, -.385)], [.20, .155, .105], .07, 4)
    B.ball((.00, Y - .42, -.400), (.215, .115, .036), .06, 4, rot((0, 0, 1), 20))
    B.line([(-.62, Y + .38, .02), (-.44, Y + .50, -.24), (-.18, Y + .44, -.385)], [.20, .155, .105], .07, 4)
    B.ball((-.02, Y + .38, -.400), (.215, .115, .036), .06, 4, rot((0, 0, 1), -16))
    B.ball((-1.52, Y - .36, -1.04), (.30, .13, .055), .08, 4, rot((0, 0, 1), 35))
    B.ball((-1.62, Y + .30, -1.04), (.30, .13, .055), .08, 4, rot((0, 0, 1), -30))
    return B


@nb.njit(parallel=True, **J)
def field(P, out, A, L, HC, HR):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        d, who = body1(x, y, z, A)
        if abs(d) > .16:
            out[i] = d
            continue
        r, s = along1(x, y, z, L)
        # heavy rolls over neck and chest, they sag to the front
        front = sst(-.25, .35, (x - (L[0, 0] + (L[-1, 0]-L[0, 0])*s))*.7 - (z - (L[0, 2] + (L[-1, 2]-L[0, 2])*s))*.7)
        q = s*9.0 + .55*noise1(x*2.2, y*2.2, z*2.2, 1) + .25*noise1(x*5, y*5, z*5, 2) - .5*front
        f = q - np.floor(q)
        roll = np.sqrt(max(0., 1 - (2*f - 1)**2))
        w = sst(.12, .45, s)*sst(.99, .86, s)*(.35 + .65*sst(.35, .75, s))
        d -= w*(.052*roll - .036)*(1 if r > .1 else 0)
        # small folds and cracks of the hide
        k = noise1(x*7, y*7, z*11, 3)
        d -= .011*(1 - abs(k)*2.2) * sst(.98, .85, s)
        c1, c2, rr = cell1(x*21 + .5*k, y*21, z*30, 4)
        d -= .0060*sst(.0, .30, c2 - c1) - .004
        c3, c4, r3 = cell1(x*62, y*62, z*80, 5)
        d -= .0018*sst(0, .3, c4 - c3)
        b1, b2, rb = cell1(x*13, y*13, z*13, 6)                                # knobs on neck and shoulders of old bulls
        if rb > .45:
            d -= .013*sst(.42, .10, b1)*sst(.45, .75, s)*sst(1., .9, s)
        dx, dy, dz = x-HC[0], y-HC[1], z-HC[2]
        u = HR[0, 0]*dx + HR[1, 0]*dy + HR[2, 0]*dz
        v = HR[0, 1]*dx + HR[1, 1]*dy + HR[2, 1]*dz
        t = HR[0, 2]*dx + HR[1, 2]*dy + HR[2, 2]*dz
        if u > -.05 and u < .33 and abs(v) < .26 and abs(t) < .24:
            e = np.sqrt((u-.092)**2 + (abs(v)-.158)**2 + (t-.050)**2)            # eye
            d = smax(d, .0255 - e, .012)
            n = np.sqrt(((u-.225)/.6)**2 + ((abs(v)-.026)/1.4)**2 + ((t-.060)/.45)**2)   # nostrils, two slits
            d = smax(d, .012 - n, .006)
            pad = sst(.09, .14, u)*sst(.05, -.02, t)
            g = np.sin(v*150 + 2*noise1(u*20, v*20, t*20, 8))*np.sin(t*150)
            d -= pad*.0035*g
            d += .020*np.exp(-(v/.010)**2)*pad
        out[i] = d - .0008*noise1(x*130, y*130, z*130, 9)


@nb.njit(parallel=True, **J)
def ice(P, out):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        n = noise1(x*.9, y*.9, z*.9, 71)*.20 + noise1(x*2.3, y*2.3, z*2.3, 72)*.08
        side = 1.98 - abs(x) + n*.8*sst(.0, .8, y)
        back = 2.95 - y + n*1.2
        flo = z + 1.08 - .16*n - .20*sst(1.0, 2.1, abs(x))*sst(.3, 1.4, y) - .10*sst(2.2, 3., y)
        cei = 1.00 - z + n*sst(.0, .7, y) - .30*sst(1.2, 2.1, abs(x))
        d = smin(smin(side, back, .4), smin(flo, cei, .4), .25)
        d = min(min(d, 2.09 - abs(x)), min(min(3.45 - y, z + 1.17), 1.16 - z))
        c1, c2, rr = cell1(x*2.4 + .4*n, y*2.4, z*2.0, 73)                       # broken faces of blocks
        wall = sst(.02, .2, flo)
        d += wall*(.075*(rr - .5) + .05*sst(.08, .0, c2 - c1))
        k1, k2, r2 = cell1(x*9, y*9, z*7, 74)                                    # hollows that melting leaves
        d += wall*.030*(k1*k1 - .25) + .003*fbm1(x*24, y*24, z*24, 75, 3, .5)
        d -= (1 - wall)*(.02*noise1(x*4, y*6, 0., 76) + .006*noise1(x*14, y*18, 0., 77))
        d = min(d, min(min(2.112 - abs(x), 1.186 - abs(z)), 3.55 - y))
        out[i] = d if y > .055 else max(d, .055 - y)


@nb.njit(parallel=True, **J)
def deskf(P, out):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        r = .05*noise1(x*2.5, y*2.5, z*2.5, 81) + .018*noise1(x*8, y*8, z*8, 82)
        d = smax(smax(abs(x - .80) - .86, abs(y - 1.55) - .52, .05) + r + .10*sst(-.50, -1.0, z), max(z + .430 - .003*noise1(x*7, y*7, 0., 83), -(z + 1.3)), .035)
        c1, c2, rr = cell1(x*3.1, y*3.1, z*3.1, 84)
        d += (.035*(rr - .5) + .012*sst(.05, 0., c2 - c1))*sst(-.43, -.48, z)
        out[i] = d + .002*fbm1(x*30, y*30, z*30, 85, 3, .5)


if __name__ == "__main__":
    if not arg or "body" in arg:
        A = skeleton().table()
        L = catmull(SPINE, 8)
        V, F = mesh_sdf(field, (-2.05, .75, -1.2), (.45, 2.35, .85), hb, args=(A, L, HEAD, HR))
        V, F = parts(V, F, .02)
        M, N = smoother(V, F), normals(V, F)
        save("walrus_body", V=V, F=F, N=N, cav=.5 * cavity(V, F, 5, M, N) + .5 * cavity(V, F, 16, M, N), part=which(V, A))
    if not arg or "ice" in arg:
        for nm, f, lo, hi, h in (("room", ice, (-2.119, .04, -1.191), (2.119, 3.6, 1.191), hh), ("desk", deskf, (-.15, .9, -1.19), (1.8, 2.2, -.38), hb * 1.3)):
            V, F = mesh_sdf(f, lo, hi, h)
            V, F = parts(V, F, .002)
            M, N = smoother(V, F), normals(V, F)
            save(f"walrus_{nm}", V=V, F=F, N=N, cav=.5 * cavity(V, F, 5, M, N) + .5 * cavity(V, F, 20, M, N))
