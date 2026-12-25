"""black sky with fine stars, thin Milky Way, one comet; the sun lamp"""
from base import *
EARTHSHINE = .16      # soft light into the shadow at the front right
SGN = -1        # tested: this sign lights the inside only
def sky(c):
    n = N("moon sky"); lp = n("LightPath"); g = n("NewGeometry"); d = n("VectorMath", dict(operation="NORMALIZE"), i0=n("TexCoord").outputs["Object"]).outputs[0]
    def stars(sc, size, lo, gain, rot):
        v = n("TexVoronoi", None, Vector=n("Mapping", None, Vector=d, Rotation=rot), Scale=sc); w = n("SeparateColor", None, i0=v.outputs["Color"]); r = n.math("POWER", w.outputs[0], 7.0); s = n.ramp(n.math("DIVIDE", v.outputs["Distance"], n.math("ADD", .45, r)), [(0.0, 1.0), (size, 0.0)], "EASE")
        s = n.math("MULTIPLY", s, n.math("GREATER_THAN", w.outputs[1], lo)); s = n.math("MULTIPLY", s, n.math("ADD", .12, n.math("MULTIPLY", r, 3.0))); return n.math("MULTIPLY", s, gain), n.ramp(w.outputs[2], [(0.0, (1.0, .80, .62)), (.35, (1, 1, 1)), (1.0, (.66, .80, 1.0))])
    s1, c1 = stars(34, .075, .15, 1.6, (.3, .2, 0)); s2, c2 = stars(74, .115, .25, .55, (1.0, .4, .7))
    # milky way: band round a tilted plane
    ax = Vector((.62, .20, .76)).normalized(); u = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=d, i1=tuple(ax)).outputs["Value"]; nz = n("TexNoise", None, Vector=d, Scale=3.2, Detail=8, Roughness=.62).outputs[0]; nf = n("TexNoise", None, Vector=d, Scale=9, Detail=8, Roughness=.68).outputs[0]
    uu = n.math("ADD", n.math("SUBTRACT", u, .10), n.math("MULTIPLY", n.math("SUBTRACT", nz, .5), .26)); band = n.math("EXPONENT", n.math("MULTIPLY", n.math("MULTIPLY", uu, uu), -52.0)); lane = n.ramp(n.math("ADD", n.math("ABSOLUTE", n.math("ADD", uu, .015)), n.math("MULTIPLY", nf, .20)), [(.075, .10), (.155, 1.0)])
    mw = n.math("MULTIPLY", n.math("MULTIPLY", band, lane), n.math("MULTIPLY", n.ramp(nf, [(.30, .15), (.72, 1.0)]), .050))
    # comet: head and two soft tails, drifting very slowly
    hd = Vector((.40, .80, .47)).normalized(); tl = (Vector((.62, -.05, .55)) - hd * hd.dot(Vector((.62, -.05, .55)))).normalized(); wd = hd.cross(tl); mv = n("Mapping", None, Vector=d); key(mv.inputs["Location"], "default_value", [(22.0, (0, 0, 0)), (30.0, (.030, 0, -.020))], interp="LINEAR")
    dot = lambda a: n("VectorMath", dict(operation="DOT_PRODUCT"), i0=mv.outputs[0], i1=tuple(a)).outputs["Value"]; a, b, f = dot(tl), dot(wd), n.math("GREATER_THAN", dot(hd), 0.0); ap = n.math("MAXIMUM", a, 0.0)
    r2 = n.math("ADD", n.math("MULTIPLY", a, a), n.math("MULTIPLY", b, b)); head = n.math("ADD", n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", r2, -52000.0)), 2.4), n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("SQRT", r2), -62.0)), .30))
    def tail(bend, w0, sp, L, amp):
        q = n.math("SUBTRACT", b, n.math("MULTIPLY", n.math("MULTIPLY", ap, ap), bend)); w = n.math("ADD", w0, n.math("MULTIPLY", ap, sp)); e = n.math("DIVIDE", q, w); st = n("TexNoise", None, Vector=n("CombineXYZ", None, i0=n.math("MULTIPLY", e, 1.6), i1=n.math("MULTIPLY", ap, 1.5)), Scale=2.2, Detail=4).outputs[0]
        t = n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("MULTIPLY", e, e), -1.0)), n.math("EXPONENT", n.math("MULTIPLY", ap, -1.0 / L))); t = n.math("MULTIPLY", t, n.math("ADD", .45, n.math("MULTIPLY", st, 1.1))); return n.math("MULTIPLY", n.math("MULTIPLY", t, n.ramp(n.math("ADD", n.math("MULTIPLY", a, 40.0), .5), [(.4, 0.0), (.7, 1.0)])), amp)
    t1, t2 = tail(.55, .0035, .11, .16, .42), tail(-.05, .0022, .030, .22, .26)
    add = lambda *q: __import__("functools").reduce(lambda x, y: n("AddShader", None, i0=x, i1=y).outputs[0], q); em = lambda col, st: n("Emission", None, Color=col, Strength=st).outputs[0]
    sky = add(em(c1, s1), em(c2, s2), em((.80, .84, 1.0), mw), em((.80, .92, 1.0), n.math("MULTIPLY", head, f)), em((1.0, .90, .76), n.math("MULTIPLY", t1, f)), em((.45, .66, 1.0), n.math("MULTIPLY", t2, f)))
    ear = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=d, i1=tuple(Vector((.66, -.62, .30)).normalized())).outputs["Value"]; ear = n.math("EXPONENT", n.math("MULTIPLY", n.math("SUBTRACT", ear, 1.0), 14.0)); fill = n("Emission", None, Color=(.55, .70, 1.0), Strength=n.math("ADD", .005, n.math("MULTIPLY", ear, EARTHSHINE))).outputs[0]; q = n("MixShader", None, Fac=lp.outputs["Is Diffuse Ray"], i1=sky, i2=fill).outputs[0]
    m = n.out(n("MixShader", None, Fac=g.outputs["Backfacing"], i1=n("BsdfTransparent"), i2=q))
    o = ball("dome", .7895, c, m, 192, 128); me = o.data      # open below the horizon at the front: the film's own moon lights the cut
    import bmesh; b = bmesh.new(); b.from_mesh(me); from ground import hz; ce = [f.calc_center_median() for f in b.faces]; hh = hz(np.array([q.x for q in ce]), np.array([q.y for q in ce])); kill = [f for f, q, h in zip(b.faces, ce, hh) if q.z < h - (.004 if q.y < .05 else .06)]; bmesh.ops.delete(b, geom=kill, context="FACES"); b.to_mesh(me); b.free(); return o
def sun(c, reach=1.75, power=100.0):
    """hard sun: a small lamp just inside the glass with even strength over distance, ends behind the globe"""
    p = np.array(H) + np.array([0, 0, .02]); s = 0.0
    while np.linalg.norm(p + SUN * s) < .774: s += .002
    o = lamp("sun of the moon", c, p + SUN * s, 1.0, (1.0, .955, .90), .0030); d = o.data; d.use_nodes = True; t = d.node_tree; t.nodes.clear(); e = t.nodes.new("ShaderNodeEmission"); u = t.nodes.new("ShaderNodeOutputLight"); f = t.nodes.new("ShaderNodeLightFalloff"); f.inputs["Strength"].default_value = power
    # the light ends exactly at the glass: chord of the sphere in this direction = 2 r cos, so nothing outside is lit
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((-(p + SUN * s)).tolist()).to_track_quat("-Z", "Y"); tc = t.nodes.new("ShaderNodeTexCoord"); sx = t.nodes.new("ShaderNodeSeparateXYZ"); t.links.new(tc.outputs["Normal"], sx.inputs[0]); ch = t.nodes.new("ShaderNodeMath"); ch.operation = "MULTIPLY_ADD"; t.links.new(sx.outputs[2], ch.inputs[0]); ch.inputs[1].default_value = SGN * -2 * .7885
    lp = t.nodes.new("ShaderNodeLightPath"); t.links.new(lp.outputs["Ray Length"], ch.inputs[2]); m = t.nodes.new("ShaderNodeMapRange"); m.interpolation_type = "SMOOTHSTEP"; m.inputs["From Min"].default_value = .012; m.inputs["From Max"].default_value = .035; m.inputs["To Min"].default_value = 1; m.inputs["To Max"].default_value = 0; k = t.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"
    L = t.links.new; L(ch.outputs[0], m.inputs["Value"]); L(m.outputs[0], k.inputs[0]); L(f.outputs["Constant"], k.inputs[1]); L(k.outputs[0], e.inputs["Strength"]); L(e.outputs[0], u.inputs[0]); o.visible_camera = False; print("sun lamp at", (p + SUN * s).round(3)); return o
