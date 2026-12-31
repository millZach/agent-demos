"""Everybody on the square at second t of the film.
    from people import scene as people;  people.add(sc, t, q)          into the city
    ./W -m 6 src/common/shot.py people 0.0                              own test street"""
import math
import os
import traceback

import bpy
import numpy as np

from common import film, move, plan
from people import cast, crowd, person, stuff

CAMERA = "city"
STRICT = bool(os.environ.get("STRICT"))
_store = {}
TOPC = [(.012, .012, .013), (.015, .015, .017), (.020, .020, .023), (.017, .023, .048), (.030, .040, .075), (.040, .042, .047), (.075, .078, .084), (.15, .15, .157), (.27, .265, .25), (.070, .075, .042), (.10, .055, .028), (.27, .155, .075), (.13, .018, .022), (.40, .36, .30), (.045, .075, .13), (.030, .066, .060), (.16, .135, .10)]
RARE = [(.30, .018, .014), (.30, .018, .014), (.42, .25, .02), (.50, .485, .45), (.48, .465, .43), (.46, .42, .35), (.075, .125, .20), (.27, .14, .14), (.20, .07, .02)]
BOTC = [(.012, .012, .014), (.016, .018, .026), (.020, .029, .060), (.048, .075, .145), (.13, .18, .25), (.042, .042, .045), (.085, .072, .056)]
SKINS = [(.60, .41, .33), (.54, .345, .26), (.50, .32, .23), (.46, .29, .205), (.38, .235, .15), (.30, .17, .10), (.17, .088, .05), (.105, .054, .032), (.078, .041, .026)]
SKIN2 = [(.47, .285, .205), (.44, .26, .18), (.41, .235, .16), (.37, .205, .138), (.30, .16, .105), (.21, .108, .068), (.125, .060, .039), (.085, .042, .028)]
HAIRS = [(.007, .006, .006), (.010, .008, .007), (.018, .011, .008), (.030, .017, .010), (.060, .033, .017), (.085, .036, .016), (.16, .155, .15), (.34, .22, .105)]


def get(i):
    if i not in _store:
        try:
            _store[i] = person.load(i)
        except (FileNotFoundError, OSError, ValueError, EOFError) as e:      # being built just now: the others still come
            if STRICT:
                raise RuntimeError(f"people: {i} is missing") from e
            print(f"people: {i} is missing ({type(e).__name__})", flush=True)
            _store[i] = None
    return _store[i]


UMBC = [(.011, .011, .013), (.011, .011, .013), (.014, .013, .013), (.012, .016, .036), (.014, .032, .026), (.085, .088, .095), (.055, .012, .016), (.26, .21, .14), (.26, .016, .014), (.05, .075, .12)]


def canopy_points(A):
    """cloth of an open umbrella that is not the clear one"""
    if "can" not in A:
        nm = [str(x) for x in A["names"]]
        A["can"] = np.unique(A["q"][A["mat"] == nm.index("canopy")]) if "canopy" in nm else None
    return A["can"]


SKIRTS = {c["id"] for c in cast.CAST if c.get("skirt") or c["bottom"][0] == "tights"}


def dye(seed):
    """another person out of the same mould: colours of clothes, skin and hair"""
    r = np.random.default_rng(seed)

    def f(A, col):
        c = col.copy()
        pid = A["pid"]

        def change(part, new, keep=.0):
            m = pid == part
            if not m.any():
                return
            old = np.median(c[m, :3], 0)
            q = c[m, :3] / np.maximum(old, .004)
            if A.get("new"):                                             # worn places of dark cloth would shine on a light one
                q = np.where(q > 1, 1 + np.minimum(q - 1, 3) * .35, q)
            c[m, :3] = np.clip(np.asarray(new) * q, 0, .62)
        k_ = canopy_points(A)
        if k_ is not None:
            c[k_, :3] = np.clip(c[k_, :3] / max(float(np.median(c[k_, :3])), .003) * np.array(UMBC[r.integers(len(UMBC))]), 0, .6)
        change(person.TOP, RARE[r.integers(len(RARE))] if r.random() < .085 else np.array(TOPC[r.integers(len(TOPC))]) * r.uniform(.8, 1.3))
        blue = A["id"] not in SKIRTS                                      # skirts and tights stay dark, no denim
        change(person.BOTTOM, np.array(BOTC[r.integers(len(BOTC))] if blue else BOTC[(0, 1, 5)[r.integers(3)]]) * r.uniform(.8, 1.2))
        change(person.ON, RARE[r.integers(3)] if r.random() < .25 else np.minimum(np.array(TOPC[r.integers(len(TOPC))]), .16))
        a, b = r.integers(len(SKINS)), r.integers(len(HAIRS))
        if A.get("new"):                                                 # the painted faces only stand a change by half, and what grows on the head has to fit
            g0 = float(np.median(c[pid == person.SKIN, 1]))
            L_ = [x for x in SKIN2 if .6 < x[1] / g0 < 1.7]
            sk = L_[a % len(L_)]
            q = c[pid == person.SKIN, :3] * (np.asarray(sk) / np.median(c[pid == person.SKIN, :3], 0))
            c[pid == person.SKIN, :3] = np.clip(q, 0, .62)
            P_ = cast.BY[A["id"]]["p"]
            old_ = P_.get("age", 30) > 50
            H_ = HAIRS[:3] if P_.get("hair") in ("afro", "locs", "braids") or sk[1] < .12 else HAIRS[:6] + [HAIRS[7]] if not old_ else [HAIRS[6], HAIRS[6], HAIRS[3]]
            change(person.HAIR, H_[b % len(H_)])
            return c
        change(person.SKIN, SKINS[a])
        change(person.HAIR, HAIRS[b % 3] if "bun" in str(cast.BY[A["id"]].get("hair")) or cast.BY[A["id"]]["p"].get("age", 40) < 45 and b == 6 else HAIRS[b])      # no white knot on a young head
        return c
    return f


def frame(p, A, t):
    """which stored frame a person shows at film second t (-3 .. 8.25)"""
    fps = float(A.get("fps", 60))
    if p["kind"] == "walk":
        return p["phase"] * A["frames"] + p["rate"] * 60 * (t + 3)
    if bool(A["loop"]):                                                # moves a little on the spot
        return (p.get("phase", 0) * A["frames"] + 60 * (t + 3)) % A["frames"]
    f, n = (t + 3 - float(A["take0"]) + p["off"]) * fps, A["frames"] - 1
    k = p.get("play", 0)
    if k and p["kind"] == "stand":                                     # the same recording a second time in one picture: backwards, the next one from the middle there and back
        f = f + (.37 * (k // 2) * n)
        f = n - f if k % 2 else f
        f = n - abs(f % (2 * n) - n)
    return float(np.clip(f, 0, n))


def add(sc, t, q="draft"):
    if t > 20:
        t -= film.END                                           # one take: 37.5 = -3
    cam = np.array(film.cam("city", t % film.END)[0])
    n = 0
    fwd_y = cam[1]
    film_ = move.FILM[0]                                               # film/run.py: everybody is built once and then moved
    if film_:
        from people import moving
        moving.crowd_moves(sc, t, q, get, frame, dye)
    for p in [] if film_ else crowd.PEOPLE + crowd.FAR:
        x, y, z, h = crowd.place(p, t)
        d = math.hypot(x - cam[0], y - cam[1])
        if y < fwd_y - 1.5 or d < 1:                               # behind the camera
            continue
        if abs(x) > (y - fwd_y) * film.HALF * 1.25 + 3:            # beside the picture; still there for reflections and shadows a little
            continue
        A = get(p["id"])
        if A is None:
            continue
        lod = 0 if d < (31 if A.get("new") is not None else 24) else 1 if d < 62 else 2
        stuff.put(sc, A, frame(p, A, t), (x, y, z), h, seed=p["seed"], scale=p["scale"], tint=dye(p["seed"]) if p.get("dye") else None, mirror=p.get("mirror", False), lod=lod, near=False, hairs=d < 17,
                  step=(p["rate"] * 60 if p["kind"] == "walk" else float(A.get("fps", 60))) if d < 45 else 0.0, walk=p["v"] if p["kind"] == "walk" else 0.0)
        n += 1
    print(f"people: {n} at t = {t}", flush=True)
    for m in ("things", "cars", "birds"):
        try:
            mod = __import__(f"people.{m}", fromlist=["add"])
            mod.add(sc, t, q)
        except Exception:                                               # a fault in one part must not cost the picture
            if STRICT:
                raise
            traceback.print_exc()
            print(f"people: {m} LEFT OUT", flush=True)


SHOP = dict(shelf=("i01",), counter=("i02",), staff=("i03",), thing=("i04",), look=("n41", "i03", "n46", "n59"), bag=("n48", "i01"), phone=("n42", "n60"), walk=("n80", "n71"))
CYCLE = ("shelf", "look", "thing", "counter", "bag", "staff", "phone", "walk")


def shoppers(sc, places, t=0.0, near=True):
    """People for shop windows and rooms, to be called by the city:
        from people import scene as people
        people.shoppers(sc, [(x, y, z, yaw, "shelf"), (x, y, z, yaw, "counter"), ...], t)
    x, y = feet, z = height of the floor, yaw in degrees counter-clockwise, 0 = looks to +Y (away from the camera), 180 = to the camera.
    What they do: shelf (takes something from a shelf at breast height .5 m ahead), counter (both hands on a counter .35 m ahead), staff (stands with an apron), thing (looks at something in both hands),
    look, bag (stands with a bag), phone, walk (goes ahead with a bag, at the place at t = 0), None (any of them).  Clothes, skin and hair differ with the place in the list.  Gives the objects back."""
    if t > 20:
        t -= film.END
    out = []
    for k, pl in enumerate(places):
        x, y, z, yaw = pl[:4]
        what = (pl[4] if len(pl) > 4 else None) or CYCLE[k % len(CYCLE)]
        ids = SHOP[what]
        A = get(ids[(k // len(CYCLE) + k) % len(ids)])
        if A is None:
            continue
        r = np.random.default_rng(int(abs(x) * 100 + abs(y) * 10 + k * 7 + 5))
        fps = float(A.get("fps", 60))
        if bool(A["loop"]):
            f, h = (r.random() * A["frames"] + 60 * (t + 3)), math.radians(yaw)
            s = float(A["v"]) * t
            x, y = x - math.sin(h) * s, y + math.cos(h) * s
        else:                                                         # only the seconds in which everybody still stands, there and back
            f = (2.6 - abs((t + 3 + r.uniform(0, 5.2)) % 5.2 - 2.6)) * fps
        out.append(stuff.put(sc, A, f, (x, y, z), yaw, seed=k, scale=float(r.uniform(.95, 1.03)), tint=dye(int(r.integers(1 << 30))), mirror=what in ("look", "thing", "staff", "bag") and r.random() < .5, lod=0 if near else 1, hairs=near))
    return out


def side(t):
    """second camera for the clip in motion: eye height, between the two lanes, looks at the front row of the plaza from 6 m; drifts a little so that depth is felt"""
    t = t - film.END if t > 20 else t
    p = np.array([-5.6 + .10 * t, -28.7, 1.50])
    return p, np.array([-4.6 + .10 * t, -21.0, 1.06]), film.LENS


if os.environ.get("PEOPLE_VIEW") == "side":                              # PEOPLE_VIEW=side ./W ... src/film/run.py people 0.0 5.0 ... from=move1_side
    CAMERA = "side"
    if not hasattr(film, "cam_"):
        film.cam_ = film.cam
        film.cam = lambda w, t: side(float(t)) if w == "side" else film.cam_(w, t)


def load(sc, t, q="draft"):
    """plain wet street and simple light of the same kind as in the city; PEOPLE_VIEW=side: the real square with the second camera"""
    if CAMERA == "side":
        from city import scene as city
        return city.load(sc, t, q)
    from people import street
    street.build(sc, t, q)
    add(sc, t, q)
    return {"fstop": 4, "focus": 20}
