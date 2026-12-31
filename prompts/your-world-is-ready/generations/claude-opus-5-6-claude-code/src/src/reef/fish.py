"""The school: 150 silver fish of our own kind, 9 to 12 cm. They come from behind the reef, shoot at the camera, turn along the glass. fish.put(sc, t, q)"""
import math

import bpy
import numpy as np

from common import film
from reef import place as pl
from reef import water
from reef.bl import data, material, mesh, ss

COUNT = 150
GLASS = -2.6
GONE = {24, 25, 30, 38, 43, 45, 58, 60, 78, 101, 107, 126, 140, 141, 145, 147}       # they crossed the right reef at 18.2 and looked stuck to it; taken out for the whole film. 141 swam along the edge of the back at 18.0 for ten pictures, as if stuck to it


def paths():
    """for every fish its own way: a line of points in time. The clap at 17.25 scares them"""
    rng = np.random.default_rng(77)
    n = COUNT
    # rest: a loose cloud over the reef, behind the shell, right of the middle
    P0 = np.stack([rng.normal(2.75, .55, n), rng.normal(2.5, .60, n), rng.normal(.72, .24, n)], 1)
    # where each would hit the glass if nothing were there: spread over the opening, the middle stays free for the animal
    a = rng.uniform(0, 2*np.pi, n); r = np.sqrt(rng.uniform(.03, 1, n))
    P1 = np.stack([.10 + 1.02*r*np.cos(a), np.full(n, -1.7), .20 + .60*r*np.sin(a)], 1)
    low = P1[:, 2] < .10                                             # nobody swims in front of the animal
    P1[:, 2] = np.where(low, .16 + .55*np.abs(P1[:, 2] - .10), P1[:, 2])
    lag = rng.normal(0, .085, n) + .05*np.linalg.norm(P1[:, [0, 2]], axis=1)
    L = np.exp(rng.normal(np.log(.105), .10, n)).clip(.085, .125)
    one = np.random.default_rng(78)
    L = .104*one.uniform(.75, 1.25, n)                              # young ones and old ones
    return P0, P1, lag, L, rng.uniform(0, 6.28, n), rng.normal(0, 1, (n, 3)), rng.uniform(.012, .22, n)


def each():
    """what makes every fish its own: roll, bend of the body, strength of the beat, height of the body, shade"""
    one = np.random.default_rng(79)
    n = COUNT
    return one.normal(0, .34, n).clip(-.8, .8), one.normal(0, .17, n).clip(-.36, .36), one.uniform(.6, 2.1, n), one.uniform(.86, 1.15, n), one.random(n)


_apart = {}


def apart(p, L):
    """a small shift for every fish (in the picture, as a slope from the camera), so that at 18.2 no two of them cross and look like one with two tails.
    One fixed value per fish, so their ways stay smooth"""
    cam = film.cam("reef", 18.2)[0]
    d = p[:, 1] - cam[1]
    ok = (d > .5) & (np.abs(p[:, 0] - cam[0])/np.maximum(d, .1) < .8)
    q = np.stack([(p[:, 0] - cam[0]), (p[:, 2] - cam[2])*2.6], 1)/np.maximum(d, .3)[:, None]      # a fish is long and low: heights count more
    q0, size = q.copy(), .56*L/np.maximum(d, .3)
    tie = np.random.default_rng(80).normal(0, 1e-3, q.shape)
    for _ in range(160):
        D = q[:, None] - q[None] + tie[:, None] - tie[None]
        l = np.linalg.norm(D, axis=2) + 1e-9
        lap = np.maximum((size[:, None] + size[None])*1.06 - l, 0)*ok[:, None]*ok[None]
        np.fill_diagonal(lap, 0)
        q += .22*(lap[..., None]*D/l[..., None]).sum(1).clip(-.03, .03)
        u, v = (q[:, 0] - .125)/.200, (q[:, 1]/2.6 - .068)/.155                                   # and nobody is pushed into the arms
        r = np.hypot(u, v) + 1e-9
        g = np.maximum(1/r, 1)
        q[:, 0] += u*(g - 1)*.200*ok; q[:, 1] += v*(g - 1)*.155*2.6*ok
    q[22, 0] -= .06                                                  # half out of the picture, its tail lay on the head of 71
    q[141, 0] -= .035                                                # its tail met the end of the mantle
    return (q - q0)*[1, 1/2.6]


def picture(t=18.2):
    """where the school stands in the picture at 18.2 and which way it looks: worked out for that one second (too fast for a film, see track)"""
    P0, P1, lag, L, ph, jit, depth = paths()
    if not _apart:
        _apart["q"] = np.zeros((COUNT, 2))
        _apart["q"] = apart(picture(18.2)[0], L)
    def pos(t):
        s = (t - lag)[:, None]
        idle = P0 + .05*np.stack([np.sin(s[:, 0]*1.1 + ph), np.cos(s[:, 0]*.9 + ph), .4*np.sin(s[:, 0]*1.7 + ph)], 1) + np.array([-.10, .0, 0])*(s - 17)
        k = np.clip((s - 17.32) / .86, 0, None)
        go = np.clip(k, 0, 1.4)**1.55                                                  # they shoot off
        A = P0*(1 - go) + P1*go
        A[:, 2] += (.10*np.sin(np.pi*np.clip(k[:, 0], 0, 1)))*jit[:, 2]*.6
        A[:, 0] += .06*np.sin(np.pi*np.clip(k[:, 0], 0, 1))*jit[:, 0]
        # turn: the way towards the glass fades out, the way to the left grows
        wall = GLASS + .085 + depth
        y = A[:, 1]
        near = wall + .42
        q = np.maximum(near - y, 0)
        y2 = np.where(y < near, wall + .42*np.exp(-q/.42), y)
        left = np.maximum(near - y, 0)
        A[:, 0] = A[:, 0] - 1.05*left - .25*left**2
        # at the left wall of the box they bend back into the depth
        e = np.maximum(-1.45 - A[:, 0], 0)
        A[:, 0] = np.where(e > 0, -1.45 - .45*(1 - np.exp(-e/.45)), A[:, 0])
        A[:, 1] = y2 + .75*np.maximum(e - .25, 0)**1.15
        w = ss(17.22, 17.42, s)
        A = idle*(1 - w) + A*w
        # nobody swims across the open arms in the picture: a hole in the school around them, seen from the camera
        k = float(ss(17.70, 18.05, t)*(1 - ss(18.40, 18.75, t)))
        if k > 0:
            cam = film.cam("reef", t)[0]
            d = np.maximum(A[:, 1] - cam[1], .3)
            u, v = ((A[:, 0] - cam[0])/d - .125)/.195, ((A[:, 2] - cam[2])/d - .068)/.150
            r = np.hypot(u, v) + 1e-6
            g = ((1 + r**3)**(1/3)/r - 1)*k
            A[:, 0] += u*g*.195*d; A[:, 2] += v*g*.150*d
        k = float(ss(17.45, 18.05, t))
        if k > 0:
            d = np.maximum(A[:, 1] - film.cam("reef", t)[0][1], .3)
            A[:, 0] += _apart["q"][:, 0]*d*k; A[:, 2] += _apart["q"][:, 1]*d*k
        return A
    p = pos(t); v = (pos(t + .006) - pos(t - .006)) / .012
    return p, v, L, ph, jit


BURST, CRUISE = 3.1, 2.3                           # metres a second: the start away from the clap, and what is left of it later. More would not be a fish of 10 cm
RATE = 60


def track():
    """the way of every fish, one sample for every sixtieth of a second from 15 to 19.5 [n, COUNT, 3]. It hangs on the picture of 18.2: from there back to where each stood when the
    shell clapped, and on into the turn. Copied from sardines: they stand loosely, one beat now and then; at the clap everybody snaps round (C start) and shoots off, the wave of fright
    runs through the school in .1 s; at the glass the front ones turn first and the turn runs back through the others"""
    if "P" in _track:
        return _track["P"], _track["V"]
    p, v, L, ph, jit = picture()
    rng = np.random.default_rng(90)
    n = COUNT
    T = np.arange(round(14.9*RATE), round(19.6*RATE))/RATE
    f = v/np.maximum(np.linalg.norm(v, axis=1), 1e-6)[:, None]
    yaw = np.arctan2(f[:, 0], -f[:, 1])                              # 0 towards us, minus to the left
    pitch = np.arcsin(f[:, 2]).clip(-.22, .22)
    head = np.where(yaw < -1.0, np.radians(rng.uniform(-46, -26, n)), yaw)       # which way it shot off
    omega = rng.uniform(5.4, 7.0, n)
    left = np.radians(rng.uniform(-101, -88, n))
    speed = CRUISE*rng.uniform(.90, 1.08, n)
    # when it turns: those that are turning in the picture began before; the others when the glass comes near, or when the turn has run back to them
    wall = GLASS + .10 + .8*rng.uniform(.012, .22, n)
    glass = 18.2 + (p[:, 1] - wall - speed/omega*(1 - np.sin(np.abs(head))))/np.maximum(speed*np.cos(head), .4)
    t0 = np.clip(glass, 18.21, 18.40 + .05*(p[:, 1] + 1.7).clip(0, 2) + rng.uniform(0, .05, n))
    now = np.where(yaw < -1.0, np.maximum(yaw, left + .02), yaw)
    t0 = np.where(yaw < -1.0, 18.2 - (head - now)/omega, t0)
    # fright: starts at the shell, 1 m = .02 s, and a little chance
    fright = 17.285 + rng.uniform(0, .085, n)
    rest = np.radians(rng.normal(-62, 24, n))                         # how it stood before
    k = lambda a, b: ss(a, b, T[:, None])
    turn = np.clip((T[:, None] - t0)*omega/np.maximum(head - left, .1), 0, 1); turn = turn*turn*(3 - 2*turn)*.6 + turn*.4
    y = rest + (head - rest)*k(fright, fright + .09) + (left - head)*turn
    y += .06*np.sin(2*np.pi*.8*T[:, None] + ph)*k(fright, fright + .3) + .22*np.sin(2*np.pi*.23*T[:, None] + ph)*(1 - k(fright, fright + .09))
    y += (now - np.array([np.interp(18.2, T, y[:, i]) for i in range(n)]))*np.exp(-((T[:, None] - 18.2)/.16)**2)
    pi = pitch*np.exp(-((T[:, None] - 18.2)/.35)**2) + .05*np.sin(2*np.pi*.5*T[:, None] + 2*ph)
    idle = .055 + .05*(.5 + .5*np.sin(2*np.pi*.4*T[:, None] + 3*ph))**2
    go = k(fright + .02, fright + .16)
    sp = idle*(1 - go) + go*(speed + (BURST - CRUISE)*np.exp(-np.maximum(T[:, None] - fright - .16, 0)/.30))
    sp = sp*(1 - .16*turn*(1 - turn)*4)                               # slower in the curve
    d = np.stack([np.sin(y)*np.cos(pi), -np.cos(y)*np.cos(pi), np.sin(pi)], -1)
    w = d*sp[..., None]/RATE
    c = np.cumsum(w, 0) - w/2
    P = c - np.array([[np.interp(18.2, T, c[:, i, j]) for j in range(3)] for i in range(n)]) + p
    P += lift(P, T)
    P += unseen(P, T)
    # nobody swims across the arms in the picture: whoever comes from the right to the left goes over them
    cam = np.array([film.cam("reef", x)[0] for x in T])[:, None]
    dist = np.maximum(P[..., 1] - cam[..., 1], .25)
    u, q = ((P[..., 0] - cam[..., 0])/dist - .125)/.195, ((P[..., 2] - cam[..., 2])/dist - .068)/.150
    over = (1.12 + rng.uniform(0, 1, n)*.9*ss(18.15, 18.80, T)[:, None])*np.exp(-(u/.80)**2) - q      # each at its own height, so that they do not line up along the edge
    over = .5*(over + np.sqrt(over**2 + .03))*(P[..., 1] > cam[..., 1])*ss(17.35, 17.85, T)[:, None]*ss(.2, .6, dist)
    P[..., 2] += (over - np.array([np.interp(18.2, T, over[:, i]) for i in range(n)]))*.150*dist*np.exp(-np.maximum(T[:, None] - 18.75, 0)/.2)
    P[..., 2] = climb(P)
    # smooth once more over 5 pictures: a body of flesh has no corners in its way
    g = np.exp(-(np.arange(-6, 7)/2.2)**2/2); g /= g.sum()
    Q = np.pad(P, ((6, 6), (0, 0), (0, 0)), mode="edge")
    P = sum(q_*Q[i:i + len(P)] for i, q_ in enumerate(g))
    P = room(P, g)
    P, d, T = stay(P, d, T)
    V = np.gradient(P, axis=0)*RATE
    # where the nose points: the way it swims; whoever nearly stands points where it means to go and is only shifted by the others
    H = V + .40*d
    H[..., 2] = np.clip(H[..., 2], -STEEP*np.linalg.norm(H[..., :2], axis=2), STEEP*np.linalg.norm(H[..., :2], axis=2))
    H /= np.linalg.norm(H, axis=2, keepdims=True)
    Q = np.pad(H, ((6, 6), (0, 0), (0, 0)), mode="edge")
    H = sum(q_*Q[i:i + len(P)] for i, q_ in enumerate(g))
    _track.update(P=P, V=V, H=H, n0=round(14.9*RATE))
    return _track["P"], _track["V"]


def stay(P, d, T):
    """from 18.9 on, when the place is one room in the wall: the fright is over. They get slower, swing round at the left and circle over the desk. Every fish steers by itself:
    round the middle, along with its neighbours, away from whom it would touch, from the animal, the rocks and the glass. Worked out once and kept in cache/reef, so that all jobs have the same"""
    import hashlib
    import inspect
    import os
    from reef import animal, bl
    i0 = round(18.90*RATE) - round(T[0]*RATE)
    n1 = round(22.4*RATE)
    keep = np.array([i for i in range(COUNT) if i not in GONE])
    T2 = np.arange(round(T[0]*RATE), n1)/RATE
    h = hashlib.sha1(P[:i0 + 1].tobytes() + inspect.getsource(stay).encode() + inspect.getsource(animal.Pose.lines).encode() + inspect.getsource(animal.Pose.__init__).encode())
    p = f"{bl.CACHE}/school_{h.hexdigest()[:12]}.npz"
    if os.path.exists(p):
        q = np.load(p)
        return q["P"], q["d"], T2
    Q, D = np.empty((len(T2), COUNT, 3)), np.empty((len(T2), COUNT, 3))
    Q[:i0 + 1], D[:i0 + 1] = P[:i0 + 1], d[:i0 + 1]
    x = P[i0].copy(); v = (P[i0] - P[i0 - 1])*RATE
    s = np.linalg.norm(v, axis=1); f = v/np.maximum(s, 1e-6)[:, None]
    rng = np.random.default_rng(77)
    calm, ring, high = rng.uniform(.95, 1.30, COUNT), rng.uniform(.62, 1.12, COUNT), rng.uniform(.36, .92, COUNT)
    top, off, m = heights()
    body = None
    for i in range(i0 + 1, len(T2)):
        t = T2[i]
        if body is None or i % 6 == 0:
            po = animal.pose(t); body = np.concatenate([po.world_lines[:, ::24].reshape(-1, 3), po.world(po.sp[1][::12])])
        # round the desk: at the front to the left, at the left to the back
        q = (x[:, :2] - [-.05, -.50])/[1.45, 1.35]; r = np.maximum(np.linalg.norm(q, axis=1), 1e-3); e = q/r[:, None]
        w = np.stack([e[:, 1], -e[:, 0]], 1) - (1.4*np.clip(r - ring, -.6, .8))[:, None]*e
        w = np.concatenate([w, (.9*np.clip(high - x[:, 2] + .06*np.sin(1.7*t + 5*ring), -.4, .4))[:, None]], 1)
        # neighbours
        a = x[:, None] - x[None]; l = np.linalg.norm(a, axis=2) + 9*np.eye(COUNT) + 9*~np.isin(np.arange(COUNT), keep)[None]
        near = np.clip(1 - l/.17, 0, 1)
        w += 5.0*(near[..., None]*a/l[..., None]).sum(1)
        along = np.exp(-(l/.30)**2); w += .8*(along[..., None]*(f[None] - f[:, None])).sum(1)/np.maximum(along.sum(1), 1)[:, None]
        # the animal
        a = x[:, None] - body[None]; l = np.linalg.norm(a, axis=2); j = l.argmin(1); l = l[np.arange(COUNT), j]
        w += (4.0*np.clip(1 - l/.42, 0, 1))[:, None]*a[np.arange(COUNT), j]/l[:, None]
        # rocks below, the glass in front, the sides, the surface of the room
        for ahead in (.0, .15, .35):
            c = np.floor((x[:, :2] + f[:, :2]*ahead)/.05).astype(int) - off; ok = ((c >= 0) & (c < m)).all(1)
            g = np.where(ok, top[c[:, 0].clip(0, m[0] - 1), c[:, 1].clip(0, m[1] - 1)], -9)
            w[:, 2] += 3*np.clip((g + .20 - x[:, 2])/.2, 0, 1.5)
        w[:, 1] += 6*np.clip((-2.20 - x[:, 1])/.2, 0, 1.5)
        w[:, 0] += 3*np.clip((-1.80 - x[:, 0])/.3, 0, 1.5) - 3*np.clip((x[:, 0] - 1.80)/.3, 0, 1.5)
        w[:, 2] -= 3*np.clip((x[:, 2] - 1.0)/.15, 0, 1.5)
        w[:, 2] = np.clip(w[:, 2], -.45*np.linalg.norm(w[:, :2], axis=1) - .05, .45*np.linalg.norm(w[:, :2], axis=1) + .05)
        k = float(ss(18.90, 19.25, t))
        w = w/np.maximum(np.linalg.norm(w, axis=1), 1e-6)[:, None]
        g = f + (w - f)*min(3.6/RATE, 1)*k*np.minimum(1.6/np.maximum(s, .8), 1.3)[:, None]*1.25
        f = g/np.linalg.norm(g, axis=1)[:, None]
        s = s + (calm*(1 + .12*np.sin(2.3*t + 7*ring)) - s)*1.7/RATE*k
        x = x + f*s[:, None]/RATE
        Q[i], D[i] = x, f
    tmp = f"{p}.{os.getpid()}.npz"
    np.savez(tmp, P=Q, d=D); os.replace(tmp, p)
    return Q, D, T2


_track = {}
STEEP = .50                                                            # sardines swim nearly level: never steeper than 27 degrees


def climb(P):
    """the heights, changed as little as possible so that nobody climbs or dives steeper than STEEP: the middle between the lowest line above and the highest line below that are flat enough"""
    s = np.linalg.norm(np.diff(P[..., :2], axis=0), axis=2)
    s = np.vstack([np.zeros(P.shape[1]), np.cumsum(s, 0)])
    out = np.empty(P.shape[:2])
    for i in range(P.shape[1]):
        z, far = P[:, i, 2], STEEP*.9*np.abs(s[:, i, None] - s[None, :, i])
        out[:, i] = ((z[None] + far).min(1) + (z[None] - far).max(1))/2
    return out


def room(P, g):
    """they keep a little distance: 5 cm sideways and up, 11 cm from nose to tail"""
    from reef import fast
    keep = ~np.isin(np.arange(COUNT), list(GONE))
    push = np.empty_like(P)
    for it in range(40):
        V = np.gradient(P, axis=0)
        if fast.crowd(P, V/np.maximum(np.linalg.norm(V, axis=2, keepdims=True), 1e-9), keep, .050, push) < .010:
            break
        Q = np.pad(push, ((6, 6), (0, 0), (0, 0)), mode="edge")
        P = P + sum(q*Q[i:i + len(P)] for i, q in enumerate(g))
    return P


def unseen(P, T):
    """until the clap nobody swims through the picture: whoever would, stands higher, above its upper edge"""
    out = np.zeros_like(P)
    x = (1 - ss(17.32, 18.12, T))                                     # they come down with the burst, not while they stand
    for i in range(0, len(T), 4):
        if not 15.7 < T[i] < 17.06:
            continue
        pos, at, _ = film.cam("reef", T[i]); f = at - pos; f = f/np.linalg.norm(f)
        r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f)
        v = P[i] + out[i] - pos; z = v @ f
        side, high = np.abs(v @ r)/np.maximum(z, .05)/film.HALF, (v @ u)/np.maximum(z, .05)/film.HALF*16/9
        k = (z > .05) & (side < 1.12) & (high > -1.2) & (high < 1.12)
        more = np.where(k, (1.16 - high)*np.maximum(z, .05)*film.HALF*9/16/max(u[2], .4), 0)
        out[..., 2] += x[:, None]*more
    return out


def heights():
    """how high the rocks reach, in columns of 5 cm, 10 cm around each: table, first column, size"""
    R = np.vstack([data("rock_" + k)["V"][::9] for k in ("right", "left", "desk")]).astype(float)
    c = 4                                                              # columns of 4 cm: the highest rock in each, and the lowest
    cell = np.floor(R[:, :2]/.05).astype(int); off = cell.min(0); cell -= off; m = cell.max(0) + 1
    top = np.full(m, -9.0); np.maximum.at(top, (cell[:, 0], cell[:, 1]), R[:, 2])
    big = top.copy()
    for a in range(-2, 3):
        for b in range(-2, 3):
            big = np.maximum(big, np.roll(np.roll(top, a, 0), b, 1))   # 10 cm around
    return big, off, m


def lift(P, T):
    """whoever would swim through the rocks comes from higher up. One number per fish, nothing at 18.2"""
    big, off, m = heights()
    i0 = round(15.5*RATE) - round(14.9*RATE)
    q = np.floor(P[..., :2]/.05).astype(int) - off
    ok = ((q >= 0) & (q < m)).all(-1)
    h = np.where(ok, big[q[..., 0].clip(0, m[0] - 1), q[..., 1].clip(0, m[1] - 1)], -9.0) + .07
    x = ((18.2 - T)/.85).clip(0, 1); x = (x*x*(3 - 2*x))[:, None]
    need = np.where(x > .12, (h - P[..., 2])/np.maximum(x, .12), 0)[i0:]
    A = np.maximum(need.max(0), 0).clip(0, 1.2)
    out = np.zeros_like(P); out[..., 2] = A*x
    return out


def where(t):
    """places, speeds, how much the speed changes, lengths, phases"""
    P, V = track()
    _, _, L, ph, jit = _track.setdefault("rest", picture())
    x = t*RATE - _track["n0"]; i = int(np.clip(math.floor(x), 1, len(P) - 3)); u = x - i
    def at(A, i, u):
        w = [(1 - u)**3/6, (3*u**3 - 6*u*u + 4)/6, (-3*u**3 + 3*u*u + 3*u + 1)/6, u**3/6]
        return sum(q*A[i - 1 + j] for j, q in enumerate(w))
    return at(P, i, u), at(V, i, u), (at(V, min(i + 3, len(P) - 3), u) - at(V, max(i - 3, 1), u)), L, ph, jit


def heading(t):
    """where every nose points (unit vectors)"""
    track()
    H = _track["H"]
    x = t*RATE - _track["n0"]; i = int(np.clip(math.floor(x), 1, len(H) - 3)); u = x - i
    w = [(1 - u)**3/6, (3*u**3 - 6*u*u + 4)/6, (-3*u**3 + 3*u*u + 3*u + 1)/6, u**3/6]
    f = sum(q*H[i - 1 + j] for j, q in enumerate(w))
    return f/np.linalg.norm(f, axis=1, keepdims=True)


KEEP = np.array([i for i in range(COUNT) if i not in GONE])
_v = {}


def body():
    if not _v:
        d = data("fish")
        V, A = d["V"].astype(float), d["aux"]
        tail = (A[:, 2] > .5) & (A[:, 2] < 1.5) & (V[:, 0] < -.31)      # a larger fork, clearly to be seen
        V[tail] = [-.33, 0, 0] + (V[tail] - [-.33, 0, 0])*[1.22, 1, 1.22]
        _v.update(V=V, F=d["F"], A=A)
    return _v["V"], _v["F"], _v["A"]


def beats(sp):
    """how often a fish beats its tail at this speed (per second)"""
    return 3.2 + np.minimum(sp, 4)*2.0


_run = {}


def turns(t):
    """tail beats of every fish since second 15: the sum of its beats, so that a fish that gets faster beats faster and never backwards. Kept every sixtieth"""
    n0 = 15*60
    if not _run:
        T = np.arange(n0, 1343)/60
        sp = np.array([np.linalg.norm(where(min(x, 22.2))[1], axis=1) for x in T[::3]])
        sp = np.array([np.interp(T, T[::3], sp[:, i]) for i in range(COUNT)]).T
        b = beats(sp)
        _run["b"] = np.vstack([np.zeros(COUNT), np.cumsum((b[1:] + b[:-1])/2/60, 0)])
    x = np.clip(t*60 - n0, 0, len(_run["b"]) - 1.001); i = int(x); f = x - i
    return _run["b"][i]*(1 - f) + _run["b"][i + 1]*f


def points(t):
    from reef import fast
    V0 = body()[0]
    roll, bend, strong, high, shade = each()
    p, v, acc, L, ph, jit = where(t)
    sp = np.linalg.norm(v, axis=1)
    f = heading(t)
    n = len(p)
    up = np.tile([0., 0, 1], (n, 1)) + .16*jit
    side_acc = acc - f*np.einsum("ij,ij->i", acc, f)[:, None]                        # they lean into the turn
    up += side_acc*.10
    lean = np.cross(f, up); lean /= np.maximum(np.linalg.norm(lean, axis=1, keepdims=True), 1e-9)
    up += lean*np.tan(roll)[:, None]
    y = np.cross(up, f); y /= np.maximum(np.linalg.norm(y, axis=1, keepdims=True), 1e-9)
    z = np.cross(f, y)
    curve = np.clip(np.einsum("ij,ij->i", side_acc, y)/np.maximum(sp, .3)*.055, -.10, .10) + .28*bend
    beat = 2*np.pi*(turns(t) + ph)
    am = (.020 + .006*np.minimum(sp, 3))*(.6 + .4*strong)
    k = KEEP
    out = np.empty((len(k)*len(V0), 3), np.float32)
    fast.school(V0, p[k], f[k], y[k], z[k], L[k], high[k], am[k], beat[k], curve[k], out)
    return out


def put(sc, t, q="draft"):
    from common import move
    V0, F0, A0 = body()
    m, n = len(V0), len(KEEP)
    shade, (L, _, jit) = each()[4], where(16.7)[3:]
    rnd = np.stack([shade, (jit[:, 0] + 3)/6, L*8, np.ones(COUNT)], 1)[KEEP]
    F = (F0[None] + (np.arange(n)*m)[:, None, None]).reshape(-1, 4)
    ob = mesh("SCHOOL", np.zeros((n*m, 3)), F, fish_material(), {"aux": np.tile(A0, (n, 1)), "rnd": np.repeat(rnd, m, 0), "rest": np.tile(V0, (n, 1))})
    move.pts(ob, points)


def fish_material():
    m, n = material("FISH")
    a = n.node("ShaderNodeAttribute", attribute_name="aux")
    s, h, kind = n.sep(a.outputs["Vector"])
    rn = n.sep(n.node("ShaderNodeAttribute", attribute_name="rnd").outputs["Vector"])
    p = n.attr("rest", "Vector")
    q = n.sep(p)
    # scales: a brick like net on the flank, every scale a little mirror of its own
    sv = n.comb(n.math("MULTIPLY", q[0], 62), n.math("MULTIPLY", q[2], 74), 0)
    v = n.node("ShaderNodeTexVoronoi", feature="F1", voronoi_dimensions="2D"); n.put(v.inputs["Vector"], sv); n.put(v.inputs["Scale"], 1.0); n.put(v.inputs["Randomness"], .28)
    cr = n.sep(v.outputs["Color"])
    back = n.ramp(n.math("ADD", h, n.math("MULTIPLY", n.math("SUBTRACT", rn[0], .5), .16)), .20, .52)      # the dark back begins above the middle, a little different on each
    col = n.mix((.80, .82, .80), n.mix((.022, .038, .034), (.050, .060, .034), rn[0]), back)
    band = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", h, .24)), .16, .05), n.ramp(s, .2, .3))     # the bright line along the side
    col = n.mix(col, (.93, .95, .95), n.math("MULTIPLY", band, .8))
    col = n.mix(col, (.40, .46, .36), n.math("MULTIPLY", n.ramp(v.outputs["Distance"], .35, .62), n.math("MULTIPLY_ADD", back, -.12, .22)))
    pepper = n.math("MULTIPLY", n.ramp(n.noise(p, 95, 3), .55, .65), n.ramp(h, .15, .6))
    col = n.mix(col, (.05, .06, .045), n.math("MULTIPLY", pepper, .55))
    nor = n.node("ShaderNodeNewGeometry").outputs["Normal"]
    tilt = n.vec("NORMALIZE", n.vec("ADD", n.bump(n.math("MULTIPLY", v.outputs["Distance"], -1), .0008, .5), n.vec("SCALE", n.vec("SUBTRACT", v.outputs["Color"], (.5, .5, .5)), scale=.16)))
    metal = n.math("MULTIPLY", n.ramp(h, .48, .18), .88)
    b = n.principled(Base_Color=col, Metallic=metal, Roughness=n.math("MULTIPLY_ADD", cr[1], .12, .17), IOR=1.35, Normal=tilt)
    n.put(b.inputs["Thin Film Thickness"], n.math("MULTIPLY_ADD", h, 120, 330)); n.put(b.inputs["Thin Film IOR"], 1.38)
    s1 = water.finish(n, b, False)
    # fins: clear skin with rays
    ray = n.ramp(n.math("SINE", n.math("MULTIPLY", h, 95)), .1, .9)
    fb = n.principled(Base_Color=n.mix((.34, .35, .27), (.10, .11, .08), ray), Roughness=.35, IOR=1.2)
    s2 = water.finish(n, fb, False)
    fx = n.node("ShaderNodeMixShader"); n.put(fx.inputs[0], n.math("MULTIPLY_ADD", ray, .30, n.math("MULTIPLY_ADD", s, -.10, .62)))
    n.nt.links.new(n.node("ShaderNodeBsdfTransparent").outputs[0], fx.inputs[1]); n.nt.links.new(s2.outputs[0], fx.inputs[2])
    # eye: silver ring, black pupil
    eb = n.principled(Base_Color=n.mix((.004, .004, .005), (.72, .72, .60), n.ramp(s, .50, .56)), Metallic=n.math("MULTIPLY", n.ramp(s, .50, .56), .7), Roughness=.2, IOR=1.4)
    s3 = water.finish(n, eb, False)
    x1 = n.node("ShaderNodeMixShader"); n.put(x1.inputs[0], n.math("GREATER_THAN", kind, .5)); n.nt.links.new(s1.outputs[0], x1.inputs[1]); n.nt.links.new(fx.outputs[0], x1.inputs[2])
    x2 = n.node("ShaderNodeMixShader"); n.put(x2.inputs[0], n.math("GREATER_THAN", kind, 1.5)); n.nt.links.new(x1.outputs[0], x2.inputs[1]); n.nt.links.new(s3.outputs[0], x2.inputs[2])
    n.out(x2)
    return m
