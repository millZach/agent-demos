"""The happy people. Same calls as worlds/folk.py, so a world changes one line:
    folk = parts.get("folk")          (before: import folk / parts.get("worlds", "folk"))
person(name, col, seed, tone, hair, cloth, kind, size, skirt, curly) -> one object to place, turn, scale and parent; faces +y, feet on z = 0, 1.66 tall at size 1.
person_keys(o, frames, times, phase, beats), face(o, point, lead).  kind: jump, wave, open (hug), lift (with a child held up), hang (under a parachute).
Who comes is chosen by the name (CAST) or, for unknown names, by kind, size and seed. Skin, hair and cloth colours belong to the person: the arguments tone, hair, cloth, skirt, curly are taken and not used."""
import math, os
import bpy
import numpy as np
import clock
HERE = "/root/work/wideopen"; NP = 16
CAST = {"worlds1_p0": "ama_jump", "worlds1_p1": "beni_jump", "worlds2_p0": "yara_jump", "worlds2_p1": "mila_jump", "worlds2_p2": "rosa_wave", "worlds2_p3": "opa_open", "worlds2_p4": "kito_wave", "worlds3_p0": "kito_jump", "worlds3_p1": "ama_open",
        "_father": "tomas_lift", "_mother": "rosa_jump", "_girl": "mila_wave", "_boy": "beni_jump", "_woman": "yara_lift", "_man": "kito_jump", "_flier": "beni_hang"}
US = {"_us6": "us6", "_us14": "us14", "_us30": "us30", "_us75": "us75"}                                      # ourselves at four ages: kind jump (great leaps), open (dance from foot to foot), wave (one arm high, leg behind)
BY = {"jump": ["ama_jump", "yara_jump", "kito_jump", "rosa_jump"], "wave": ["rosa_wave", "kito_wave"], "open": ["opa_open", "ama_open"], "lift": ["yara_lift", "tomas_lift"], "hang": ["beni_hang"], "small jump": ["mila_jump", "beni_jump"], "small wave": ["mila_wave"]}
TALL = dict(ama=1.71, yara=1.66, rosa=1.62, tomas=1.80, opa=1.72, kito=1.92, mila=1.34, beni=1.13, us6=1.17, us14=1.60, us30=1.72, us75=1.66)
have = lambda k: os.path.exists(f"{HERE}/assets/folk_{k}.blend")


def who(name, kind, size, seed):
    kind = {"hug": "open"}.get(kind, kind); k = CAST.get(name) or next((v for e, v in CAST.items() if e[0] == "_" and name.endswith(e)), None)
    me = next((v for e, v in US.items() if name.endswith(e)), None)
    if me:
        L = [f"{me}_{q}" for q in (kind, "open", "jump", "wave")]; return next((q for q in L if have(q)), L[0])
    if name.endswith("_girl") and kind == "jump":
        k = "mila_jump"
    if not k or k.split("_")[1] != kind:
        L = BY.get(("small " if size < .85 else "") + kind) or BY.get(kind) or BY["jump"]; k = L[seed % len(L)]
    if not have(k):                                           # not made yet: somebody who is there
        for q in ([v for v in BY.get(kind, []) if have(v)] or [v for L in BY.values() for v in L if have(v)]):
            return q
    return k


def person(name, col, seed=0, tone=None, hair=None, cloth=None, kind="jump", size=1.0, skirt=1.0, curly=1.0):
    if name.endswith("_child"):                               # the child is part of the one who holds it
        o = bpy.data.objects.new(name, None); o.empty_display_size = .01; col.objects.link(o); return o
    k = who(name, kind, size, seed); C = bpy.data.collections.get("folk_" + k)
    if C is None:
        with bpy.data.libraries.load(f"{HERE}/assets/folk_{k}.blend", link=False) as (a, b):
            b.collections = ["folk_" + k]
        C = b.collections[0]; C.use_fake_user = True
    src = next(o for o in C.objects if o.type == "MESH"); o = src.copy(); o.data = src.data if src.users_collection == (C,) and "used" not in src else src.data.copy(); src["used"] = 1; o.name = name; col.objects.link(o)
    for h in C.objects:
        if h.type == "CURVES":
            q = h.copy(); q.name = f"{name}_{h.name.split('_')[-1]}"; q.parent = o; q.matrix_parent_inverse.identity(); col.objects.link(q)
    t = TALL[k.split("_")[0]] / 1.66 / size; o.scale = (size * min(1.05, max(.95, t)),) * 3; o["folk"] = 1; return o


def face(o, target, lead=0.0):
    """Turns a figure so that it looks towards a point (x, y)."""
    d = np.asarray(target[:2], float) - np.array(o.location[:2]); o.rotation_euler = (0, 0, math.atan2(-d[0], d[1]) + math.radians(lead)); return o


def person_keys(o, fr, T, phase=0.0, beats=2.0):
    """moves a figure (and the fawns of worlds/fawn.py, which have eight plain steps) with the beat"""
    if o.type != "MESH":
        return
    n = NP if "folk" in o else 8; ph = (np.asarray(T, float) / (clock.BEAT * beats) + phase) % 1.0 * n; i = np.floor(ph).astype(int) % n; u = ph - np.floor(ph); W = np.zeros((len(ph), n)); r = np.arange(len(ph))
    if n == 8:
        W[r, i] += 1 - u; W[r, (i + 1) % n] += u
    else:                                                     # a smooth line through the 16 phases
        for d, w in ((-1, (-u + 2 * u ** 2 - u ** 3) / 2), (0, (2 - 5 * u ** 2 + 3 * u ** 3) / 2), (1, (u + 4 * u ** 2 - 3 * u ** 3) / 2), (2, (u ** 3 - u ** 2) / 2)):
            W[r, (i + d) % n] += w
    K = o.data.shape_keys; keys([(K, f'key_blocks["p{k}"].value', W[:, k]) for k in range(n)], fr)
    for h in o.children:
        m = h.modifiers.get("swing")
        if m:
            ids = [s.identifier for s in m.node_group.interface.items_tree if s.in_out == "INPUT" and s.name[0] == "w"]; keys([(h, f'modifiers["swing"].properties.inputs.{ids[k]}.value', W[:, k]) for k in range(n)], fr)


def hands(o, T, phase=0.0, beats=2.0):
    """where silk can be tied to one of ourselves, in the space of the figure (multiply by o.matrix_world): (times, 4, 3) = palm right, palm left, tip of the middle finger right, left"""
    H = np.array(o["hands"]).reshape(NP, 4, 3); ph = (np.asarray(T, float) / (clock.BEAT * beats) + phase) % 1.0 * NP; i = np.floor(ph).astype(int); u = (ph - i)[:, None, None]; a, b, c, d = (H[(i + k) % NP] for k in (-1, 0, 1, 2)); return a * (-u + 2 * u ** 2 - u ** 3) / 2 + b * (2 - 5 * u ** 2 + 3 * u ** 3) / 2 + c * (u + 4 * u ** 2 - 3 * u ** 3) / 2 + d * (u ** 3 - u ** 2) / 2


def keys(rows, frames):
    """straight-line keys for many values of one data block"""
    ob = rows[0][0]; ad = ob.animation_data or ob.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(ob.name); ad.action_slot = ad.action.slots.new(ob.id_type, ob.name)
    a = ad.action; lay = a.layers[0] if a.layers else a.layers.new("L"); st = lay.strips[0] if lay.strips else lay.strips.new(type="KEYFRAME"); ch = st.channelbag(ad.action_slot, ensure=True); f = np.asarray(frames, float)
    for _, path, v in rows:
        old = ch.fcurves.find(path)
        if old:
            ch.fcurves.remove(old)
        c = ch.fcurves.new(path); c.keyframe_points.add(len(f)); co = np.empty(2 * len(f)); co[::2] = f; co[1::2] = v; c.keyframe_points.foreach_set("co", co); c.keyframe_points.foreach_set("interpolation", np.ones(len(f), int)); c.update()


# old callers of worlds/folk.py reach for these two; the movement here is baked, so they change nothing
def poses(kind, ph):
    return {}, (0, 0, 0)


def rot(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])
