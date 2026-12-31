"""The pangolin's body under its scales. ./W -p -m 2 -t 4 src/wallb/build_pangolin.py [h=.008]"""
import sys
from sd import *
from sd import J, body1, cell1, noise1, sst

opt = dict(a.split("=") for a in sys.argv[1:] if "=" in a)
hb = float(opt.get("h", .008))
from build_pangolin_lines import HEAD, HR, SPINE, SRAD, Y


def skeleton():
    B = Body()
    B.line(SPINE, SRAD * .97, .05, 1, 8)
    B.ball((-.70, Y, -.22), (.34, .33, .42), .10, 2)                         # belly
    B.line([(-.18, Y - .01, .195), HEAD, HEAD + HR @ (.15, 0, -.005), HEAD + HR @ (.275, 0, -.012)], [.115, .088, .050, .026], .04, 3)
    for s in (-1, 1):
        B.line([(-.42, Y + s * .25, .10), (-.22, Y + s * .34, -.16), (.06, Y + s * .22, -.335)], [.150, .105, .072], .05, 4)
        B.ball((.12, Y + s * .19, -.350), (.075, .060, .042), .03, 4)
        B.line([(-.78, Y + s * .26, -.62), (-.46, Y + s * .34, -.70), (-.40, Y + s * .32, -1.02)], [.20, .155, .110], .06, 5)
        B.ball((-.30, Y + s * .32, -1.10), (.14, .085, .055), .04, 5)
    return B


@nb.njit(parallel=True, **J)
def field(P, out, A):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        d, who = body1(x, y, z, A)
        k = noise1(x*9, y*9, z*13, 3)
        d -= .006*(1 - abs(k)*2.2)
        c1, c2, r = cell1(x*55, y*55, z*55, 5)
        out[i] = d - .0016*sst(0, .3, c2 - c1)


if __name__ == "__main__":
    A = skeleton().table()
    V, F = mesh_sdf(field, (-1.6, .8, -1.2), (.7, 2.3, .75), hb, args=(A,))
    V, F = parts(V, F, .02)
    M, N = smoother(V, F), normals(V, F)
    save("pangolin_body", V=V, F=F, N=N, cav=cavity(V, F, 5, M, N), part=which(V, A))
