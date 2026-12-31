"""The whole wall at any second (18.2 to about 21.6 with real rooms). load(sc, t, q): rooms are built once and then live (life.py), also for film/run.py.
Environment: WALL_UNTIL=20.5  for a film: last second of this stretch   WALL_ONLY=heron,beetles  only these rooms   WALL_CELLS=0,0/1,0  only these places   WALL_NOFRONT=1 without the weak light in front   WALL_BEAM=0 narrow lamps as they are built   WALL_FINE=0 rooms as they are built, not lighter (light.py)"""
import importlib
import math
import os
import sys
import time
import traceback

import numpy as np

sys.path.insert(0, "/root/worlds/src")
from common import box, film
from wall import screen

ROOT = "/root/worlds"
if os.environ.get("WALL_SIDE"):                                     # nine rooms three by three before a camera that stands still, to judge their movement (move1_side)
    film.cam = lambda world, t: (np.array([0, box.FRONT - 3.04 * box.PX / 2 / film.HALF, 0.0]), np.zeros(3), film.LENS)
#        place: (helper, room, mirrored)
HOME = {(-1, 0): ("wall", "heron", 0), (1, 0): ("wall", "beetles", 0), (0, -1): ("wall", "angler", 0), (3, 1): ("wall", "hare", 0),
        (0, 1): ("wallb", "giant", 0), (-1, 1): ("wallb", "sloth", 0), (1, 1): ("wallb", "plant", 0), (1, -1): ("wallb", "tortoise", 0), (-2, 1): ("wallb", "walrus", 0), (2, 1): ("wallb", "pangolin", 0),
        (-1, -1): ("wallc", "mole", 0), (-2, 0): ("wallc", "mushrooms", 0), (2, 0): ("wallc", "snail", 0), (-2, -1): ("wallc", "hermit", 0), (2, -1): ("wallc", "stick", 0)}
# upper and lower row of the first view (19.9 s): in these 25 places nobody sits more than twice, the second one at least three places away, mirrored and with another seed (other film, other alphabet, other moment of typing)
SECOND = {(-2, 2): ("wallc", "snail", 1, 1), (-1, 2): ("wallc", "stick", 1, 2), (0, 2): ("wallb", "tortoise", 1, 1), (1, 2): ("wallc", "hermit", 1, 2), (2, 2): ("wall", "heron", 1, 1),
          (-2, -2): ("wall", "beetles", 1, 1), (-1, -2): ("wallb", "pangolin", 1, 1), (0, -2): ("wallb", "plant", 1, 2), (1, -2): ("wallc", "mushrooms", 1, 1), (2, -2): ("wallb", "sloth", 1, 1)}
WET = {"heron": 1.0, "snail": .9, "angler": .6, "walrus": .5, "reef": .9, "mole": .3, "mushrooms": .6, "hermit": .5}
SOOT = {"pangolin": 1.0, "snail": .6, "beetles": .4, "hare": .3}
SEEDS = 3
FSTOP = None
OVER = (21.5, 21.7) if film.HOLD else (21.2, 21.45)                  # seconds in which the wall goes over from real rooms to cards (far.py, mix.py). With WALL_HOLD=1 the camera is later there: the rooms are as small at 21.5 as they are without it at 21.2
E = os.environ                                                      # by this name for what does not change the look: run.py writes every variable it finds after "environ" into the recipe of a folder, and WALL_UNTIL is another one in every stretch


def old(t):
    """the second at which the camera without WALL_HOLD sees as many rooms as now at t: for everything that depends on how small the rooms are"""
    if not film.HOLD or not 18.85 < t < 23.35:                      # outside of this the two cameras are the same (third form of the lead, 16:20)
        return t
    if "sum" not in _OLD:
        _OLD["sum"] = np.concatenate([[0.0], np.cumsum(film._build()) * film._dt])
    return float(np.interp(float(film._cum(t)), _OLD["sum"], np.arange(film._n + 1) * film._dt))


_OLD = {}
MEANS = f"{ROOT}/cache/wall/means.json"
LIMITS = {"giant": (.08, .20), "plant": (.08, .20), "heron": (.07, .17), "snail": (.07, .17), "angler": (.050, .15), "beetles": (.080, .15), "hermit": (.07, .14)}      # mean brightness allowed; all others .070 to .15
TUNE = {}                                                         # by hand on top: {"tortoise": 1.3}


def means():
    import json
    try:
        return json.load(open(MEANS))
    except (OSError, ValueError):
        return {}


def remember(room, seed, rgb):
    """mean colour of a room without factor. Several jobs may write at the same time"""
    import fcntl
    import json
    with open(MEANS + ".lock", "w") as l:
        fcntl.flock(l, fcntl.LOCK_EX)
        m = means()
        m[f"{room}_{seed}"] = [float(v) for v in rgb]
        json.dump(m, open(MEANS + ".tmp", "w"), indent=0)
        os.replace(MEANS + ".tmp", MEANS)


def factor(room, seed):
    """one number per room that brings its light into the common range"""
    m = means().get(f"{room}_{seed}") or means().get(f"{room}_0")
    if not m:
        return 1.0
    y = .2126 * m[0] + .7152 * m[1] + .0722 * m[2]
    lo, hi = LIMITS.get(room, (.070, .15))
    return float(np.clip(lo / y if y < lo else hi / y if y > hi else 1.0, .25, 5.0)) * TUNE.get(room, 1)


def mean(room, seed):
    """mean colour as it is in the wall, for the light on the copper"""
    m = means().get(f"{room}_{seed}") or means().get(f"{room}_0") or [.08, .06, .045]
    f = factor(room, seed)
    y = .2126 * m[0] + .7152 * m[1] + .0722 * m[2]
    return tuple((.65 * y + .35 * v) * f for v in m)                   # mostly without the room's hue: copper beside a fire stays copper and does not shine like a strip of light


def _scale(m, k):
    """everything that shines in this material times k"""
    nt = m.node_tree
    for n in list(nt.nodes):
        s = n.inputs.get("Strength") if n.type == "EMISSION" else n.inputs.get("Emission Strength") if n.type == "BSDF_PRINCIPLED" else None
        if s is None:
            continue
        if s.is_linked:
            x = nt.nodes.new("ShaderNodeMath")
            x.operation = "MULTIPLY"
            x.inputs[1].default_value = k
            nt.links.new(s.links[0].from_socket, x.inputs[0])
            nt.links.new(x.outputs[0], s)
        else:
            s.default_value *= k


def _shines(m):
    for n in m.node_tree.nodes:
        s = n.inputs.get("Strength") if n.type == "EMISSION" else n.inputs.get("Emission Strength") if n.type == "BSDF_PRINCIPLED" else None
        if s is not None and (s.is_linked or s.default_value > 0):
            return True
    return False


def gain(coll, f):
    """all lamps and shining surfaces of a room times f; the laptop's screen stays (it is picked up at most by half)"""
    if abs(f - 1) < .02:
        return
    done = set()
    for o in coll.all_objects:
        if o.type == "LIGHT" and o.data.name not in done:
            done.add(o.data.name)
            o.data.energy *= f
        for sl in getattr(o, "material_slots", []):
            m = sl.material
            if m is None or m.name in done or not m.use_nodes:
                continue
            done.add(m.name)
            if not m.get("gain"):
                m["gain"] = k = 1 + (f - 1) * (.35 if m.name.startswith("SCREEN") else 1)
                _scale(m, k)


def found(coll):
    """Cycles chooses its lamps by their watts and does not know that a lamp with a narrow beam (stick 3 degrees, mushrooms 8, hermit 14) is hundreds of times brighter inside its beam. Among the lamps of the whole wall
    such a beam is hardly ever asked: lit twigs come and go from picture to picture, and what is missing gets darker still (rare strong hits are clamped). So the lamp says K times its watts and its shader gives 1/K back
    where the choice cannot see it. Measured in the whole wall at 21.4 s, 2560x1440, 128 samples (beamcut.py): two noises of the stick's room (2,-1) differ by
    31 -> 20 steps of 255 (256 samples: 28 -> 17), its brightness 51 -> 63 (card 76), neighbours 8.1 -> 8.2 and light -.5 % (mole and angler -3 %). After gain()"""
    if os.environ.get("WALL_BEAM") == "0":
        return
    done = set()
    for o in coll.all_objects:
        L = o.data if o.type == "LIGHT" else None
        if L is None or L.type != "AREA" or L.spread > math.radians(20) or L.name in done or L.get("found"):
            continue
        done.add(L.name)
        a = L.spread / 2
        K = min(1000.0, math.tan(a) / (math.tan(a) - a) / 3)        # how much brighter than an open lamp in the middle of the beam, 1000 at most
        L.energy *= K
        L["found"] = K
        L.use_nodes = True
        t = L.node_tree
        t.nodes.clear()
        e, out, ray, m = (t.nodes.new(k) for k in ("ShaderNodeEmission", "ShaderNodeOutputLight", "ShaderNodeLightPath", "ShaderNodeMath"))
        m.operation, m.inputs[1].default_value, m.inputs[2].default_value = "MULTIPLY_ADD", 1e-9, 1 / K      # not a plain number: that one the choice would read
        for x, y in ((ray.outputs["Ray Length"], m.inputs[0]), (m.outputs[0], e.inputs[1]), (e.outputs[0], out.inputs[0])):
            t.links.new(x, y)
        print(f"FOUND {o.name}: {math.degrees(L.spread):.0f} degrees, counts {K:.0f} times", flush=True)


STEPS = 4                                                           # brightness levels while a room goes dark or bright


def levels(cells, t):
    """after the lids: how strongly the lamps of every place burn at second t, 0..1, from common/rooms.py (each room a little later, up to .8 s). In steps, places with the same step share their lamps"""
    from common import rooms
    if t < film.LID["wall"] or not cells:
        return {c: 1.0 for c in cells}
    I, J = np.array([c[0] for c in cells]), np.array([c[1] for c in cells])
    on = np.round(np.clip(rooms.light(I, J, t)[0], 0, 1) * STEPS) / STEPS
    return {c: float(v) for c, v in zip(cells, on)}


def by_box(coll):
    """shining surfaces read how bright they are from their box (property "lit" of the empty that places the room). One material for all levels: Cycles would store every mesh again for a second material"""
    for o in coll.all_objects:
        for sl in getattr(o, "material_slots", []):
            m = sl.material
            if m is None or not m.use_nodes or m.get("by_box") or not _shines(m):
                continue
            m["by_box"] = 1
            nt = m.node_tree
            at = nt.nodes.new("ShaderNodeAttribute")
            at.attribute_name, at.attribute_type = "lit", "INSTANCER"
            for n in list(nt.nodes):
                s = n.inputs.get("Strength") if n.type == "EMISSION" else n.inputs.get("Emission Strength") if n.type == "BSDF_PRINCIPLED" else None
                if s is None or not (s.is_linked or s.default_value > 0):
                    continue
                x = nt.nodes.new("ShaderNodeMath")
                x.operation = "MULTIPLY"
                if s.is_linked:
                    nt.links.new(s.links[0].from_socket, x.inputs[0])
                else:
                    x.inputs[0].default_value = s.default_value
                nt.links.new(at.outputs["Fac"], x.inputs[1])
                nt.links.new(x.outputs[0], s)


def burn(coll, level, cache):
    """the room with its lamps at this level: the same objects, only the lamps are copies"""
    import bpy
    if level >= 1:
        return coll
    key = (coll.name, level)
    if key not in cache:
        new = bpy.data.collections.new(f"{coll.name}_{level:.2f}")
        for o in coll.all_objects:
            if o.type == "LIGHT":
                q = o.copy()
                q.data = o.data.copy()
                q.data.energy *= level
                new.objects.link(q)
            elif o.name not in new.objects:
                new.objects.link(o)
        cache[key] = new
    return cache[key]


def exists(who, room):
    return os.path.exists(f"{ROOT}/src/{who}/room_{room}.py")


def plan(R=22):
    """which room stands where: {(i, j): (helper, room, mirrored, seed)}. The same for every second. The hare stands only once"""
    r = np.random.default_rng(2026)
    P = {k: (*v, 0) for k, v in HOME.items() if exists(v[0], v[1])}
    P.update({k: v for k, v in SECOND.items() if exists(v[0], v[1])})
    kinds = [(v[0], v[1]) for v in HOME.values() if v[1] != "hare" and exists(v[0], v[1])]
    if not kinds:
        return P
    where = {k: [] for k in kinds}
    for c, v in P.items():
        if (v[0], v[1]) in where:
            where[(v[0], v[1])].append((c, v[2], v[3]))
    cells = sorted(((i, j) for i in range(-R, R + 1) for j in range(-R, R + 1) if (i, j) != (0, 0) and (i, j) not in P), key=lambda c: (max(abs(c[0]), abs(c[1])), r.random()))
    for (i, j) in cells:
        s = []
        for k in kinds:
            d = min((math.hypot(i - c[0], j - c[1]) for c, *_ in where[k]), default=9)
            s.append(min(d, 4.2) + .35 * r.random())
        k = kinds[int(np.argmax(s))]
        near = sorted(where[k], key=lambda e: math.hypot(i - e[0][0], j - e[0][1]))[:2]
        used = {(e[1], e[2]) for e in near}
        opts = [(m, q) for m in (0, 1) for q in range(SEEDS) if (m, q) not in used]
        m, q = opts[int(r.integers(len(opts)))]
        P[(i, j)] = (*k, m, q)
        where[k].append(((i, j), m, q))
    return P


def plan_far(Rx=250, Ry=215):
    """the same plan, further out, as arrays [2 Ry + 1, 2 Rx + 1]: number of the room in KINDS, mirrored, seed. Row 0 is the lowest. The reef is -1"""
    kinds = [v[1] for v in HOME.values() if exists(v[0], v[1])]
    f = f"{ROOT}/cache/wall/plan_far.npz"
    try:
        z = np.load(f)
        near = all(z["K"][j + Ry, i + Rx] == kinds.index(v[1]) and z["M"][j + Ry, i + Rx] == v[2] and z["S"][j + Ry, i + Rx] == v[3] for (i, j), v in plan().items())
        if list(z["kinds"]) == kinds and z["K"].shape == (2 * Ry + 1, 2 * Rx + 1) and near:
            return kinds, z["K"], z["M"], z["S"]
    except (OSError, ValueError, KeyError):
        pass
    r = np.random.default_rng(99)
    pad = 4
    K = np.full((2 * Ry + 1 + 2 * pad, 2 * Rx + 1 + 2 * pad), -9, int)
    M, S = np.zeros_like(K), np.zeros_like(K)
    for (i, j), (_, n, m, s) in plan().items():
        if abs(i) <= Rx and abs(j) <= Ry:
            K[j + Ry + pad, i + Rx + pad], M[j + Ry + pad, i + Rx + pad], S[j + Ry + pad, i + Rx + pad] = kinds.index(n), m, s
    K[Ry + pad, Rx + pad] = -1
    d = np.hypot(*np.meshgrid(np.arange(-pad, pad + 1), np.arange(-pad, pad + 1)))
    d[pad, pad] = 99
    use = np.array([k for k, n in enumerate(kinds) if n != "hare"])
    cells = [(y, x) for y in range(2 * Ry + 1) for x in range(2 * Rx + 1) if K[y + pad, x + pad] == -9]
    cells.sort(key=lambda c: max(abs(c[0] - Ry), abs(c[1] - Rx)))
    for y, x in cells:
        w = K[y:y + 2 * pad + 1, x:x + 2 * pad + 1]
        near = np.full(len(kinds), 4.2)
        on = w >= 0
        np.minimum.at(near, w[on], d[on])
        s = near[use] + .5 * r.random(len(use))
        K[y + pad, x + pad], M[y + pad, x + pad], S[y + pad, x + pad] = use[int(np.argmax(s))], r.integers(2), r.integers(SEEDS)
    K, M, S = (a[pad:-pad, pad:-pad].astype(np.int16) for a in (K, M, S))
    np.savez(f, kinds=np.array(kinds), K=K, M=M, S=S)
    return kinds, K, M, S


def seen(t, pad=.06):
    """places that are in the picture at second t"""
    p, _, _ = film.cam("wall", t)
    d = -p[1] + box.FRONT
    w = d * 2 * film.HALF
    ni, nj = (w / 2 + pad) / box.PX + .5, (w * 9 / 32 + pad) / box.PZ + .5
    return [(i, j) for i in range(-int(ni), int(ni) + 1) for j in range(-int(nj), int(nj) + 1)]


def reef_picture():
    """newest picture of the reef from 18.75 s, when it fills its opening exactly"""
    import glob
    f = [f for n in ("*1875*", "*18.75*") for f in glob.glob(f"{ROOT}/out/reef/{n}.jpg")]
    return max(f, key=os.path.getmtime) if f else None


def reef(sc, t):
    """picture of the reef in its opening, only for looking: the lead puts the real one in"""
    import bpy
    from wall.bl import mesh, N, material
    f = f"{ROOT}/cache/wall/reef_1875.exr"                         # reef_look.py
    if not os.path.exists(f):
        f = reef_picture() or f"{ROOT}/cache/clips/moth_standin.exr"
    m, n = material("REEFPIC")
    tex = n.node("ShaderNodeTexImage", extension="EXTEND")
    tex.image = bpy.data.images.load(f, check_existing=True)
    n.nt.links.new(n.node("ShaderNodeUVMap").outputs[0], tex.inputs[0])
    e = n.node("ShaderNodeEmission", {0: tex.outputs[0], 1: 1.0})
    if E.get("WALL_HOLE"):                                          # the film: the camera sees a hole (alpha 0), join.py puts the living reef of the same second in. The still only lights the copper
        x = n.node("ShaderNodeMixShader")
        n.nt.links.new(n.node("ShaderNodeLightPath").outputs["Is Camera Ray"], x.inputs[0])
        n.nt.links.new(e.outputs[0], x.inputs[1])
        n.nt.links.new(n.node("ShaderNodeHoldout").outputs[0], x.inputs[2])
        e = x
    n.out(e)
    m.cycles.emission_sampling = "FRONT"
    w, h, y = box.W / 2, box.H / 2, box.FRONT + .055
    e, g = (1 - box.W / box.PX) / 2, (1 - box.H / box.PZ) / 2         # the picture reaches from middle of copper to middle of copper
    mesh("REEFPIC", [(-w, y, -h), (w, y, -h), (w, y, h), (-w, y, h)], [(0, 1, 2, 3)], m, None, False, sc.collection, [(e, g), (1 - e, g), (1 - e, 1 - g), (e, 1 - g)])


def load(sc, t, q="draft"):
    import bpy
    from wall import frame
    from wall.bl import lamp
    from common import move
    from wall import life, light
    side = [r for r in os.environ.get("WALL_SIDE", "").split(",") if r]
    P = {(k % 3 - 1, 1 - k // 3): (*next(v for v in HOME.values() if v[1] == r), 0) for k, r in enumerate(side)} if side else plan()      # WALL_SIDE: these nine rooms three by three before a camera that stands still
    only = os.environ.get("WALL_ONLY", "").split(",") if os.environ.get("WALL_ONLY") else None
    last = max(t, float(E.get("WALL_UNTIL", t)))            # a film: everything that comes into the picture up to this second is there from the start
    cells = [tuple(int(v) for v in c.split(",")) for c in os.environ["WALL_CELLS"].split("/")] if os.environ.get("WALL_CELLS") else list(P) if side else seen(last)
    made, times, lit, cache = {}, {}, {c: 1.0 for c in cells} if side else levels(cells, t), {}
    night = t >= film.LID["wall"] and not side
    light.begin(None if side else light.fineness(t))                # from 19.6 s on a room is only as fine as its picture
    for c in cells:
        if c not in P:
            continue
        who, room, m, s = P[c]
        if only and room not in only:
            continue
        k = (who, room, s)
        if k not in made:
            a = time.time()
            try:
                made[k] = importlib.import_module(f"{who}.room_{room}").build(19.9, q, s)
                tidy(made[k], f"{who}/{room}", s == 0)              # first: life starts from the pressed form
                life.dress(made[k], who, room, s)
            except Exception:
                print(f"ROOM {who}/{room} seed {s} failed:")
                traceback.print_exc(limit=-2)
                made[k] = None
            times[k] = round(time.time() - a, 1)
            if made[k]:
                gain(made[k], factor(room, s))
                found(made[k])
                light.room(made[k])
                if night:
                    by_box(made[k])
        if made[k] and lit[c] > 0:                                  # a dark room is not drawn at all
            box.put(sc, burn(made[k], lit[c], cache), *c, bool(m))["lit"] = lit[c]
    if min(lit.values()) < 1:
        print("lit:", round(float(np.mean([v > .5 for v in lit.values()])), 2), "levels made:", len(cache), flush=True)
    print("rooms:", len(cells), "built:", len(made), "slowest:", sorted(times.items(), key=lambda x: -x[1])[:4], flush=True)
    light.end()
    alive = [c for c in made.values() if c]

    def live(t):
        for c in alive:
            life.move(c, t)
    move.call(live)
    if (0, 0) in cells and not side:
        reef(sc, t)
    name = lambda c: "reef" if c == (0, 0) and not side else P.get(c, ("", ""))[1]
    frame.grid(sc, cells, {c: WET.get(name(c), .10) for c in cells}, {c: SOOT.get(name((c[0], c[1])), .10) for c in cells}, numbers=film.distance("reef", t) < 40,
               glow={c: tuple(v * max(lit[c], .02) for v in ((.15, .15, .14) if c == (0, 0) and not side else mean(P[c][1], P[c][3]) if c in P else (.01, .008, .006))) for c in cells})
    if move.FILM[0]:                                                # many pictures: Cycles keeps what stands still, and only the camera is blurred. Otherwise everything is handed over three times for every picture (25 s instead of a few)
        sc.render.use_persistent_data = True
        sc.cycles.use_adaptive_sampling = False                      # stopping early at a noise of .03 lets edges and fine patterns simmer from picture to picture
        if side:
            sc.cycles.use_animated_seed = False                      # still camera: the same grain in every picture, so that only what lives changes
        for o in bpy.data.objects:
            o.cycles.use_motion_blur = o.cycles.use_deform_motion = False
    if not os.environ.get("WALL_NOFRONT"):                          # hardly there: lets the rolled edges read as metal
        move.call(front(sc, t))
    return {"fstop": 8, "focus": lambda t: -film.cam("wall", t)[0][1] + box.FRONT + 1.0}


def front(sc, t):
    """what the copper mirrors: a very weak wide light from the upper left in the emptiness before the wall. The camera itself sees black there"""
    import bpy
    from wall.bl import N, lamp
    d = -film.cam("wall", t)[0][1]
    ob = lamp(sc.collection, "FRONT", (-d * .9, -d * 1.05, d * .8), .9 * d * d, (.66, .80, 1.0), d * .45, "AREA", (0, 0, 0))

    def go(t):                                                      # it goes back with the camera and grows
        d = -film.cam("wall", t)[0][1]
        ob.location, ob.data.energy, ob.data.size = (-d * .9, -d * 1.05, d * .8), .9 * d * d, d * .45
    w = sc.world or bpy.data.worlds.new("W")
    sc.world = w
    n = N(w).clear()
    x, y, z = n.sep(n.node("ShaderNodeTexCoord").outputs["Generated"])
    f = n.math("ADD", n.math("MULTIPLY", x, -.45), n.math("MULTIPLY", z, .75))
    k = n.math("MULTIPLY", n.ramp(f, -.7, .8, .15, 1.0), n.math("SUBTRACT", 1, n.node("ShaderNodeLightPath").outputs[0]))
    n.out(n.node("ShaderNodeBackground", {0: (.75, .86, 1.0), 1: n.math("MULTIPLY", k, .034)}), "ShaderNodeOutputWorld")
    return go


LIM = (2.1435, 1.2155)                                              # half a cell minus the copper case between two rooms


def lamps_in(coll, tell=False):
    """area lamps that reach beyond their room lose the strip that stands outside, and its share of the watts. Their own room never saw that strip (the copper case is in between), but it stands in the neighbour's room
    and burns a spot into the wall there. Lamps in front of the wall stay as they are"""
    from mathutils import Vector
    done = []
    for o in coll.all_objects:
        if o.type != "LIGHT" or o.data.type != "AREA":
            continue
        L, two = o.data, o.data.shape in ("RECTANGLE", "ELLIPSE")
        m = screen._basis(o)
        c, R = np.array(m.translation), np.array(m.to_3x3())
        h = np.array([L.size / 2, (L.size_y if two else L.size) / 2])
        if c[1] + abs(R[1][:2]) @ h < .02:                          # in front of the wall
            continue
        g = np.linspace(-1, 1, 41)
        u, v = (x.ravel()[:, None] for x in np.meshgrid(g * h[0], g * h[1]))
        P = c + u * R[:, 0] + v * R[:, 1]
        good = (np.abs(P[:, 0]) <= LIM[0]) & (np.abs(P[:, 2]) <= LIM[1])
        if good.all():
            continue
        lo, hi = -h, h.copy()                                        # what is left of the lamp along its two sides
        for n, k in enumerate((0, 2)):
            for side in (-1, 1):
                w = R[k][:2] * side                                  # how far each side of the lamp leads outwards
                for q in np.argsort(-np.abs(w) * (hi - lo)):
                    over = side * c[k] + sum(max(w[e] * lo[e], w[e] * hi[e]) for e in (0, 1)) - (LIM[n] - .004)
                    if over <= 0 or abs(w[q]) < 1e-4:
                        break
                    cut = min(over / abs(w[q]), .8 * (hi[q] - lo[q]))
                    if w[q] > 0:
                        hi[q] -= cut
                    else:
                        lo[q] += cut
        share = max(float(good.mean()), .05)
        done.append((o.name, round(L.energy), "at", tuple(round(float(v), 2) for v in c), "size", tuple((2 * h).round(2)), "->", tuple((hi - lo).round(2)), "watts x", round(share, 2)))
        if L.users > 1:
            L = o.data = L.copy()
        if not two:
            L.shape = "RECTANGLE" if L.shape == "SQUARE" else "ELLIPSE"
        L.size, L.size_y = float(hi[0] - lo[0]), float(hi[1] - lo[1])
        L.energy *= share
        way = (lo + hi) / 2
        way = Vector([float(x) for x in R[:, 0] * way[0] + R[:, 1] * way[1]])
        o.matrix_basis.translation += (screen._basis(o.parent) @ o.matrix_parent_inverse).to_3x3().inverted() @ way if o.parent else way
    if tell:
        for d in done:
            print("LAMP CUT", coll.name, *d, flush=True)
    return done


def tidy(coll, name, tell=True):
    """what sticks out of its box is pressed flat against the copper case (only in memory, nobody's files are touched), so that no root, brick or leaf appears next door"""
    lamps_in(coll)
    for o in coll.all_objects:                                      # this lamp leans: one corner stood behind its window pane and lit the milky glass from there, a hard white triangle. It comes in front of the pane
        if o.name.split(".")[0] == "snail_day":
            m = screen._basis(o)
            deep = m.translation[1] + (abs(m[1][0]) * o.data.size + abs(m[1][1]) * o.data.size_y) / 2 - 2.575
            if deep > 0:
                o.location[1] -= deep
    bad = []
    for o in coll.all_objects:
        if o.type not in ("MESH", "CURVES"):
            continue
        M = np.array(screen._basis(o))                               # through all parents: a lid may hang on a laptop
        A, k = (o.data.vertices, "co") if o.type == "MESH" else (o.data.points, "position")
        if not len(A):
            continue
        v = np.empty(len(A) * 3, np.float32)
        A.foreach_get(k, v)
        w = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        lo, hi = w.min(0), w.max(0)
        e = max(-LIM[0] - lo[0], hi[0] - LIM[0], -LIM[1] - lo[2], hi[2] - LIM[1], -.004 - lo[1])
        if e <= .002:
            continue
        bad.append((round(float(e), 3), o.name))
        if abs(np.linalg.det(M[:3, :3])) < 1e-9:
            continue
        if o.data.users > 1:
            o.data = o.data.copy()
            A = o.data.vertices if o.type == "MESH" else o.data.points
        w = np.clip(w, (-LIM[0], -.004, -LIM[1]), (LIM[0], 1e3, LIM[1]))
        A.foreach_set(k, ((w - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T).astype(np.float32).ravel())
        o.data.update_tag()
    if bad and tell:
        print(f"PRESSED BACK in {name}:", sorted(bad, reverse=True)[:6], flush=True)


if __name__ == "__main__":                                         # ./W -p src/wall/scene.py : prints the plan and checks the first view
    P = plan()
    for j in range(4, -5, -1):
        print(" ".join(f"{('*' if P[(i, j)][2] else ' ') + P[(i, j)][1][:7] + str(P[(i, j)][3]) if (i, j) in P else 'REEF':>9}" for i in range(-5, 6)))
    names = {}
    for c, v in P.items():
        names.setdefault(v[1], []).append(c)
    print("nearest same rooms:", {k: round(min((math.hypot(a[0] - b[0], a[1] - b[1]) for n, a in enumerate(v) for b in v[:n]), default=99), 2) for k, v in names.items()})
    view = {}
    for c in [(i, j) for i in range(-2, 3) for j in range(-2, 3) if (i, j) != (0, 0)]:
        view.setdefault(P[c][1], []).append(c)
    for n, v in view.items():
        assert len(v) <= 2, (n, v)
        if len(v) == 2:
            assert math.hypot(v[0][0] - v[1][0], v[0][1] - v[1][1]) >= 3 and P[v[0]][2] != P[v[1]][2] and P[v[0]][3] != P[v[1]][3], (n, v)
    print("first view: nobody more than twice, pairs at least 3 places apart, mirrored, other seed. Pairs:", {n: v for n, v in view.items() if len(v) == 2})
