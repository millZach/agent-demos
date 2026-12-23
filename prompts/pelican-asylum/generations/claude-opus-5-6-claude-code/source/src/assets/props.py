"""Things shared by the rooms: lights, caged lamps, scratched drawings, loose feathers, haze."""

import math

import bpy
import numpy as np
from mathutils import Vector

from . import geo, mats
from .feathers import FeatherSet, realise
from .geo import Builder, V, catmull, norm
from .hardware import Hardware

SODIUM = (1.0, 0.52, 0.17)
WARM = (1.0, 0.74, 0.47)
MOON = (0.42, 0.60, 1.0)


def aim(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def light(name, kind, loc, energy, color, parent=None, target=None, size=0.1, spot=None, blend=0.5):
    L = bpy.data.lights.new(name, kind)
    L.energy, L.color = energy, color
    if kind == 'AREA':
        L.size = size
    elif kind in ('POINT', 'SPOT'):
        L.shadow_soft_size = size
    if spot:
        L.spot_size, L.spot_blend = spot, blend
    ob = geo.link(bpy.data.objects.new(name, L), parent=parent)
    ob.location = loc
    if target is not None:
        aim(ob, target)
    return ob


def lettering(parent, name, text, size, centre, right, color, lift=0.002, max_width=None, line=1.2):
    """Upright printed or painted words on a flat surface; `right` is the reader's right along it."""
    v, t = geo.text_mesh(text, size, line=line, max_edge=0.05)
    r = norm(np.array(right, float))
    up = np.array((0.0, 0.0, 1.0))
    s = 1.0 if max_width is None else min(1.0, max_width / max(v[:, 0].max() - v[:, 0].min(), 1e-3))
    p = np.array(centre, float) + r * (v[:, :1] * s) + up * (v[:, 1:2] * s) + np.cross(r, up) * lift
    return geo.mesh_obj(name, p, f3=t, color=np.tile(color, (len(p), 1)), mat=mats.vcol('ink', 0.75, 300.0, 0.0008),
                        parent=parent, smooth=False)


def haze_box(name, lo, hi, density, parent=None):
    lo, hi = np.array(lo, float), np.array(hi, float)
    v, q = geo.box((lo + hi) / 2, hi - lo)
    return geo.mesh_obj(name, v, q, mat=mats.haze(density), parent=parent, smooth=False)


def caged_bulb(name, pos, normal, parent=None, color=SODIUM, power=14.0, strength=14.0, radius=0.075):
    """A bulb in a wire cage on an iron base, mounted along `normal` (down for a ceiling)."""
    n = norm(np.array(normal, float))
    u = norm(np.cross(n, (0.0, 0.0, 1.0) if abs(n[2]) < 0.9 else (1.0, 0.0, 0.0)))
    w = np.cross(n, u)
    p = np.array(pos, float)
    centre = p + n * radius * 0.95
    iron = Builder()
    for a, r, h in ((0.0, radius * 1.12, 0.012), (0.012, radius * 0.9, 0.016)):
        path = np.array([p + n * a, p + n * (a + h)])
        v, q, t = geo.tube(path, r, 28)
        iron.add(v, q, t, color=(0.06, 0.05, 0.04))
    cage = []
    for k in range(7):
        a = math.pi * k / 7
        side = u * math.cos(a) + w * math.sin(a)
        cage.append(np.array([centre + side * radius * math.cos(t) + n * radius * 1.15 * math.sin(t)
                              for t in np.linspace(-0.85, math.pi + 0.85, 30)]))
    for h in (-0.15, 0.55, 0.95):
        r = radius * math.sqrt(max(1 - (h / 1.15) ** 2, 0.05))
        ring = np.array([centre + (u * math.cos(t) + w * math.sin(t)) * r + n * radius * h
                         for t in np.linspace(0, geo.TAU, 40)])
        cage.append(ring)
    for path in cage:
        v, q, t = geo.tube(path, 0.0032, 8)
        iron.add(v, q, t, color=(0.055, 0.042, 0.03))
    iron.object(name + '_cage', mats.vcol('iron', 0.5, 220.0, 0.001, metal=0.8), parent)
    v, q = geo.ellipsoid((0, 0, 0), (radius * 0.40, radius * 0.40, radius * 0.55),
                         rot=np.stack([u, w, n], axis=1))
    geo.mesh_obj(name + '_bulb', v + centre, q, mat=mats.emission(name + 'e', color[0], color[1] * 1.15,
                                                                  color[2] * 1.4, strength), parent=parent)
    return light(name + '_light', 'POINT', tuple(centre + n * radius * 0.2), power, color, parent, size=0.022)


# ---------------------------------------------------------------- lettering scratched by a patient

_G = {
    'A': '0,0 2,6 4,0|0.8,2.3 3.2,2.3', 'B': '0,0 0,6 3,5.6 3,3.6 0,3.2 3.6,2.8 3.6,.6 0,0',
    'C': '4,5.2 2.4,6 .6,4.8 0,2.6 1,.6 2.6,0 4,.8', 'D': '0,0 0,6 2.4,5.6 4,3.4 3.4,1 0,0',
    'E': '4,6 0,6 0,0 4,0|0,3.1 2.8,3.1', 'F': '4,6 0,6 0,0|0,3.1 2.8,3.1',
    'G': '4,5.3 2.4,6 .6,4.6 0,2.4 1.2,.4 3,0 4,1 4,2.8 2.4,2.8', 'H': '0,6 0,0|4,6 4,0|0,3 4,3',
    'I': '2,6 2,0', 'K': '0,6 0,0|3.8,6 0,2.6|1.4,3.8 4,0', 'L': '0,6 0,0 3.6,0',
    'M': '0,0 .3,6 2,2.6 3.7,6 4,0', 'N': '0,0 0,6 4,0 4,6', 'O': '2,6 .4,4.8 0,2.4 1,.4 2.6,0 3.8,1.4 4,4 3,5.8 2,6',
    'P': '0,0 0,6 3,5.8 4,4.4 3,3.1 0,2.9', 'R': '0,0 0,6 3,5.8 4,4.5 3,3.2 0,3|1.6,3.1 4,0',
    'S': '4,5.2 2.6,6 .8,5.6 .2,4.2 1.4,3.3 3,2.8 4,1.7 3.2,.3 1.4,0 0,.9',
    'T': '0,6 4,6|2,6 2,0', 'U': '0,6 .1,1.6 1.2,.1 2.8,0 3.9,1.5 4,6', 'V': '0,6 2,0 4,6',
    'W': '0,6 1,0 2,4 3,0 4,6', 'Y': '0,6 2,3.1 4,6|2,3.1 2,0', '?': '.4,4.9 1.6,6 3.2,5.7 3.6,4.2 2,2.8 2,1.6|2,.1 2,.4',
    '.': '1.8,0 2.1,.3', "'": '2,6 1.8,4.7', '-': '.5,2.8 3.5,2.8', ' ': '',
}
_CLEAR = {'I': '0,6 2.2,6|1.1,6 1.1,0|0,0 2.2,0', 'O': _G['O'] + ' .4,4.8 0,3.6'}


def letters(text, x, y, height, rng, jitter=0.07, clear=False):
    """Polylines (2-D) for `text` with its baseline left end at (x, y). `clear` gives the I its crossbars,
    runs the O round past where it started so it cannot gape, and widens the gaps between words; without
    it the approved stills are unchanged."""
    out, cur = [], x
    k = height / 6.0
    for ch in text:
        g = (_CLEAR.get(ch) if clear else None) or _G.get(ch, '')
        tilt = rng.normal(0, 0.07)
        drop = rng.normal(0, height * 0.05)
        scale = rng.uniform(0.9, 1.1)
        for stroke in filter(None, g.split('|')):
            pts = np.array([[float(v) for v in p.split(',')] for p in stroke.split()])
            pts = pts * k * scale
            pts[:, 0] += pts[:, 1] * tilt
            pts += rng.normal(0, k * jitter * 3, pts.shape)
            out.append(pts + (cur, y + drop))
        cur += ((3.6 if clear else 2.2) if ch == ' ' else 3.8 if clear and ch == 'I'
                else 2.4 if ch in "I.'" else 5.6) * k
    return out


def circle(cx, cy, r, rng, a0=None, turns=1.08, wob=0.05):
    a0 = rng.uniform(0, 6) if a0 is None else a0
    t = np.linspace(a0, a0 + math.pi * 2 * turns, 56)
    rr = r * (1 + wob * np.sin(t * 2 + rng.uniform(0, 6)) + rng.normal(0, wob * 0.2, len(t)))
    return np.stack([cx + rr * np.cos(t), cy + rr * np.sin(t)], axis=1)


def bicycle(x, y, s, rng, flaw='no_down_tube'):
    """A wrong bicycle, wheel centres about s apart. Returns polylines."""
    r = s * 0.30
    L, R = (x, y), (x + s, y + rng.normal(0, s * 0.02))
    bb = (x + s * 0.46, y - s * 0.02)
    seat = (x + s * 0.36, y + s * 0.42)
    head = (x + s * 0.78, y + s * 0.40)
    bars = (x + s * 0.72, y + s * 0.55)

    def seg(*p):
        return np.array(p, float)

    out = [circle(L[0], L[1], r, rng), circle(R[0], R[1], r * (0.82 if flaw == 'odd' else 1.0), rng)]
    for c in (L, R):
        for a in rng.uniform(0, 6.28, 5):
            out.append(seg(c, (c[0] + r * math.cos(a), c[1] + r * math.sin(a))))
    out += [seg(L, bb, seat, L), seg(seat, head), seg(head, bars, (bars[0] + s * 0.14, bars[1] + s * 0.02)),
            seg((seat[0] - s * 0.09, seat[1] + s * 0.07), (seat[0] + s * 0.08, seat[1] + s * 0.07))]
    if flaw != 'no_down_tube':
        out.append(seg(bb, head))
    if flaw == 'through':
        out.append(seg(head, (R[0] + r * 0.9, R[1] - r * 0.9)))
    else:
        out.append(seg(head, (R[0] - s * 0.10, R[1] + s * 0.05)))     # fork stops short of the hub
    out.append(circle(bb[0], bb[1], r * 0.22, rng))
    out.append(seg((bb[0] - s * 0.14, bb[1] - s * 0.15), bb, (bb[0] + s * 0.13, bb[1] + s * 0.14)))
    if flaw == 'odd':
        out.append(circle(x + s * 1.55, y + s * 0.05, r * 0.55, rng))
    return out


def scratch(strokes, surface, rng, width=0.0042, name='scratch', color=(0.020, 0.013, 0.008), parent=None,
            ghost=True, taper=0.02, tip=0.25, lift=0.0017):
    """Lay 2-D strokes on a wall. surface(uv Nx2) -> (points, normals). A stroke thins over `taper` metres
    to `tip` of its width at each end; writing that must read from across a room needs it short and blunt,
    or small letters lose their ends (an O turns into a U, an I into nothing). `lift` is how far it stands
    off the surface: too little and a padded wall's mesh swallows bits of it."""
    B = Builder()
    for st in strokes:
        st = np.asarray(st, float)
        passes = 2 if ghost else 1
        for k in range(passes):
            pts = st + rng.normal(0, 0.0035 if k else 0.0008, 2)
            seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
            s = np.concatenate([[0], np.cumsum(seg)])
            if s[-1] < 0.004:
                continue
            q = np.linspace(0, s[-1], max(int(s[-1] / 0.006), 4))
            uv = np.stack([np.interp(q, s, pts[:, 0]), np.interp(q, s, pts[:, 1])], axis=1)
            uv = uv + (geo.noise(uv, 55.0, 81 + k)[:, None] - 0.5) * 0.006
            t = norm(np.gradient(uv, axis=0))
            side = np.stack([-t[:, 1], t[:, 0]], axis=1)
            end = np.clip(np.minimum(q, s[-1] - q) / taper, tip, 1.0)
            w = width * (0.35 if k else 1.0) * end * (0.65 + 0.7 * geo.noise(uv, 40.0, 83))
            rows = []
            for off in (-0.5, 0.0, 0.5):
                p, nrm = surface(uv + side * (w * off)[:, None])
                rows.append(p + nrm * lift)
            grid = np.stack(rows, axis=1)
            col = np.array(color) * (0.6 + 0.9 * geo.noise(grid.reshape(-1, 3), 90.0, 84))[:, None]
            B.add(grid.reshape(-1, 3), quads=geo.grid_faces(len(q), 3), color=col)
    if B.n:
        B.object(name, mats.vcol('scratch', 0.9, 500.0, 0.0004), parent)


def loose_feathers(points, rng, parent=None, name='loose', lengths=(0.05, 0.14)):
    n = len(points)
    ang = rng.uniform(0, geo.TAU, n)
    d = np.stack([np.cos(ang), np.sin(ang), rng.normal(0.04, 0.05, n)], axis=1)
    z = np.stack([rng.normal(0, 0.15, n), rng.normal(0, 0.15, n), np.ones(n)], axis=1)
    L = rng.uniform(lengths[0], lengths[1], n)
    fs = FeatherSet()
    fs.add(points, d, z, L, L * 0.26, V(0.72, 0.69, 0.62) * rng.uniform(0.7, 1.15, n)[:, None],
           curl=rng.uniform(0.02, 0.14, n), bend=rng.normal(0, 0.12, n), tip=0.7)
    B = Builder()
    realise(fs, 'pointed', 14, rng, B)
    B.object(name, mats.feather(), parent)
