"""his black coat in the sun: every dark hair used to shine a little, so direct sunlight made the whole back an even grey.  Now most strands hardly shine and stay deep black,
and about one strand in six (hairs whose roots stand within a few millimetres) is smooth and shines brightly, as in real wet black dog hair.  The short hair of his face and legs keeps an even, soft shine.
White and mixed hairs stay as they are."""
import math, numpy as np
def strand(pts, mm, seed):
    """one random number 0..1 for all hairs that grow within the same few millimetres; taken from the coat at rest, so every program and every picture gets the same strands"""
    q = np.floor(pts / (mm / 1000) + np.random.default_rng(seed).normal(0, .18, pts.shape)).astype(np.int64); h = (q[:, 0] * 73856093) ^ (q[:, 1] * 19349663) ^ (q[:, 2] * 83492791); h = (h ^ (h >> 13)) * 1274126177 & 0xffffffff; h = (h ^ (h >> 16)) & 0xffff; return (h / 65535.).astype(np.float32)
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def coat(ob, mm=4., lo=.2, hi=2.6, share=.18, rlo=.26, rhi=.13, rr=.24, short=(18., 40.), slo=.7, shi=1.25, srhi=.2):
    """ob: the hair object.  lo, hi: strength of the shine of the many and of the few (1 = as before); rlo, rhi: how rough they are; short: below and above these lengths in mm a hair counts as short or long; slo, shi, srhi: the same for short hair"""
    hc = ob.data; m = next(x for x in hc.materials if x and x.name.startswith("dg30 hair")); N = m.node_tree.nodes; L = m.node_tree.links; b = next(x for x in N if x.type == "BSDF_HAIR_PRINCIPLED")
    n = len(hc.curves); of = np.empty(n + 1, np.int32); hc.curve_offset_data.foreach_get("value", of); a = hc.attributes["position"].data; p = np.empty(len(a) * 3, np.float32); a.foreach_get("vector", p); p = p.reshape(-1, 3)
    d = np.zeros(len(p), np.float32); d[1:] = np.linalg.norm(np.diff(p, axis=0), axis=1); d[of[:-1]] = 0; le = np.add.reduceat(d, of[:-1]) * 1000          # the length of every hair in mm
    lg = smooth(le, *short); s = smooth(strand(p[of[:-1]], mm, int(mm * 10)), 1 - share - .1, 1 - share + .1); mixed = lambda u, v, t: u + (v - u) * t
    g = mixed(mixed(slo, shi, s), mixed(lo, hi, s), lg); q = mixed(mixed(rlo, srhi, s), mixed(rlo, rhi, s), lg)
    for k, v in (("strand_ior", 1 + .195 * g), ("strand_rough", q)):
        if k in hc.attributes: hc.attributes.remove(hc.attributes[k])
        hc.attributes.new(k, "FLOAT", "CURVE").data.foreach_set("value", v.astype(np.float32))
    def new(t): x = N.new(t); x.name = "coat " + x.name; return x
    S = {i: b.inputs[i].links[0].from_socket for i in ("Color", "Roughness", "IOR")}; gr = new("ShaderNodeRGBToBW"); L.new(S["Color"], gr.inputs[0]); dk = new("ShaderNodeMapRange"); L.new(gr.outputs[0], dk.inputs["Value"])
    for k, v in (("From Min", .03), ("From Max", .12), ("To Min", 1), ("To Max", 0)): dk.inputs[k].default_value = v
    for i, k in (("IOR", "strand_ior"), ("Roughness", "strand_rough")): t = new("ShaderNodeAttribute"); t.attribute_name = k; x = new("ShaderNodeMix"); L.new(dk.outputs[0], x.inputs[0]); L.new(S[i], x.inputs[2]); L.new(t.outputs["Fac"], x.inputs[3]); L.new(x.outputs[0], b.inputs[i])
    b.inputs["Radial Roughness"].default_value = rr
    for l in list(b.inputs["Offset"].links): L.remove(l)
    b.inputs["Offset"].default_value = math.radians(2.5); print("coat: %d hairs, %.2f of them short, strands of %.1f mm, %.2f of them shine, %s %s %s %s, lengths %s mm" % (n, 1 - lg.mean(), mm, share, lo, hi, rlo, rhi, np.percentile(le, [5, 25, 50, 75, 95]).round(0)), flush=True)
def read(a, k, w): x = np.empty(len(a) * w, np.float32); a.foreach_get(k, x); return x.reshape(-1, w) if w > 1 else x
def front(v, wide=.05, pad=1.6, up=.5):
    """the front of the muzzle a little broader and squarer.  wide: how much broader (share); pad: millimetres the whisker pads stand out; up: millimetres they stand higher"""
    x, y, z = (v * 1000).T; a = np.abs(x); f = np.exp(-((y - 97) / np.where(y < 97, 20., 15.)) ** 2); side = smooth(a, 7, 17); return np.stack([np.sign(x) * (a * (1 + wide * f) + pad * f * side * smooth(-z, 42, 54)), y, z + up * f * side], 1).astype(np.float32) / 1000
def blotch(p, L, seed):
    """soft random blotches about L mm large, 0..1"""
    G = np.random.default_rng(seed).random((32, 32, 32)); q = p / L + 100; i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + G[(i[:, 0] + a) % 32, (i[:, 1] + b) % 32, (i[:, 2] + c) % 32] * (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
    return o
def white(p, y1):
    """True where he is white (p in mm): everything in front of y1, and behind it a wedge that narrows to the blaze"""
    n = (blotch(p, 7., 5) - .5) * 8 + (blotch(p, 2.2, 6) - .5) * 4; return np.abs(p[:, 0]) + n * np.interp(p[:, 1], [0, 40, 70], [.35, .6, 1.]) < np.interp(p[:, 1], [0, 30, 48, 60, y1 - 6, y1 + 2], [3.5, 4.5, 6.5, 10., 19., 60.])
def snout(skin, hair, y1=84., whisk=.42, long=.68):
    """shape and colours.  A hair that changes its colour takes colour and roughness of a neighbour that already has it; whisk, long: how thick and how long the whiskers are (1 = as before; they are the last 8 hairs of 14 points)"""
    from mathutils.kdtree import KDTree
    me, hc = skin.data, hair.data; A = read(me.vertices, "co", 3); H = read(hc.attributes["position"].data, "vector", 3); n = len(hc.curves); of = np.empty(n + 1, np.int32); hc.curve_offset_data.foreach_get("value", of); assert of[-1] - of[-9] == 112
    R = H[of[:-1]] * 1000; c = read(hc.attributes["col"].data, "color", 4); g = read(hc.attributes["rgh"].data, "value", 1); c0, g0 = c.copy(), g.copy(); was = c[:, :3].mean(1) >= .05; w = white(R, y1)
    for want, have, k in ((w & ~was, was, .45), (~w & was, ~was, 1.)):
        src = np.flatnonzero(have); src = src[np.random.default_rng(1).permutation(len(src))[:60000]]; t = KDTree(len(src))
        for i, j in enumerate(src): t.insert((R[j, 0], R[j, 1], 0), i)
        t.balance(); ix = np.flatnonzero(want); j = np.array([src[t.find((R[i, 0] * k, R[i, 1], 0))[1]] for i in ix], int); c[ix], g[ix] = c0[j], g0[j]
    hc.attributes["col"].data.foreach_set("color", c.ravel()); hc.attributes["rgh"].data.foreach_set("value", g); v = read(me.attributes["col"].data, "color", 4); l = v[:, :3].mean(1) >= .05; wv = white(A * 1000, y1); a, b = np.median(v[l], 0), np.median(v[~l], 0); v[wv & ~l] = a; v[~wv & l] = b; me.attributes["col"].data.foreach_set("color", v.ravel())
    r = read(hc.attributes["radius"].data, "value", 1); r[-112:] *= whisk; hc.attributes["radius"].data.foreach_set("value", r); me.vertices.foreach_set("co", front(A).ravel()); me.update(); H = front(H); w8 = H[-112:].reshape(8, 14, 3); H[-112:] = (w8[:, :1] + (w8 - w8[:, :1]) * long).reshape(-1, 3); hc.attributes["position"].data.foreach_set("vector", H.ravel()); hair.update_tag(); print("muzzle: white hairs %.2f (was %.2f)" % (w.mean(), was.mean()), flush=True)
def muzzle(own, sx=1.346, sy=1.06, sz=1.092, up=.55, leather=1.03, spots=.64, wet=.7, rough=.10, ior=1.09):
    """what he sees of himself: the sky made the leather of his nose grey and the sun the black hair of his muzzle.  Both stay black now, and the nose is 30 mm wide like a real collie's (it was 22), its top half a millimetre higher.
    The front half of the muzzle is white all round and only its back corners are black, as on the real dog"""
    o = next(x for x in own.obs if x.name.split(".")[0] == "dg30o leather"); me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); m = np.array([0., v[:, 1].min(), v[:, 2].max()]); v = (v - m) * [sx, sy, sz] + m; v[:, 2] += up / 1000; me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.update()
    b = next(x for x in me.materials[0].node_tree.nodes if x.type == "BSDF_PRINCIPLED"); b.inputs["IOR"].default_value = leather; b.inputs["Specular IOR Level"].default_value = .5; b.inputs["Coat Roughness"].default_value = rough
    t = me.materials[0].node_tree; a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "rest_position"; n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 700.; n.inputs["Detail"].default_value = 2; t.links.new(a.outputs["Vector"], n.inputs["Vector"]); q = t.nodes.new("ShaderNodeMapRange"); q.inputs["From Min"].default_value = spots; q.inputs["From Max"].default_value = spots + .05; q.inputs["To Max"].default_value = wet; t.links.new(n.outputs[0], q.inputs["Value"])
    for l in list(b.inputs["Coat Weight"].links): t.links.remove(l)
    t.links.new(q.outputs[0], b.inputs["Coat Weight"])          # black leather that hardly mirrors anything (the sun made it as brown as the mud), with small moist spots that do
    h = next(x for x in own.obs if x.name.split(".")[0] == "dg30o muzzlehair").data.materials[0]; r = [x for x in h.node_tree.nodes if x.type == "MAP_RANGE"]; assert len(r) == 1; r[0].inputs[4].default_value = ior
    snout(*(next(x for x in own.obs if x.name.split(".")[0] == "dg30o " + n) for n in ("muzzle", "muzzlehair")))
    print("muzzle: nose %.1f mm wide, top at %.1f mm, black hair shines with %.2f" % (np.ptp(v[:, 0]) * 1000, v[:, 2].max() * 1000, ior), flush=True)
