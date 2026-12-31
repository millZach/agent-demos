"""Things that stand in several rooms: the shell of a room, laptop, dolls, books, papers."""
import numpy as np

from wall import screen
from wallc import mats
from wallc.bl import Bag, basis, bpy, lathe, mesh, rbox, rot, rz, sheet, unit, vnoise

X, Z = 2.121, 1.193                                               # half opening


class Laptop:
    """at = middle of the base on the desk, yaw = degrees the screen is turned round z (0 = looks at the camera, + = looks to the right), w = width of the screen.
    put(bag, ...) places things in its own coordinates: x right, y away from the maker, z up"""

    def __init__(self, c, at, yaw, w=.56, lean=16, seed=0, t=19.9, base=.03, deep=None, border=.03):
        self.c, self.t, self.seed = c, t, seed
        self.w, self.h = w, w * .625
        self.R, self.at = rz(yaw), np.asarray(at, float)
        self.base, self.border = base, border
        self.W, self.D = w + 2 * border, deep or self.h * .92 + 2 * border
        self.lean = lean
        self.hinge = self.P((0, self.D / 2 - .012, base + .006))
        L = bpy.data.objects.new("LID", None)
        from mathutils import Matrix
        k = screen.lid(t, seed)
        ang = np.radians((90 - lean) + (-(90 - lean)) * k)           # angle over the desk behind the hinge: 0 shut would be 180; the lid turns forwards
        self.Rl = self.R @ rot((1, 0, 0), 0)
        self.ang = ang
        L.matrix_basis = Matrix.Translation(tuple(self.hinge)) @ Matrix([list(r) for r in self.R]).to_4x4()
        c.objects.link(L)
        self.LID = L
        self.k = k

    def P(self, p):
        return np.asarray(p, float) @ self.R.T + self.at

    def lidR(self):
        """axes of the open lid: x right, y up along the lid, z towards the maker"""
        a = np.radians(self.lean)
        up = np.array([0, np.sin(a), np.cos(a)])
        to = np.array([0, -np.cos(a), np.sin(a)])
        return self.R @ np.stack([(1, 0, 0), up, to], 1)

    def L(self, p):
        """point on the open lid: x right, y up from the hinge, z towards the maker"""
        return np.asarray(p, float) @ self.lidR().T + self.hinge

    def on_lid(self, ob):
        screen.hang(ob, self.LID)
        return ob

    def screen(self, z=.012, scene=None, strength=2.0, tint=(1, 1, 1), y0=None):
        w, h = self.w, self.h
        y0 = self.border if y0 is None else y0
        q = [self.L((-w / 2, y0, z)), self.L((w / 2, y0, z)), self.L((w / 2, y0 + h, z)), self.L((-w / 2, y0 + h, z))]
        self.mid = self.L((0, y0 + h / 2, z))
        self.normal = self.lidR()[:, 2]
        return screen.add(self.c, q, self.seed, self.t, strength, self.LID, tint, scene, .001)

    def shut(self):
        """turns the lid as far as the second asks for. Call last"""
        from mathutils import Matrix
        self.LID.matrix_basis = self.LID.matrix_basis @ Matrix.Rotation(np.radians((90 + self.lean) * self.k), 4, "X")

    def keys(self, rows=4, cols=11, y=(-.40, .16), gap=.18):
        """middles and sizes of the keys (own coordinates)"""
        out = []
        r = np.random.default_rng(self.seed + 5)
        x0, x1 = -self.w / 2 * .94, self.w / 2 * .94
        for j in range(rows):
            n = cols - (j == 0) * (cols // 2)
            yy = self.D * (y[0] + (y[1] - y[0]) * (j + .5) / rows)
            for i in range(n):
                f = (i + .5) / n
                out.append((x0 + (x1 - x0) * f + (.006 * (j % 2)), yy, (x1 - x0) / n * (1 - gap), self.D * (y[1] - y[0]) / rows * (1 - gap)))
        return out


PROF = np.array([(0, 0), (.20, 0), (.235, .015), (.27, .10), (.30, .22), (.305, .33), (.28, .45), (.225, .56), (.195, .62), (.205, .70), (.21, .78), (.19, .88), (.13, .955), (.06, .992), (0, 1.0)])


def dolls(c, at, yaw=0, n=5, biggest=.15, along=(1, 0, 0), owner=None, seed=0):
    """a row, smallest first. owner = keywords of mats.doll for the largest"""
    r = np.random.default_rng(seed)
    from wallc.bl import spline
    prof = spline(PROF, 44)
    sets = [dict(cloth=(.34, .05, .035), ground=(.05, .10, .06)), dict(cloth=(.05, .10, .17), ground=(.30, .20, .05)), dict(cloth=(.33, .20, .05), ground=(.17, .04, .03)), dict(cloth=(.05, .13, .08), ground=(.33, .13, .04)), dict(cloth=(.20, .08, .13), ground=(.08, .11, .15))]
    x = 0.0
    for i in range(n):
        h = biggest * (.42 + .58 * (i / max(n - 1, 1)) ** 1.1)
        V, F = lathe(prof, 36)
        k = dict(sets[(i + seed) % 5])
        k["skin"] = tuple(np.array((.42, .28, .17)) * r.uniform(.6, 1.1) * r.uniform(.8, 1.2, 3))
        if i == n - 1 and owner:
            k = owner
        if isinstance(k, str):
            from wallc.owner import painted
            m = painted(k)
        else:
            m = mats.doll(f"DOLL{i}", **k)
        x += h * .36
        P = np.asarray(at, float) + np.asarray(along, float) * x + np.array([r.normal(0, .006), r.normal(0, .006), 0])
        x += h * .36
        a = yaw + r.normal(0, 14)
        mesh("DOLL", V * h @ rz(a).T + P, F, m, {"p": V}, True, c)


def shell(c, d, wall, floor, ceil, back=None, left=True, right=True, y0=.05, wob=.004, floor_z=-Z, ceil_z=Z, n=60, seed=0):
    """plain inner faces of a room of depth d: walls start behind the copper rim. Materials may be None"""
    f = lambda ax, s: (lambda a, b: np.stack([vnoise(np.stack([a * 3, b * 3, a * 0 + s], -1), 1, seed, 2) * wob * (k == ax) for k in range(3)], -1))
    out = {}
    if left and wall:
        out["left"] = mesh("WALL_L", *sheet((-X, y0, -Z), (0, d - y0, 0), (0, 0, 2 * Z), n, n, lambda a, b: np.abs(f(0, 1)(a, b))), wall, None, True, c)
    if right and wall:
        out["right"] = mesh("WALL_R", *sheet((X, y0, -Z), (0, 0, 2 * Z), (0, d - y0, 0), n, n, lambda a, b: -np.abs(f(0, 2)(a, b))), wall, None, True, c)
    if back or wall:
        if back is not False:
            out["back"] = mesh("WALL_B", *sheet((-X, d, -Z), (2 * X, 0, 0), (0, 0, 2 * Z), n, n, f(1, 3)), back or wall, None, True, c)
    if floor:
        out["floor"] = mesh("FLOOR", *sheet((-X, .0, floor_z), (2 * X, 0, 0), (0, d, 0), n, n, f(2, 4)), floor, None, True, c)
    if ceil:
        out["ceil"] = mesh("CEIL", *sheet((-X, .0, ceil_z), (0, d, 0), (2 * X, 0, 0), n, n, f(2, 5)), ceil, None, True, c)
    return out


def shelf_of_books(bag, x0, x1, y, z, h=(.17, .27), deep=.16, seed=0, lean=.1, gaps=.15):
    """books on a board: spines towards -y, x0..x1, front at y, board at z"""
    r = np.random.default_rng(seed)
    x = x0
    while x < x1 - .03:
        if r.random() < gaps * .3:
            x += r.uniform(.03, .16)
            continue
        w, hh = r.uniform(.014, .05), r.uniform(*h)
        if x + w > x1:
            break
        a = r.normal(0, 1.2) if r.random() > lean else r.uniform(6, 16)
        R = rot((0, 1, 0), a)
        dd = deep * r.uniform(.75, 1.05)
        V, F = rbox((w * .97, dd, hh), .0035, 1)
        V = V + np.array([0, 0, hh / 2])
        V = V @ R.T
        V[:, 2] -= V[:, 2].min()
        V[:, 0] -= V[:, 0].min()
        ww = V[:, 0].max()
        bag.add((V, F), (x, y + dd / 2 + r.uniform(0, .02), z))
        x += ww + .001


def papers(c, mat, places, seed=0, size=(.21, .29)):
    """loose sheets: places = [(x, y, z, turn)]"""
    r = np.random.default_rng(seed)
    b = Bag(seed)
    for i, (x, y, z, a) in enumerate(places):
        k = r.uniform(0, 1, 3)
        V, F = sheet((-size[0] / 2, -size[1] / 2, 0), (size[0], 0, 0), (0, size[1], 0), 7, 9, lambda s, t: np.stack([s * 0, s * 0, .006 * k[0] * (s - .2) ** 2 * 4 + .010 * k[1] * np.maximum(t - .6, 0) ** 2 * 6], -1))
        b.add((V, F), (x, y, z), rz(a))
    return b.done("PAPERS", mat, c)
