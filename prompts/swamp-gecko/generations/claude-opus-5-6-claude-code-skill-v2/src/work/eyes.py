"""Eyeballs and lids as parametric shells, in an eye frame: X = hinge (outer corner), Y = up, Z = gaze."""
import numpy as np, gecko_sdf as G
from bl import mesh_from, clay
def frame(side=1): return G.eye_frame(side), G.EYE_C * [side, 1, 1]
def flip(f, s): return f if s > 0 else [t[::-1] for t in f]
def ball(R, nu=96, nv=72, vmax=np.pi):
    v = [(0, 0, R)]; f = []
    for i in range(1, nv + 1):
        a = vmax * i / nv
        for j in range(nu): b = 2 * np.pi * j / nu; v.append((R * np.sin(a) * np.cos(b), R * np.sin(a) * np.sin(b), R * np.cos(a)))
    for j in range(nu):
        f.append((0, 1 + j, 1 + (j + 1) % nu))
        for i in range(nv - 1): a = 1 + i * nu; f.append((a + j, a + nu + j, a + nu + (j + 1) % nu, a + (j + 1) % nu))
    return np.array(v), f
def lid(R, open_deg, back_deg, up=True, nu=24, nv=12, thick=.007, bow=0.):
    """lune from hinge pole to hinge pole; angle measured from the gaze, upward (or downward)"""
    s = 1 if up else -1; V = []; F = []
    for i in range(nu + 1):
        u = np.pi * i / nu; x = np.cos(u); r = np.sin(u)
        e = np.radians(open_deg + bow * (1 - np.sin(u)) ** 1.5)
        rows = [(R - thick * .9, e + .06), (R - thick * .3, e - .02), (R + thick * .35, e - .03), (R + thick * .75, e + .05), (R + thick * .5, e + .16)]
        b = np.radians(back_deg)
        for k in range(1, nv + 1): rows.append((R + thick * .15, e + .16 + (b - e - .16) * k / nv))
        for rr, a in rows: V.append((rr * x, s * rr * r * np.sin(a), rr * r * np.cos(a)))
    m = nv + 5
    for i in range(nu):
        for k in range(m - 1):
            a = i * m + k; q = (a, a + m, a + m + 1, a + 1); F.append(q if not up else q[::-1])
    return np.array(V), F
LID_UP, LID_LO, BOW = 46, 50, 34
def preview():
    out = []; cl = clay('lid', (.50, .49, .46)); ey = clay('eye', (.62, .30, .05), .08, .6); pu = clay('pupil', (.01, .01, .01), .08, .6)
    for s in (1, -1):
        M, c = frame(s)
        v, f = ball(G.EYE_R)
        ob = mesh_from('eye', v @ M.T + c, flip(f, s)); ob.data.materials.append(ey); ob.data.materials.append(pu); out.append(ob)
        # slit pupil by face centre
        for p in ob.data.polygons:
            q = v[list(p.vertices)].mean(0) / G.EYE_R
            p.material_index = int(q[2] > 0 and (abs(q[0] + .10) / .30) ** 1.6 + (abs(q[1]) / .64) ** 1.8 < 1)
        for up, o in ((True, LID_UP), (False, LID_LO)):
            v, f = lid(G.EYE_R + .0045, o, 125, up, bow=BOW); ob = mesh_from('lid', v @ M.T + c, flip(f, s)); ob.data.materials.append(cl); out.append(ob)
    return out
