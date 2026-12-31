"""Life in the rooms of `wall` and `wallc`, with the tools of wallb/move.py: a room is built once, then set to any second.

    coll = room_heron.build(19.9, "draft", 0)
    life.dress(coll, "wall", "heron", 0)      # once, right after build
    life.move(coll, 20.6)                     # any room of the wall, also those of wallb

What moves is a function of the film's second alone. Here: lids and screens of all rooms, and the bodies (bodies.py)."""
import re

import numpy as np

from common import film
from wallb import move as W
from wall import screen

CLICK, SHUT = screen.CLICK, screen.SHUT
if film.HOLD:                                                        # second version of the wall: the first ring is seen longer, everybody's click has to be readable. All 15 rooms ask this one clock
    def _tap(self, t, hand=None):
        """as in wallb/move.py, but at the click the hand goes up higher and slower, strikes at 20.25, comes off the key again and settles"""
        k = self.keys if hand is None else self.keys[hand::2]
        a = np.exp(-((t - k + .070) / .036) ** 2).sum()
        if hand in (0, None):
            a += 2.5 * np.exp(-((t - CLICK + .145) / .070) ** 2) + 1.1 * np.exp(-((t - CLICK - .180) / .085) ** 2)
        return float(min(a, 2.5))
    W.Clock.tap = _tap
TIPS = {}                                                            # collection -> ([(bone, its tip at rest)], pose(t), clock, lid): for life_check.py


def move(coll, t):
    return W.move(coll, t)


def base(o):
    return o.name.split(".")[0]


def find(coll, name):
    return [o for o in coll.all_objects if base(o) == name]


def dress(coll, who, room, seed):
    """takes a freshly built room of wall or wallc and gives it its movement. wallb's rooms have theirs already"""
    if who == "wallb":
        return coll
    from wall import bodies
    W.MOVES[coll.name] = []
    clock, lid = laptop(coll, room)
    if room in bodies.ALL and clock is not None:
        o = bodies.Den(coll)
        TIPS[coll.name] = (*bodies.ALL[room](o, seed, clock, lid), clock, lid)
        if room == "mole":
            bodies.flames(o, seed)
        stick_patterns(coll)
    return coll


def on(coll, f):
    W.MOVES[coll.name].append(f)


def stick_patterns(coll):
    """materials that take their pattern from the place of a point would swim over a skin that moves: they get the place at rest instead"""
    mats = {}
    for ob in coll.all_objects:
        if ob.type in ("MESH", "CURVES"):
            for k in ob.material_slots:
                if k.material and k.material.node_tree:
                    mats.setdefault(k.material, []).append(ob)
    for m, obs in mats.items():
        if not any(ob.data.get("moved") for ob in obs) and not m.get("rest"):
            continue
        n = m.node_tree
        if not m.get("rest"):
            links = [l for q in n.nodes if q.type == "TEX_COORD" and not q.object for l in q.outputs["Object"].links]
            if not links:
                continue
            a = n.nodes.new("ShaderNodeAttribute")
            a.attribute_name = "rest"
            for to in [l.to_socket for l in links]:
                n.links.new(a.outputs["Vector"], to)
            m["rest"] = 1
        for ob in obs:
            if "rest" not in ob.data.attributes:
                P, _ = W.rest_of(ob)
                ob.data.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", P.ravel())


def laptop(coll, room):
    """lid and picture. The room must have been built with an open lid (before 21.4 s)"""
    from mathutils import Matrix
    lids = [o for o in coll.all_objects if base(o) == "LID"]
    scr = [o for o in coll.all_objects if base(o) == "SCREEN"]
    if not lids or not scr:
        print("LIFE no laptop in", coll.name, flush=True)
        return None, None
    lid, ob = lids[0], scr[0]
    m = ob.material_slots[0].material
    tex = next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
    e = next(n for n in m.node_tree.nodes if n.type == "EMISSION")
    s, scene, mute = re.match(r"APP_(-?\d+)_(.*)([01])_\d+_[01]{2}", tex.image.name).groups()
    s, scene, mute = int(s), None if scene == "None" else scene, mute == "1"
    P = np.array([v.co for v in ob.data.vertices])                   # open: lower left, lower right, upper right, upper left
    n = np.cross(P[1] - P[0], P[3] - P[0])
    lean = np.degrees(np.arcsin(n[2] / np.linalg.norm(n)))
    rest, clock = lid.matrix_basis.copy(), W.Clock(s)
    state = {}

    def f(t):
        if room == "hare":                                           # the one who has not posted anything: still open, still nothing written
            t = min(t, 20.2)
        k = clock.lid(t)
        if state.get("k") != k:
            lid.matrix_basis = rest @ Matrix.Rotation(np.radians((90 + lean) * k), 4, "X")
            state["k"] = k
        if "strength" not in state:                                  # after gain()
            state["strength"] = [(i, i.default_value) for i in _strengths(m, e)]
        for i, v in state["strength"]:
            w = v if k < 1 else 0.0
            if i.default_value != w:
                i.default_value = w
        im = screen.image(s, clock.own(t), scene, mute)
        if tex.image != im:
            tex.image = im
    on(coll, f)
    from wall import bodies
    M = lambda o: np.array(screen._basis(o))
    P_ = [np.c_[W.rest_of(o)[0], np.ones(len(o.data.vertices))] @ M(o).T for o in coll.all_objects if o.type == "MESH" and o.parent == lid]
    return clock, bodies.Lid(rest, lean, clock, np.concatenate(P_)[:, :3])


def _strengths(m, e):
    """the numbers that make the screen shine, also when gain() or by_box() put a node before them"""
    i = e.inputs[1]
    if not i.is_linked:
        return [i]
    n = i.links[0].from_node
    return [q for q in n.inputs if not q.is_linked and q.type == "VALUE"][:1]
