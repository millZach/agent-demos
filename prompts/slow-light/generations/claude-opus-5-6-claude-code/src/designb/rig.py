"""A small skeleton for sculpting in any pose: bones laid out in the animal's neutral pose, turned about their heads, legs solved from where the feet stand.
Every pose is a table bone -> 4x4 that carries neutral-pose points to where they are now, which is also what a Blender armature needs (pose matrix = table @ rest matrix)."""
import math
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares
from sculpt import unit, rot, V3
def about(R, h, shift=(0, 0, 0)): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(h) - R @ np.asarray(h) + np.asarray(shift); return M
def frame(d, pole): d = unit(d); p = unit(np.asarray(pole, float) - (np.asarray(pole, float) @ d) * d); return np.stack([d, p, np.cross(d, p)], 1)
class Rig:
    def __init__(self): self.b = {}
    def bone(self, name, parent, head, tail, side=(1, 0, 0)): self.b[name] = dict(parent=parent, head=np.asarray(head, float), tail=np.asarray(tail, float), side=np.asarray(side, float)); return name
    def head(self, n): return self.b[n]["head"]
    def tail(self, n): return self.b[n]["tail"]
class Pose:
    def __init__(self, rig): self.rig, self.D, self.thick = rig, {}, 1.0
    def turn(self, name, R=None, shift=(0, 0, 0)):
        """Place a bone: its parent's motion, then R (in neutral-pose axes) about its head, then a shift."""
        b = self.rig.b[name]; P = self.D[b["parent"]] if b["parent"] else np.eye(4); self.D[name] = P @ about(np.eye(3) if R is None else R, b["head"], shift); return self
    def rest(self):
        """Every bone not placed yet simply follows its parent."""
        for n in self.rig.b:
            if n not in self.D: self.turn(n)
        return self
    def M(self, b):
        """Motion of one bone, or a blend [(bone, weight), ...]."""
        if isinstance(b, str): return self.D[b]
        w = sum(x for _, x in b); return sum(self.D[n] * (x / w) for n, x in b)
    def at(self, b, p): M = self.M(b); return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]
    def vec(self, b, *v): return unit(self.M(b)[:3, :3] @ np.asarray(v[0] if len(v) == 1 else v, float))
    def leg(self, up, lo, foot, ankle, pole, R=None):
        """Two-bone leg: hip carried by the body, ankle put where asked, knee swung towards `pole` (world). R: the foot's own turn."""
        rg = self.rig; h0, k0, a0 = rg.head(up), rg.head(lo), rg.tail(lo); L1, L2 = np.linalg.norm(k0 - h0), np.linalg.norm(a0 - k0); h = self.at(rg.b[up]["parent"], h0); a = np.asarray(ankle, float); d = a - h; L = np.linalg.norm(d); reach = (L1 + L2) * .9995
        if L > reach: a = h + d / L * reach; d = a - h; L = reach
        c = (L1 * L1 + L * L - L2 * L2) / (2 * L1 * L); s = math.sqrt(max(1 - c * c, 0)); F = frame(d, pole); k = h + L1 * (c * F[:, 0] + s * F[:, 1]); p0 = unit(k0 - h0 - (a0 - h0) * ((k0 - h0) @ (a0 - h0)) / ((a0 - h0) @ (a0 - h0)))
        for n, x0, x1, y0, y1 in ((up, h0, k0, h, k), (lo, k0, a0, k, a)):
            Q = frame(y1 - y0, F[:, 1]) @ frame(x1 - x0, p0).T; M = np.eye(4); M[:3, :3] = Q; M[:3, 3] = y0 - Q @ x0; self.D[n] = M
        M = np.eye(4); M[:3, :3] = np.eye(3) if R is None else R; M[:3, 3] = a - M[:3, :3] @ a0; self.D[foot] = M; return L / (L1 + L2)
    def chain(self, names, tip, look, stiff=None, roll=0.0, bow=0.0, stretch=1.0):
        """Bend a chain of bones smoothly so its end reaches `tip` and points along `look`. stiff: one number per joint, low where it should bend. bow: extra forward bend shared along it. roll: twist in degrees shared along it. stretch: a limb of pure muscle gets longer and thinner, or shorter and thicker (self.thick).
        Each bone is described by how far it leans ahead (0 upright, 90 level, 180 hanging) and to the side, which stays well behaved for a mast that stands, bows over and hangs."""
        rg = self.rig; H = [rg.head(n) for n in names] + [rg.tail(names[-1])]; P = self.D[rg.b[names[0]]["parent"]]; H = np.array([P[:3, :3] @ h + P[:3, 3] for h in H]); D = np.diff(H, axis=0); L = np.linalg.norm(D, axis=1); D = D / L[:, None]; L = L * stretch; self.thick = stretch ** -.5; a0, b0 = np.arctan2(D[:, 1], D[:, 2]), np.arcsin(np.clip(D[:, 0], -1, 1)); n = len(L); tip = np.asarray(tip, float); look = unit(look); w = np.ones(n) if stiff is None else np.asarray(stiff, float); rest = np.diff(a0, prepend=a0[0])
        def run(q): a, b = q[:n], q[n:]; d = np.stack([np.sin(b), np.cos(b) * np.sin(a), np.cos(b) * np.cos(a)], 1); return d, H[0] + np.cumsum(d * L[:, None], 0)
        def cost(q):
            d, p = run(q); da, db = np.diff(q[:n], prepend=a0[0]), np.diff(q[n:], prepend=b0[0]); arch = bow * np.sin(np.linspace(0, np.pi, n)) / n
            return np.r_[(da - rest - arch) * w, db * w, np.diff(da) * .25, np.diff(db) * .25, (p[-1] - tip) * 14, (d[-1] - look) * .3]
        a1, b1 = math.atan2(look[1], look[2]), math.asin(np.clip(look[0], -1, 1)); a1 += 2 * math.pi if a1 < -2 else 0; best = None
        for a, b in ((a1, b1), (a1 - math.pi, (math.pi if look[0] >= 0 else -math.pi) - b1)):                          # the same direction reached over the front or over the side
            f = least_squares(cost, np.r_[np.linspace(a0[0], a, n), np.linspace(b0[0], b, n)]); best = f if best is None or f.cost < best.cost else best
        d, p = run(best.x); self.miss = float(np.linalg.norm(p[-1] - tip)); p = np.vstack([H[:1], p])
        s = P[:3, :3] @ rg.b[names[0]]["side"]
        for i, m in enumerate(names):                     # carry the side direction along the chain without twist, then share the roll
            x0, x1 = rg.head(m), rg.tail(m); d0 = unit(x1 - x0); s0 = rg.b[m]["side"]; s0 = unit(s0 - (s0 @ d0) * d0); dn = d[i]; s = unit(s - (s @ dn) * dn)
            r = rot(dn, roll * (i + 1) / n) @ s; Q = np.stack([dn, r, np.cross(dn, r)], 1) @ np.stack([d0, s0, np.cross(d0, s0)], 1).T; Q = Q @ (np.eye(3) * self.thick + np.outer(d0, d0) * (stretch - self.thick)); M = np.eye(4); M[:3, :3] = Q; M[:3, 3] = p[i] - Q @ x0; self.D[m] = M
        return p, d
class Line:
    """A smooth line through a posed chain of joints with a frame that turns along it, like Blender's bendy bones. Without it thick flesh tears where straight bones meet.
    J: joints, S: a sideways direction at each, t: their places along the line (0 to 1 or beyond). at(t, angle, d): the point d away from the line, angle 0 along S, 90 along S x tangent."""
    def __init__(self, J, S, t):
        J, S, t = np.asarray(J, float), np.asarray(S, float), np.asarray(t, float); self.t = t; self.c, self.s = CubicSpline(t, J, bc_type="natural"), CubicSpline(t, S, bc_type="natural"); self.d = self.c.derivative()
    def frame(self, t): q = np.clip(t, self.t[0], self.t[-1]); D = self.d(q); T = unit(D); X = self.s(q); X = unit(X - (X @ T) * T); return self.c(q) + D * (t - q), T, X, np.cross(X, T)
    def at(self, t, angle=0.0, d=0.0): c, T, X, N = self.frame(t); a = math.radians(angle); return c + (X * math.cos(a) + N * math.sin(a)) * d
    def out(self, t, angle=0.0): _, T, X, N = self.frame(t); a = math.radians(angle); return X * math.cos(a) + N * math.sin(a)
def line_of(P, names, side, t=None, before=()):
    """The line of a chain in pose P. side: sideways direction in the rest pose. before: extra (point, side, t) ahead of the first joint, already posed."""
    rg = P.rig; J = [P.at(names[0], rg.head(names[0]))] + [P.at(n, rg.tail(n)) for n in names]; V = [P.vec(n, side) for n in names]; S = [V[0]] + [unit(a + b) for a, b in zip(V[:-1], V[1:])] + [V[-1]]; t = np.linspace(0, 1, len(J)) if t is None else t
    return Line([b[0] for b in before] + J, [b[1] for b in before] + S, [b[2] for b in before] + list(t))
