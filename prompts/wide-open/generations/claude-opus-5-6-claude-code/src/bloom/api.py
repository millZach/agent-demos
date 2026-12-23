"""bloom: the posts become trees, the mats fold, petals and light rise, everything bursts out with us at the end. See NOTES.md.
  h = load(q)              takes only what look.RANGE shows. Or name the parts: load(q, trees=(1, 2), sky=False, joy=False)
  animate(h, f0, f1)       keys film frames f0 to f1 (60 a second); may be called for several stretches. maloca must be in the scene for the gold in its rafters
"""
import math, os
import bpy
import numpy as np
import look
import eyes, glow, nodes, parts
from clock import smooth

FILE = f"assets/bloom{os.environ.get('BLOOM_TRY', '')}.blend"          # BLOOM_TRY=_try: the trial build, before it takes the place of the good one


def growth(t):
    """The clock of growth: film time while the trees grow; from 63 s it runs backwards and they draw back into the posts."""
    if t < 45: return t
    return 26.0 - 12.9 * smooth(62.9, 66.7, t)


def _touches(a, b):
    r = look.RANGE; return r is None or (r[1] / 60 >= a and r[0] / 60 <= b)


# when each piece can be seen (seconds): a run loads only what its frames show
FIRST = {2: 13.2, 9: 13.2, 1: 15.5, 8: 15.5, 4: 20.2, 5: 20.2, 6: 20.2, 7: 20.2}          # 0 and 3 are born at 16.0; 4 to 7 stand behind us and come into the picture at 20.9


def _trees():
    if _touches(45, 80): return (0, 1, 2, 10) if _touches(58.0, 66.9) else ()
    return tuple(k for k in range(10) if _touches(FIRST.get(k, 15.9), 30.2))


# The pollen between 28.6 s and the end of the lift. We rise so fast there that the open shutter draws every grain out to a streak, and spread like that its gold looked like chopped straw (the rough film has no blur: there they are white specks).
# So while we speed up the grains get finer, paler and brighter: how much brighter, how much of their size is left, how pale, from when to when
FINE = float(os.environ.get("SPARK_GLOW", 5)), float(os.environ.get("SPARK_SIZE", .4)), float(os.environ.get("SPARK_PALE", 1)), 28.6, 29.0


def fine(x): return smooth(FINE[3], FINE[4], x) if x < 45 else 0.0


def pollen_ready():
    """Two handles that bloom.blend does not have: a value `pale` in the pollen's material (0 its gold, 1 nearly white) and a shape `fine` of the one grain that all pollen is made of."""
    m = bpy.data.materials.get("bloom_pollen"); o = bpy.data.objects.get("bloom_bit_18_pollen")
    if m and not m.node_tree.nodes.get("pale"):
        t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); s = b.inputs["Emission Color"]; w = t.nodes.new("ShaderNodeValue"); w.name = "pale"; w.outputs[0].default_value = 0
        x = t.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[6].default_value = s.default_value[:]; x.inputs[7].default_value = (1.0, .94, .86, 1); t.links.new(w.outputs[0], x.inputs[0]); t.links.new(x.outputs[2], s)
    if o and not o.data.shape_keys:
        v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); o.shape_key_add(name="Basis"); k = o.shape_key_add(name="fine"); k.data.foreach_set("co", v * FINE[1]); k.value = 0


def pollen(f0, glow, k):
    """glow and k (fine) for every frame from f0 on."""
    value("bloom_pollen", "glow", f0, [g * (1 + (FINE[0] - 1) * u) for g, u in zip(glow, k)]); value("bloom_pollen", "pale", f0, [FINE[2] * u for u in k]); o = bpy.data.objects.get("bloom_bit_18_pollen")
    if o and o.data.shape_keys: look.keys(o.data.shape_keys, 'key_blocks["fine"].value', f0, list(k))


def load(q="final", trees=None, sky=None, joy=None, mats=None, trails=None, **what):
    if trees is None: trees = _trees()
    sky = _touches(20.4, 30.2) if sky is None else sky; joy = _touches(58.1, 80) if joy is None else joy
    late = look.RANGE is not None and look.RANGE[0] / 60 > 45; mats = _touches(16.35, 20.1) or _touches(58.0, 58.7) or _touches(63.6, 65.9) if mats is None else mats          # between 58.7 and 63.6 s we look over the floor flowers
    trails = _touches(59.5, 63.6) and os.environ.get("TRAILS") != "0" if trails is None else trails          # TRAILS=0: for pictures in which no thread shows (film before 5702 and after 5903). Rolled up to points they still tremble with the hearts, and with blur that makes a picture five to ten times slower
    names = [f"bloom_tree{k}" for k in trees] + ["bloom_light"] * bool(len(trees) or sky) + ["bloom_sky"] * sky + ["bloom_joy"] * joy + ["bloom_mats_late" if late else "bloom_mats"] * mats + ["bloom_trails"] * trails; path = f"{look.HERE}/{what.get('file', FILE)}"
    with bpy.data.libraries.load(path, link=False) as (a, b): b.collections = [n for n in names if n in a.collections]
    root = bpy.data.collections.new("bloom"); bpy.context.scene.collection.children.link(root)
    for c in b.collections: root.children.link(c)
    pollen_ready()
    if os.environ.get("TREEBLUR") == "0" or look.RANGE is not None and look.RANGE[0] / 60 >= 66.7 and not os.environ.get("TREEBLUR"):          # the trees have drawn back to nothing (growth) and only tremble by a tenth of a millimetre: no blur of their own. Their collapsed triangles made the last 5.5 seconds six times slower
        for o in (o for c in b.collections if c.name.startswith("bloom_tree") for o in c.objects): o.cycles.use_motion_blur = False
    return handle(b.collections, root)


def handle(cols, root=None):
    if root is None:
        root = bpy.data.collections.new("bloom"); bpy.context.scene.collection.children.link(root)
        for c in cols: root.children.link(c)
    for n in ("bloom_tree_back", "bloom_tree_front", "bloom_up"):                 # these three shine on our things only (instances take part by their point cloud)
        l = bpy.data.objects.get(n)
        if l: l.light_linking.receiver_collection = root
    return dict(root=root, obs=[o for c in cols for o in c.objects])


def key(ob, name, f0, values):
    for m in ob.modifiers:
        if m.type == "NODES" and m.name == "Bloom":
            k = nodes.ids(m.node_group)
            if name in k: look.keys(ob, f'modifiers["Bloom"].properties.inputs.{k[name]}.value', f0, values)


def value(mat, node, f0, values):
    m = bpy.data.materials.get(mat)
    if m: look.keys(m.node_tree, f'nodes["{node}"].outputs[0].default_value', f0, values)


def hole(t):
    """Tangent of half the angle of open sky over us: maloca's own curve through the lead's table (eyes.HOLE_T, HOLE_A)."""
    T = eyes.HOLE_T; w = parts.get("maloca")._want(float(np.clip(t, T[0], T[-1]))); return math.tan(math.radians(min(80, math.exp(w))))


def lift(t): return eyes.LIFT[1] * max(0.0, t - eyes.LIFT[0]) ** 3 if t < 45 else 0.0          # how far we have risen


def animate(h, f0, f1):
    fr = np.arange(f0 - 1, f1 + 2); t = fr / 60; T = np.array([growth(x) for x in t]); each = lambda f: [f(x) for x in t]
    for o in h["obs"]: key(o, "T", f0 - 1, T); key(o, "t", f0 - 1, t)
    glow.animate(f0, f1)
    value("bloom_ray", "front", f0 - 1, each(lambda x: 1.35 * smooth(27.45, 28.55, x))); value("bloom_ray", "hole", f0 - 1, each(hole)); value("bloom_ray", "power", f0 - 1, each(lambda x: 1.0 * smooth(27.4, 28.1, x) + 1.3 * smooth(27.8, 28.7, x)))
    pollen(f0 - 1, each(lambda x: .35 + 5.0 * smooth(27.0, 28.6, x) if x < 45 else .5 + 3.0 * smooth(59.7, 60.2, x) * (1 - smooth(62.6, 63.3, x))), each(fine)); value("bloom_seed", "glow", f0 - 1, each(lambda x: .25 + .8 * smooth(26.5, 28.0, x) if x < 45 else .9 * (1 - smooth(63, 66, x))))
    l = bpy.data.objects.get("bloom_gold")
    if l: look.keys(l.data, "energy", f0 - 1, each(lambda x: 0 if x > 45 else 420 * smooth(20.6, 25, x) + 3000 * smooth(27.1, 28.7, x))); look.keys(l, "location", f0 - 1, [(0, 0, 10.5 + lift(x)) for x in t])          # it stays ahead of us
    for name, a in (("bloom_joy_near", 60.0), ("bloom_joy_far", 260.0)):
        l = bpy.data.objects.get(name)
        if l: look.keys(l.data, "energy", f0 - 1, each(lambda x: 0 if x < 45 else a * (1.0 + 1.6 * (1 - smooth(58.4, 59.6, x))) * smooth(57.6, 58.3, x) * (1 - smooth(61.8, 65.5, x))))
    for name, a in (("bloom_tree_back", 170.0), ("bloom_tree_front", 58.0)):
        l = bpy.data.objects.get(name)
        if l: look.keys(l.data, "energy", f0 - 1, each(lambda x: a * smooth(13.6, 14.6, x) * (1 - .4 * smooth(20, 22, x)) if x < 45 else a * (.7 if "back" in name else .3) * (1 - smooth(63, 66, x))))
    l = bpy.data.objects.get("bloom_up")
    if l: look.keys(l.data, "energy", f0 - 1, each(lambda x: 0 if x > 45 else 34 * smooth(19.6, 21.6, x) + 40 * smooth(25, 27.8, x)))
    value("bloom_silk", "run", f0 - 1, each(lambda x: x / .43796))
    two = [o for o in (bpy.data.objects.get("bloom_threads"), bpy.data.objects.get("bloom_riders")) if o]
    if two and t[-1] > 59 and t[0] < 64:
        H = hearts(fr)
        for o in two:
            k = nodes.ids(o.modifiers["Bloom"].node_group)
            for s, x in enumerate(H): look.keys(o, f'modifiers["Bloom"].properties.inputs.{k[f"H{s}"]}.value', f0 - 1, x)


def _stranger(frames):
    """The stranger's heart, on the cloth of his shirt: `face` knows where it is (face/NOTES.md)."""
    c = parts.get("face").chest; return np.array([np.asarray(c(f / 60), float)[:3] for f in frames])


def hearts(frames):
    """Places of the ten hearts, on the front of the chest, ours first. Whoever has none yet stands still at the seat."""
    out = []; p = parts.get("people")
    for s in range(10):
        a = np.radians(-90 + 36 * s); rest = np.array([1.75 * np.cos(a), 1.85 + 1.75 * np.sin(a), 1.22]) if s else np.array([0, .12, .50]); H = None
        try:
            if s == 1: H = _stranger(frames)
            elif s: H = np.array([np.asarray(p.cast.chest(s, f / 60, out=.085), float)[:3] for f in frames])
        except Exception as e: print("bloom: no heart for seat", s, type(e).__name__, e, flush=True)
        out.append(np.repeat(rest[None], len(frames), 0) if H is None else H)
    return out
