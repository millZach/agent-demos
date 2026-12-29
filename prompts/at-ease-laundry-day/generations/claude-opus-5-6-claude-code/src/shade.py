"""Where the edge of the cloud's shadow lies. land.weather mixes it from 12 m to -9000 m, so it crossed the village at kilometres a second:
the sun went off (0:13.4) and on (0:49.9) like a switch. Here the edge walks over the village in about 1.3 seconds and only then runs away."""
import math
#        second, edge (m along (-.35, .94); the village lies at -40 to -290), width of the soft edge (m)
AWAY = [(13.0, 12., 70.), (13.25, -45., 80.), (13.8, -110., 105.), (14.6, -215., 120.), (15.4, -420., 160.), (16.4, -1300., 250.), (17.5, -9000., 300.)]
BACK = [(47.6, -9000., 300.), (48.3, -1600., 280.), (48.8, -620., 240.), (49.2, -330., 210.), (49.9, -190., 200.), (50.7, -60., 200.), (51.6, 220., 260.), (52.6, 2500., 400.)]


def smooth(T, V, t):                                                       # monotone cubic: no overshoot, no kinks
    if t <= T[0]: return V[0]
    if t >= T[-1]: return V[-1]
    d = [(V[i + 1] - V[i]) / (T[i + 1] - T[i]) for i in range(len(T) - 1)]
    m = [0.] + [0. if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [0.]
    i = max(k for k in range(len(T) - 1) if T[k] <= t); h = T[i + 1] - T[i]; u = (t - T[i]) / h
    return (2*u**3 - 3*u*u + 1) * V[i] + (u**3 - 2*u*u + u) * h * m[i] + (3*u*u - 2*u**3) * V[i + 1] + (u**3 - u*u) * h * m[i + 1]


def edge(t):
    for K in (AWAY, BACK):
        if K[0][0] < t < K[-1][0]:
            T = [k[0] for k in K]; f = lambda v: math.asinh(v / 200.)       # even in metres near the village, even in powers far away
            return 200. * math.sinh(smooth(T, [f(k[1]) for k in K], t)), smooth(T, [k[2] for k in K], t)


def put(t):
    import bpy
    e = edge(t)
    if e:
        n = bpy.data.materials['LAND_cloudshadow'].node_tree.nodes
        n['front'].outputs[0].default_value, n['soft'].outputs[0].default_value = e


if __name__ == '__main__':
    for K in (AWAY, BACK):
        t = K[0][0] + 1e-6
        while t < K[-1][0]: print(round(t, 2), *(round(x) for x in edge(t))); t += .2
