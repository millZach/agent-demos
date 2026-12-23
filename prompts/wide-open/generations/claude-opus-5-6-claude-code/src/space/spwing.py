"""How the giant morpho flies: one full slow stroke on every even clock beat (66, 68 ... 92), heard in the sound. Between the strokes it glides and turns a little.
  stroke(t) -> dict(phi = wing angle over flat, vel, bob, sheen, turn)      fly(h, f0, f1, place)      rimmed(h)"""
import math, sys
import numpy as np
import eyes, look
import sppath as P

LIT = (.82, .57, 0.0)          # where the light on the rims comes from, as we see it: right and above, where the clouds are brightest
TWO = 2 * P.BEAT; _t66 = P.B(66)
_K = np.array([(-.10, 76), (0, 51), (.12, 5), (.24, -20), (.31, -21), (.43, -3), (.55, 9), (.70, 34), (.83, 70)]); _x = np.concatenate([_K[:, 0] + i for i in (-1, 0, 1, 2)]); _phi0 = eyes._pchip(_x, np.tile(_K[:, 1], 4)); _w = np.hanning(9)[1:-1]; _w /= _w.sum()
TURN = {66: 0, 68: 0, 70: 0, 72: 10, 74: 6, 76: -6, 78: 6, 80: 16, 82: 2, 84: -16, 86: -8, 88: 0}


def _phi(p): return float(sum(w * _phi0(p + d) for w, d in zip(_w, np.linspace(-.03, .03, 7))))


def calm(t):
    """1 while our hand is in the stream (34.4 to 36.2 s): it flies further off and lifts its wings less high, so that it stays whole in the picture and open to us."""
    f = lambda a, b: (lambda k: k * k * (3 - 2 * k))(min(1, max(0, (t - a) / (b - a)))); return f(34.3, 34.8) * (1 - f(35.98, 36.3))


def early(t):
    """1 until our hand comes (then `calm` takes over at 34.3 s): it lifts its wings to 44 degrees and never shuts them, so that both stay open to us. Before, it stood edge-on as a dark stroke at 1936 to 1944, 1988 to 1996 and 2040 to 2048."""
    k = min(1, max(0, (t - 34.8) / .3)); return 1 - k * k * (3 - 2 * k)


# Before 30.6 s time runs its own way through the beat of its wings: raised as it comes over the lower edge (29.15), one great calm stroke down, wide open on the beat at 29.78, up again, and into the even beat
_first = eyes._pchip([28.0, 28.8, 29.15, 29.78, 30.0, 30.3, 30.6, 30.8, 31.0], [.40, .72, .92, 1.13, 1.28, 1.585] + [(x - P.B(66)) / (2 * P.BEAT) for x in (30.6, 30.8, 31.0)])


def beat(t): return float(_first(t)) if t < 30.8 else (t - _t66) / TWO


def stroke(t):
    amp = 1 - .42 * max(calm(t), early(t))
    x = beat(t); n = math.floor(x + .10); p = x - n; n = 66 + 2 * n; v = (_phi(p + .02) - _phi(p - .02)) / .04 / 420 * (beat(t + .01) - beat(t - .01)) / .02 * TWO; a, b = TURN.get(n - 2, 0) if p < .22 else TURN.get(n, 0), TURN.get(n, 0) if p < .22 else TURN.get(n + 2, 0); k = np.clip((p + 1 - .25) / .70 if p < .22 else (p - .25) / .70, 0, 1); k = k * k * (3 - 2 * k)
    return dict(phi=_phi(p) * (amp if _phi(p) > 0 else 1 - .6 * calm(t)), vel=float(np.clip(v * amp, -1.3, 1.3)), bob=math.sin(2 * math.pi * (p - .21)), sheen=float(np.interp(p, [-.10, -.04, .42, .43], [-1, -.1, 1.35, 3])), turn=a + (b - a) * k, p=p)


def fly(h, f0, f1, place):
    """Keys the giant from butterfly/api.py with these strokes. place(t) -> dict(pos, ahead, up, span)."""
    api = sys.modules[type(h).__module__] if hasattr(sys.modules.get(type(h).__module__), "write") else __import__("parts").get("butterfly"); pf = api.perform; rows = []; sh = []
    for f in range(f0 - 1, f1 + 2):
        t = f / 60; w = place(t); s = stroke(t); late = stroke(t - .035); v = s["vel"]; lift = max(0, -v); R = pf.frame(w["ahead"], w["up"]) @ pf.rx(5.0 * lift - 2.5 * max(0, v)); pp, kk = {}, {}; sh.append(s["sheen"])
        for sd, m in (("R", 1), ("L", -1)):
            for k, q in (("F", s), ("H", late)):
                sw = (-9 + 10 * (q["phi"] + 21) / 97) * (1 if k == "F" else -.25); pp[f"{k}_{sd}"] = pf.mat(pf.ry(-(q["phi"] + (3.4 if k == "F" else 0)) * m) @ pf.rz(sw * m) @ pf.rx(-7 * q["vel"]), [0, 0, 0]); kk[f"{k}_{sd}"] = dict(bend=float(np.clip(-1.15 * late["vel"] + .15, -1.2, 1.3)), twist=float(np.clip(-1.0 * late["vel"], -1.1, 1.1)), ripple=.5 * math.sin(2 * math.pi * s["p"] - 1.2) * min(1, abs(v) + .3))
            pp[f"antenna_{sd}"] = pf.mat(pf.rz(-m * 20) @ pf.rx(22 + 5 * late["vel"]), [0, 0, 0]); kk[f"antenna_{sd}"] = dict(bend=.2 - .35 * late["vel"], side=0.)
            for k in (0, 1, 2):
                claw, back = [np.array(c, float) * [m, 1, 1] for c in pf.TUCK[k]]
                for part, M in zip(("femur", "tibia", "foot"), pf.leg(k, sd, claw, back)): pp[f"leg{k}_{part}_{sd}"] = M
        pp["head"] = pf.mat(pf.rx(-4 - 4 * lift), [0, 0, 0]); pp["abdomen"] = pf.mat(pf.rx(-4 + 9 * late["vel"]), [0, 0, 0]); kk["abdomen"] = dict(curl=.15 - .3 * late["vel"]); rows.append(dict(root=pf.mat(R, w["pos"]), parts=pp, keys=kk, size=w["span"] / .14))
    api.write(h, f0 - 1, rows)
    for k in ("F_R", "F_L", "H_R", "H_L"):
        t = h.parts[k].data.materials[0].node_tree
        if "sheen" in t.nodes: look.keys(t, 'nodes["sheen"].outputs[0].default_value', f0 - 1, sh)


def rimmed(h):
    """A hair-thin glowing rim on those black borders of the giant's wings that point to the light (it runs out to nothing on the far side; all round it looked like a sticker), a fine line where the blue begins and the light that runs out over the scales with every stroke."""
    import mathutils, spkit as kit
    for k in ("F_R", "F_L", "H_R", "H_L"):
        o = h.parts[k]; me = o.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); ln = len(me.loops); lv = np.empty(ln, np.int32); me.loops.foreach_get("vertex_index", lv); le = np.empty(ln, np.int32); me.loops.foreach_get("edge_index", le); use = np.bincount(le, minlength=len(me.edges)); ev = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ev); rim = np.unique(ev.reshape(-1, 2)[use == 1]); kd = mathutils.kdtree.KDTree(max(1, len(rim)))
        for i, j in enumerate(rim): kd.insert(v[j].tolist(), i)
        kd.balance(); d = np.array([kd.find(p.tolist())[2] for p in v], np.float32) if len(rim) else np.full(n, 9., np.float32)
        for name, a_ in (("rim", d * 1000), ("out", np.hypot(v[:, 0], v[:, 1]) / .066)): a = me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT"); a.data.foreach_set("value", a_.astype(np.float32))
        way = v - (v[rim].mean(0) if len(rim) else v.mean(0)); way[:, 2] = 0; way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-6); a = me.attributes.get("away") or me.attributes.new("away", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", way.astype(np.float32).ravel())          # from the middle of the wing outwards
        t = me.materials[0].node_tree; out = next(q for q in t.nodes if q.type == "OUTPUT_MATERIAL"); old = out.inputs[0].links[0].from_socket; N = kit.N(t); im = next(q for q in t.nodes if q.type == "TEX_IMAGE" and q.image and q.image.name.startswith("C_") and "u." in q.image.name)
        turn = t.nodes.new("ShaderNodeVectorTransform"); turn.vector_type = "VECTOR"; turn.convert_from = "OBJECT"; turn.convert_to = "CAMERA"; N.set(turn.inputs[0], N.attr("away", "Vector")); lit = N.ramp(N.dot(N.vec("NORMALIZE", turn.outputs[0]), LIT), .10, .90)          # only the edges that point to the light
        e = N.mul(N.math("EXPONENT", N.mul(N.attr("rim"), -1 / .30)), N.ramp(N.attr("out"), .42, .80), lit); al = im.outputs[1]; line = N.mul(N.ramp(al, .10, .45), N.inv(N.ramp(al, .45, .85))); g = N.div(N.sub(N.attr("out"), N.value("sheen", 3.0)), .15); run = N.mul(N.math("EXPONENT", N.mul(g, g, -1.0)), N.add(.12, al))
        t.links.new(N.shadd(old, N.shadd(N.emit(N.mix(e, (.10, .42, 1.0), (.62, .90, 1.0)), N.mul(N.add(N.mul(e, 1.1), N.mul(line, .22)), N.add(.15, N.mul(N("ShaderNodeLightPath", out="Is Camera Ray"), .85)))), N.emit((.25, .72, 1.0), N.mul(run, .20)))), out.inputs[0]); print("rim", k, n, len(rim), float(d.max()) * 1000)
    return h
