"""people: the healer (seat 5) and seats 2, 3, 4, 6, 7, 8, 9.
  h = load(q, seats=(2, ..., 9))     q "rough" or "final". Loads only what look.RANGE shows: sitting (before 45 s) or the late scene (from 57.6 s)
  animate(h, f0, f1)                 may be called for several stretches of one run
  hearts(h, f0, f1)                  the glowing hearts, 15.4 to 19 s and 58.1 to 63.2 s
  chest(seat, f)                     the place of a heart in the room (metres) at film frame f; needs no asset"""
import os, sys, math
import numpy as np
import bpy, mathutils
import look, clock, cast
from body import BONES, IX

SEATS = cast.SEATS; ROOT = "/root/work/wideopen"; REF = dict(sit=4.0, late=60.0); CLOTHREF = dict(sit=4.0, late=66.0); SPLIT = 45.0
_w = {}


def _world(k, f):
    if (k, f) not in _w:
        _w[k, f] = cast.world(k, f / 60)
    return _w[k, f]


def load(q="final", seats=SEATS, **_):
    r = look.RANGE; phases = ["sit", "late"] if r is None else (["sit"] if r[0] / 60 < SPLIT else []) + (["late"] if r[1] / 60 > SPLIT else []); h = dict(q=q, seats=tuple(seats), sets={}, rough={}); need = []; rf = f"{ROOT}/assets/people_ready.txt"; ready = open(rf).read().split() if os.path.exists(rf) else []        # checked and good enough for others
    for k in seats:
        for ph in phases:
            f = f"{ROOT}/assets/people_{k}_{ph}.blend"
            if os.path.exists(f) and (f"{k}_{ph}" in ready or os.environ.get("PEOPLE_ALL")):
                c = look.append(f, f"people_{k}_{ph}"); o = {x.name[len(f"people_{k}_{ph}_"):].split(".")[0]: x for x in c.objects}; h["sets"][k, ph] = o
                for x in o.values():
                    for m in x.modifiers:
                        if m.type == "SUBSURF":
                            m.render_levels = 0 if q == "rough" else m.render_levels
                if ph == "late":
                    _moves(k, o, r, q)
            else:
                need.append((k, ph))
        if (k, "late") in h["sets"]:
            _cheek(k, h["sets"][k, "late"])
    if need:                                                       # stand-ins for whoever is not finished yet
        c = look.append("assets/people.blend", "people"); names = {f"people_{k}_{'sit' if ph == 'sit' else 'stand'}": (k, ph) for k, ph in need}
        for o in list(c.objects):
            if o.name in names:
                h["rough"][names[o.name]] = o
            else:
                bpy.data.objects.remove(o)
    return h


def _moves(k, o, r, q):
    """The danced and sat-down clothes: one shape per moment, only for this run."""
    d = f"{ROOT}/assets/people_move"; T = np.load(f"{d}/{k}_T.npy"); a, b = (0, len(T) - 1) if r is None else (max(0, np.searchsorted(T, r[0] / 60 - .05) - 1), min(len(T) - 1, np.searchsorted(T, r[1] / 60 + .05) + 1)); a = min(a, len(T) - 2); step = max(1, (b - a) // 70); idx = np.unique(np.append(np.arange(a, b + 1, step), b))
    for n, x in o.items():
        f = f"{d}/{k}_{n}.npy"
        if n.startswith("c_") and os.path.exists(f):
            X = np.load(f, mmap_mode="r"); m = x.data; co = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", co); last = np.array(X[-1]); own = len(last) != len(m.vertices)
            for j, i in enumerate(idx):
                s = x.shape_key_add(name=f"m{j}", from_mix=False); Y = np.array(X[i]); s.data.foreach_set("co", (co.reshape(-1, 3) + np.repeat(Y - last, len(m.vertices) // len(last), 0) if own else Y).astype(np.float32).ravel())
            K = m.shape_keys; K.use_relative = False; x["times"] = [float(v) for v in T[idx]]
            for s in K.key_blocks:
                s.interpolation = "KEY_CARDINAL"


CHEEK = {4: 2.4, 2: 1.4, 5: 1.6}                                        # watts: a little warm light on the cheek that is turned to us, for these faces only (they stand with their backs to the morning, and their laughing has to be seen)


def _cheek(k, o):
    if k in CHEEK:
        L = bpy.data.lights.new(f"people_{k}_cheeklamp", "AREA"); L.shape = "DISK"; L.size = .30; L.color = (1., .60, .32); L.energy = 0.; x = bpy.data.objects.new(L.name, L); o["head"].users_collection[0].objects.link(x)
        c = bpy.data.collections.new(f"people_{k}_cheek")
        for n, y in o.items():
            if n in ("head", "teeth", "eye0", "eye1") or n[:2] in ("b_", "h_"):
                c.objects.link(y)
        x.light_linking.receiver_collection = c; o["cheeklamp"] = x


def _quat(R):
    """Rows of quaternions (w x y z) from matrices, without jumps of sign."""
    q = np.array([mathutils.Matrix(m.tolist()).to_quaternion() for m in R])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    return q


def _put(o, f0, M):
    o.rotation_mode = "QUATERNION"; look.keys(o, "location", f0, M[:, :3, 3]); look.keys(o, "rotation_quaternion", f0, _quat(M[:, :3, :3]))


def _bones(rig, k, f0, W, ref):
    p = cast.person(k); D = W @ np.linalg.inv(ref)[None]
    for b in BONES:
        i = IX[b]; j = ref[i][:3, :3] @ p.J[b] + ref[i][:3, 3]; M = D[:, i]; look.keys(rig, f'pose.bones["{b}"].location', f0, M[:, :3, :3] @ j + M[:, :3, 3] - j); look.keys(rig, f'pose.bones["{b}"].rotation_quaternion', f0, _quat(M[:, :3, :3]))


def animate(h, f0, f1):
    a = f0 - 1; F = np.arange(f0 - 1, f1 + 2); t = F / 60; n = len(F); late = t > SPLIT; both = len({ph for _, ph in list(h["sets"]) + list(h["rough"])}) > 1
    for (k, ph), o in h["rough"].items():
        look.keys(o, "scale", a, np.repeat(np.where(late == (ph == "late"), 1., 0.), 3).reshape(n, 3))
    for (k, ph), o in h["sets"].items():
        here = late == (ph == "late")
        if both:
            for m, x in o.items():
                if x.type in ("MESH", "CURVES"):
                    look.keys(x, "scale", a, np.repeat(np.where(here, 1., 0.), 3).reshape(n, 3))
        if not here.any():
            continue
        p = cast.person(k); g = np.where(here, F, F[here][0]); W = np.stack([_world(k, int(f)) for f in g]); ref = cast.ref(k, REF[ph]); _bones(o["rig"], k, a, W, ref); tg = g / 60
        if "clothrig" in o:
            rc = cast.ref(k, CLOTHREF[ph]); Wc = np.where((tg > CLOTHREF[ph])[:, None, None, None], W, rc[None]); _bones(o["clothrig"], k, a, Wc, rc)
            for x in o.values():
                if "times" in x:
                    ts = np.array(x["times"]); look.keys(x.data.shape_keys, "eval_time", a, np.interp(tg, ts, np.arange(len(ts)) * 10.))
        E = [cast.face(k, s) for s in tg]
        for x in [o["head"]] + [o[n] for n in ("b_brows", "b_lashes", "b_beard") if n in o]:
            for s in E[0]:
                look.keys(x.data.shape_keys, f'key_blocks["{s}"].value', a, [e[s] for e in E])
        ln = np.array([cast.lines(e) for e in E]); nt = o["head"].material_slots[0].material.node_tree
        for i, s in enumerate(("smile_lines", "brow_lines")):
            look.keys(nt, f'nodes["{s}"].outputs[0].default_value', a, ln[:, i])
        look.keys(o["teeth"].data.shape_keys, 'key_blocks["jaw"].value', a, [e["jaw"] for e in E]); H = np.repeat(np.eye(4)[None], n, 0); H[:, :3, 3] = p.hc; Mh = W[:, IX["head"]] @ H; _put(o["teeth"], a, Mh)
        for x in (o[n] for n in ("b_brows", "b_lashes", "b_beard", "j_rings") if n in o):
            _put(x, a, Mh)
        for j in (0, 1):
            e = np.repeat(np.eye(4)[None], n, 0); e[:, :3, 3] = np.array(o[f"eye{j}"]["at"])
            for i, s in enumerate(tg):
                y, pi = cast.gaze(k, s); e[i, :3, :3] = np.array(mathutils.Euler((math.radians(pi), 0, math.radians(-y)), "XYZ").to_matrix())
            _put(o[f"eye{j}"], a, Mh @ e)
        nt = o["eye0"].material_slots[0].material.node_tree; sh = np.array([cast.shine(k, s) for s in tg])
        for i in (0, 1):
            if f"shine{i}" in nt.nodes:
                look.keys(nt, f'nodes["shine{i}"].outputs[0].default_value', a, sh[:, i])
        rel = np.linalg.inv(Mh) @ W[:, IX["chest"]] @ H; turn = np.unwrap(np.array([mathutils.Matrix(m[:3, :3].tolist()).to_euler("XYZ") for m in rel]), axis=0)
        if ph == "late" and any("follow" in x.modifiers for m, x in o.items() if m.startswith("h_")):      # long hair swings a moment behind the dance, sideways only, so that it stays on the clothes
            cx = lambda w: w[:3, :3] @ p.J["chest"] + w[:3, 3]; L = np.array([cx(_world(k, int(f) - 5)[IX["chest"]]) - cx(w[IX["chest"]]) for f, w in zip(g, W)]); ax = W[:, IX["chest"]][:, :3, 0]; ax = ax / np.linalg.norm(ax, axis=1, keepdims=True); sw = np.tanh((L * ax).sum(1) * .65 / .022) * .022; rel = rel.copy(); rel[:, :3, 3] += np.einsum("nji,nj->ni", Mh[:, :3, :3], ax * sw[:, None])
        for m, x in o.items():
            if m.startswith("h_"):
                M = Mh
                _put(x, a, M)
                if "follow" in x.modifiers:
                    ids = [s.identifier for s in x.modifiers["follow"].node_group.interface.items_tree if s.in_out == "INPUT" and s.socket_type == "NodeSocketVector"]; look.keys(x, f'modifiers["follow"]["{ids[0]}"]', a, rel[:, :3, 3]); look.keys(x, f'modifiers["follow"]["{ids[1]}"]', a, turn)
        if "cheeklamp" in o:
            import eyes
            M = np.repeat(np.eye(4)[None], n, 0)
            for i, s in enumerate(tg):
                c = Mh[i, :3, 3] + np.array([0, 0, -.01]); d = np.array(eyes.eye(s)["pos"]) - c; d[2] = 0; d /= np.linalg.norm(d); w = math.radians(48); d = np.array([d[0] * math.cos(w) - d[1] * math.sin(w), d[0] * math.sin(w) + d[1] * math.cos(w), .22]); z = d / np.linalg.norm(d); x = np.cross([0, 0, 1.], z); x /= np.linalg.norm(x); M[i, :3, :3] = np.stack([x, np.cross(z, x), z], 1); M[i, :3, 3] = c + z * .85
            _put(o["cheeklamp"], a, M); look.keys(o["cheeklamp"].data, "energy", a, [CHEEK[k] * clock.smooth(58.3, 59.0, s) * (1 - clock.smooth(62.9, 64.2, s)) for s in tg])
        if "leaves" in o:
            if ph == "sit":
                HH = np.repeat(np.eye(4)[None], n, 0); HH[:, :3, 3] = p.J["handR"]; HH[:, :3, 0] = p.inhand("R", (1, 0, 0)) - p.inhand("R", (0, 0, 0)); HH[:, :3, 1] = p.inhand("R", (0, 1, 0)) - p.inhand("R", (0, 0, 0)); HH[:, :3, 2] = p.inhand("R", (0, 0, 1)) - p.inhand("R", (0, 0, 0)); HH[:, :3, :3] /= p.hand; _put(o["leaves"], a, W[:, IX["handR"]] @ HH)
                look.keys(o["leaves"].data.shape_keys, 'key_blocks["swish"].value', a, [np.clip((cast.shake(s - .035) - cast.shake(s - .085)) * .9 + .10 * math.sin(s * 71) * abs(cast.shake(s - .03) - cast.shake(s - .09)), -1.2, 1.2) for s in tg])
            else:                                                     # laid down beside her
                M = np.eye(4); M[:3, :3] = np.array(mathutils.Euler((math.radians(8), 0, math.radians(35))).to_matrix()); M[:3, 3] = (.42, 3.35, cast.MAT + .03); _put(o["leaves"], a, np.repeat(M[None], n, 0))


def hearts(h, f0, f1):
    F = np.arange(f0 - 1, f1 + 2); v = np.array([cast.heart(f / 60) for f in F])
    for (k, ph), o in h["sets"].items():
        seen = set()
        for x in o.values():
            for s in getattr(x, "material_slots", ()):
                m = s.material
                if m and m.name not in seen and m.node_tree and "Heart" in m.node_tree.nodes:
                    seen.add(m.name); look.keys(m.node_tree, 'nodes["Heart"].outputs[0].default_value', f0 - 1, v * 1.5)
        L = o["heartlamp"]; look.keys(L.data, "energy", f0 - 1, v * 1.5); look.keys(L, "location", f0 - 1, [cast.chest(k, f / 60, .17) for f in F])


def chest(seat, f):
    return cast.chest(seat, f / 60)
