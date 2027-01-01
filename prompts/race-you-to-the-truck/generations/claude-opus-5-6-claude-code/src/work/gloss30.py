"""gloss30.py: wet gravel and wet mud where the full sun lies on them, seen towards the sun.
There the shine ran together into one even cream white surface, like foam on the road and like dry beach sand on the trail.  Wet stones and wet mud shine in many small points with dark ground between them: smoother but weaker shine, deeper relief, darker ground.  Puddles stay as they are.
The first version came and went only on the two sunniest stretches.  Side by side (Jan 1, 2027) the wet ground looked better on the whole trail and on the whole road, in the sun (no more dry beach sand) and in the shade (dark earth).  So it is on everywhere, and off only where nothing of it can be seen or where finished pictures of the sample have the old ground:
mud:  the whole trail; off from 1700 (he has left it; only ferns from there on)
floor: the bare forest floor beside the trail, pale in the sun like sand too; not beside the big puddle (560 to 840, finished pictures)
road: far away through the ferns (finished pictures up to 1979) old; full from 2060 on, until he sits in the bed of the pickup (2353); looking back from it, away from the sun, the old road is right"""
import bpy
HOW = (-.15, .70, .25, .80)          # roughness, share of the shine taken away, share of the colour taken away, more relief
WHEN = {"road30": ((1979, 0), (2060, 1), (2353, 1), (2354, 0)), "mud30": ((1700, 1), (1760, 0)), "floor30": ((560, 1), (620, 0), (780, 0), (840, 1), (1700, 1), (1760, 0))}
def weight(name, n):
    w = WHEN[name]
    if n <= w[0][0]: return float(w[0][1])
    for (a, p), (b, q) in zip(w, w[1:]):
        if n <= b: u = (n - a) / (b - a); return p + (q - p) * u * u * (3 - 2 * u)
    return float(w[-1][1])
def knobs(name):
    t = bpy.data.materials[name].node_tree; N, L = t.nodes.new, t.links.new; b = t.nodes["Principled BSDF"]; src = lambda s: b.inputs[s].links[0].from_socket
    ro, sp, co = src("Roughness"), src("Specular IOR Level"), src("Base Color"); bump = b.inputs["Normal"].links[0].from_node
    dry = N("ShaderNodeMapRange"); dry.inputs["From Min"].default_value = .05; dry.inputs["From Max"].default_value = .20; L(ro, dry.inputs["Value"])          # 0 in the puddles, 1 on the ground
    def mad(base):
        m = N("ShaderNodeMath"); m.operation = "MULTIPLY_ADD"; L(dry.outputs[0], m.inputs[0]); m.inputs[1].default_value = 0.
        if hasattr(base, "links"): L(base, m.inputs[2])
        else: m.inputs[2].default_value = base
        return m
    r1, k1, c1 = mad(ro), mad(1.), mad(1.); s1 = N("ShaderNodeMath"); s1.operation = "MULTIPLY"; L(sp, s1.inputs[0]); L(k1.outputs[0], s1.inputs[1]); v1 = N("ShaderNodeVectorMath"); v1.operation = "SCALE"; L(co, v1.inputs[0]); L(c1.outputs[0], v1.inputs["Scale"])
    L(r1.outputs[0], b.inputs["Roughness"]); L(s1.outputs[0], b.inputs["Specular IOR Level"]); L(v1.outputs[0], b.inputs["Base Color"])
    def put(w): r1.inputs[1].default_value, k1.inputs[1].default_value, c1.inputs[1].default_value, bump.inputs["Distance"].default_value = HOW[0] * w, -HOW[1] * w, -HOW[2] * w, 1. + HOW[3] * w
    return put
def water(v=.08):
    """the water stirred up by the wheels and by him: its shine was so wide that the full sun turned half of the big puddle into one white sheet, like milk.  Now the sun breaks into bright pieces on the small waves, with brown water between them"""
    m = bpy.data.materials.get("wt30_puddle")
    if not m: return print("gloss30: no big puddle here", flush=True)
    g = next(x for x in m.node_tree.nodes if x.type == "BSDF_GLOSSY"); k = g.inputs["Roughness"].links[0].from_node; assert k.operation == "MULTIPLY_ADD" and abs(k.inputs[1].default_value - .36) < 1e-4, k.inputs[1].default_value
    k.inputs[1].default_value = v; print("gloss30: stirred water", v, flush=True)
def build():
    water()
    puts, last = {n_: knobs(n_) for n_ in WHEN}, {n_: 0. for n_ in WHEN}
    def put(n):
        for n_ in WHEN:
            w = weight(n_, n)
            if w != last[n_]: puts[n_](w); last[n_] = w
    print("gloss30: calmer wet ground in the full sun:", WHEN, flush=True); return put
