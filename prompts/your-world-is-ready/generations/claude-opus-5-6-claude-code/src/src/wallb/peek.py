"""Quick look at a distance field without Blender: ./W -p -m 1 -t 4 src/wallb/peek.py  (used by the builders with `peek`)"""
from sd import *
from sd import J


def peek(f, args, name, x0, x1, z0, z1, y0, y1, w=700, eye=(0, -13.5, -2.4), light=(-.35, -.55, .85), lip=.7):
    """parallel view from the film's direction, shaded by one light and the hollows"""
    from PIL import Image
    d = -unit(np.array(eye, float))
    r = unit(np.cross(d, (0, 0, 1))); u = np.cross(r, d)
    h = int(w * (z1 - z0) / (x1 - x0))
    X, Z = np.meshgrid(np.linspace(x0, x1, w), np.linspace(z1, z0, h))
    c = np.array([0, (y0 + y1) / 2, 0])
    P = (X.ravel()[:, None] * np.array([1., 0, 0]) + Z.ravel()[:, None] * u / u[2] + c)
    P = P + d * ((y0 - P[:, 1]) / d[1])[:, None]
    t, live = np.zeros(len(P)), np.arange(len(P))
    hit = np.zeros(len(P), bool)
    for _ in range(160):
        o = np.empty(len(live)); f(np.ascontiguousarray(P[live] + d * t[live][:, None]), o, *args)
        done = o < .0008
        hit[live[done]] = True
        t[live] += np.maximum(o, .0004) * lip
        live = live[~done & (t[live] < (y1 - y0) * 1.05)]
        if not len(live):
            break
    q = P + d * t[:, None]
    e = .0025
    N = np.zeros_like(q)
    for k in range(3):
        s = np.zeros(3); s[k] = e
        a, b = np.empty(len(q)), np.empty(len(q))
        f(q + s, a, *args); f(q - s, b, *args)
        N[:, k] = a - b
    N = unit(N)
    ao = np.ones(len(q))
    for s in (.02, .05, .10):
        a = np.empty(len(q)); f(q + N * s, a, *args)
        ao *= np.clip(.35 + .65 * a / s, 0, 1)
    L = unit(np.array(light))
    sh = np.ones(len(q))
    for s in np.linspace(.02, .5, 14):
        a = np.empty(len(q)); f(q + N * .006 + L * s, a, *args)
        sh = np.minimum(sh, np.clip(.5 + a / (.10 * s), 0, 1))
    c = (.75 * np.clip(N @ L, 0, 1) * sh + .25 * (N[:, 2] * .3 + .7)) * ao
    c = np.where(hit, c, .12)
    Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).reshape(h, w).astype(np.uint8)).save(f"/root/worlds/out/wallb/{name}.jpg", quality=92)
    print("peek", name, w, h, flush=True)
