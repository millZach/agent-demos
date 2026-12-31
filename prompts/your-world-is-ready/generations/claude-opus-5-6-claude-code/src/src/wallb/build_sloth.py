"""The sloth that hangs from its beam. ./W -p -m 2 -t 4 src/wallb/build_sloth.py"""
import sys
from sd import *
from sd import J, body1, fbm1, noise1, sst

# world of the room: beam along x at z .93, y 1.55. Head to the left (-x), feet to the right
Y = 1.55
BEAM = (.955, .075)                   # height of the middle, radius


# the head hangs head down: columns forward, left, up of the face
HC = np.array([-.625, Y - .13, .105])
_f = unit((-.80, -.58, .14))
_u = unit(np.array([.12, 0, -1.]) - _f * (_f @ np.array([.12, 0, -1.])))
HM = np.stack([_f, np.cross(_u, _f), _u], 1)


def skeleton():
    B = Body()
    # hammock of a body: rump right, back below, chest left
    B.line([(.92, Y, .22), (.72, Y, -.06), (.36, Y, -.22), (-.02, Y, -.17), (-.26, Y, -.01)], [.20, .275, .285, .245, .185], .05, 1)
    B.ball((.40, Y, -.02), (.36, .23, .17), .08, 1)                               # belly on top
    B.ball((-.08, Y - .17, -.02), (.17, .11, .15), .05, 2)                        # shoulders
    B.ball((-.08, Y + .17, -.02), (.17, .11, .15), .05, 2)
    # neck pushed forward, head
    B.line([(-.22, Y, -.03), (-.40, Y - .03, .02), (-.55, Y - .07, .08)], [.150, .112, .108], .05, 3)
    h = lambda *q: HC + HM @ np.array(q, float)
    B.ball(HC, (.138, .128, .124), .04, 4, HM)
    B.ball(h(.066, 0, -.008), (.080, .100, .088), .03, 4, HM)                     # flat broad face
    B.cone(h(.090, 0, -.022), h(.158, 0, -.026), .064, .044, .03, 4)              # short muzzle
    B.ball(h(.120, 0, -.052), (.060, .046, .026), .02, 4, HM)                     # chin
    # hind legs up to the beam
    for s in (-1, 1):
        y = Y + s * .15
        B.line([(.80, y, .10), (.98, y + s * .06, .34), (.88, y + s * .05, .60), (.84, y + s * .01, .80)], [.130, .100, .072, .050], .04, 5)
        B.line([(.84, y + s * .01, .80), (.82, y, .90), (.80, y, .955 + .06)], [.050, .046, .036], .02, 6)
    # far arm holds the beam, near arm types
    B.line([(-.06, Y + .22, .0), (.10, Y + .30, .30), (.02, Y + .24, .62), (-.02, Y + .16, .86)], [.095, .078, .060, .044], .04, 5)
    B.line([(-.02, Y + .16, .86), (-.03, Y + .15, .94), (-.04, Y + .14, 1.01)], [.044, .042, .034], .02, 6)
    B.line([(-.08, Y - .23, .0), (-.17, Y - .36, .31), (-.52, Y - .27, .465)], [.095, .074, .054], .04, 5)
    B.line([(-.52, Y - .27, .465), (-.66, Y - .24, .475), (-.75, Y - .22, .485)], [.054, .048, .036], .02, 6)
    return B


@nb.njit(parallel=True, **J)
def field(P, out, A):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        out[i] = body1(x, y, z, A)[0] + .010*noise1(x*6, y*6, z*6, 1) + .003*noise1(x*22, y*22, z*22, 2)


if __name__ == "__main__":
    A = skeleton().table()
    V, F = mesh_sdf(field, (-.95, .85, -.65), (1.4, 2.25, 1.15), .012, args=(A,))
    V, F = parts(V, F, .01)
    save("sloth_body", V=V, F=F, N=normals(V, F), part=which(V, A))
