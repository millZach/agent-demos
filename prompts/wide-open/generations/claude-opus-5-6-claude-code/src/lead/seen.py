"""Which seats are in our picture, and when. python lead/seen.py     prints spans per seat (seconds) for room/scene.py: any joint, 30 cm round it, inside the picture (6 % margin)"""
import sys, math, numpy as np
sys.path[:0] = ["src", "people"]; import eyes, cast, body
def seen(k, t):
    e = eyes.eye(t); m = np.linalg.inv(np.array(e["m"], float)); W = cast.world(k, t); p = cast.person(k)
    J = np.array([W[i][:3, :3] @ p.J[b] + W[i][:3, 3] for i, b in enumerate(body.BONES)])
    q = (m[:3, :3] @ J.T).T + m[:3, 3]; f = .5 / math.tan(math.radians(e["hfov"]) / 2); r = .34; ok = False
    for x, y, z in q:
        if -z > .05 and abs(x) * f / -z < .56 + f * r / -z and abs(y) * f * 16 / 9 / -z < .56 + f * 16 / 9 * r / -z:
            ok = True
    return ok
for a, b in ((1.6, 21.4), (58.0, 70.0)):
    T = np.arange(a, b + .01, .1)
    for k in cast.SEATS:
        s = [seen(k, float(t)) for t in T]; spans = []; on = None
        for t, v in zip(T, s):
            if v and on is None: on = t
            if not v and on is not None: spans.append((round(on, 1), round(t, 1))); on = None
        if on is not None: spans.append((round(on, 1), round(b, 1)))
        print(k, spans)
