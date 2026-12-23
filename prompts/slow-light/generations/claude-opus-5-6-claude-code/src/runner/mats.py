"""What the runner is made of. Everything is placed by its neutral pose (attribute 'rest') and by one-number masks, so it moves with the skin."""
import bpy, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
class G:
    """Short words for shader nodes."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear(); s.out = s.n("OutputMaterial")
    def n(s, kind, **k):
        x = s.nt.nodes.new("ShaderNode" + kind)
        for a, v in k.items(): setattr(x, a, v)
        return x
    def set(s, sock, v):
        if v is None: return
        if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.nt.links.new(v.outputs[0], sock)
        else: sock.default_value = v if not (isinstance(v, tuple) and len(v) == 3 and sock.type == "RGBA") else (*v, 1)
    def attr(s, name, vec=False): x = s.n("Attribute", attribute_name=name); return x.outputs["Vector" if vec else "Fac"]
    def math(s, op, a, b=None, c=None, clamp=False):
        x = s.n("Math", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): s.set(x.inputs[i], v)
        return x.outputs[0]
    def add(s, a, b): return s.math("ADD", a, b)
    def sub(s, a, b): return s.math("SUBTRACT", a, b)
    def mul(s, a, b): return s.math("MULTIPLY", a, b)
    def step(s, v, lo, hi, a=0.0, b=1.0):
        x = s.n("MapRange", interpolation_type="SMOOTHSTEP"); [s.set(x.inputs[i], q) for i, q in enumerate((v, lo, hi, a, b))]; return x.outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        x = s.n("Mix", data_type="RGBA", blend_type=mode, clamp_factor=True); s.set(x.inputs[0], f); s.set(x.inputs[6], a); s.set(x.inputs[7], b); return x.outputs[2]
    def fmix(s, f, a, b): x = s.n("Mix", data_type="FLOAT", clamp_factor=True); s.set(x.inputs[0], f); s.set(x.inputs[2], a); s.set(x.inputs[3], b); return x.outputs[0]
    def scale(s, v, k): x = s.n("VectorMath", operation="MULTIPLY"); s.set(x.inputs[0], v); s.set(x.inputs[1], k); return x.outputs[0]
    def noise(s, v, scale, detail=4, rough=.55, warp=0.0, lac=2.0): x = s.n("TexNoise"); s.set(x.inputs["Vector"], v); [s.set(x.inputs[a], b) for a, b in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", warp), ("Lacunarity", lac))]; return x.outputs[0]
    def cells(s, v, scale, feature="F1", rand=1.0, out="Distance"): x = s.n("TexVoronoi", feature=feature); s.set(x.inputs["Vector"], v); s.set(x.inputs["Scale"], scale); s.set(x.inputs["Randomness"], rand); return x.outputs[out]
    def ramp(s, v, *stops):
        x = s.n("ValToRGB"); e = x.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
        s.set(x.inputs[0], v); return x.outputs[0]
    def bump(s, h, dist, strength=1.0, normal=None): x = s.n("Bump"); s.set(x.inputs["Height"], h); s.set(x.inputs["Distance"], dist); s.set(x.inputs["Strength"], strength); s.set(x.inputs["Normal"], normal); return x.outputs[0]
    def facing(s):
        """Which way the surface looks. While it comes out of the slit the loader says so itself (attribute "facing"): under motion blur Cycles works out its own directions, counts the faces that stand across the slit and draws a dark line there. Elsewhere facing is 0 and Cycles is right."""
        g = s.n("NewGeometry"); a = s.attr("facing", True); l = s.n("VectorMath", operation="LENGTH"); s.set(l.inputs[0], a); u = s.n("VectorMath", operation="NORMALIZE"); s.set(u.inputs[0], a); f = s.scale(u.outputs[0], (1, 1, 1)); k = f.node; s.set(k.inputs[1], s.math("SUBTRACT", 1.0, s.mul(g.outputs["Backfacing"], 2.0)))
        x = s.n("Mix", data_type="VECTOR", clamp_factor=True); v = [i for i in x.inputs if i.type == "VECTOR" and i.name in "AB"]; assert len(v) == 2; s.set(x.inputs[0], s.math("GREATER_THAN", l.outputs["Value"], .3)); s.set(v[0], g.outputs["Normal"]); s.set(v[1], f); return next(o for o in x.outputs if o.type == "VECTOR")
    def skin(s, glow=None, **k):
        """glow: (how much, colour) of the light that comes through from behind, for thin skin."""
        b = s.n("BsdfPrincipled"); [s.set(b.inputs[n.replace("_", " ")], v) for n, v in k.items()]; out = b.outputs[0]; seen = s.math("GREATER_THAN", s.attr("seen"), .002)
        if glow: t = s.n("BsdfTranslucent"); s.set(t.inputs["Color"], glow[1]); s.set(t.inputs["Normal"], k.get("Normal")); m = s.n("MixShader"); s.set(m.inputs[0], glow[0]); s.nt.links.new(out, m.inputs[1]); s.nt.links.new(t.outputs[0], m.inputs[2]); a = s.n("MixShader"); s.set(a.inputs[0], seen); s.nt.links.new(s.n("BsdfTransparent").outputs[0], a.inputs[1]); s.nt.links.new(m.outputs[0], a.inputs[2]); out = a.outputs[0]
        else: s.set(b.inputs["Alpha"], seen)
        s.nt.links.new(out, s.out.inputs[0]); return s.m
BONE, ASH, RUST, DARK, PLUM = (.430, .370, .305), (.225, .172, .140), (.128, .066, .045), (.050, .031, .030), (.0170, .0110, .0145); SILVER, CLAY = (.52, .50, .485), (.46, .385, .30)
def pelt(g, P, tone, fine=.12):
    """The colour of skin and coat by place: bone below, rust in the seams, plum-black on the swells and the back."""
    mid = g.noise(P, 17, 4, .6, .3); small = g.noise(P, 85, 3, .6); t = g.add(tone, g.add(g.mul(g.sub(mid, .5), .22), g.mul(g.sub(small, .5), fine))); return g.ramp(t, (.04, BONE), (.19, ASH), (.36, RUST), (.53, DARK), (.80, PLUM)), mid, small
def hide():
    g = G("runner hide"); P = g.attr("rest", True); tone, limb, horn, low, ao, cav, stripe, lid, lip, dust, scar, callus, wet = (g.attr(k) for k in ("tone", "limb", "horn", "low", "ao", "cav", "stripe", "lid", "lip", "dust", "scar", "callus", "wet")); c, mid, small = pelt(g, P, tone); pore = g.cells(P, 260); fibre = g.fmix(limb, g.noise(g.scale(P, (1, .12, 1)), 170, 3, .6), g.noise(g.scale(P, (1, 1, .14)), 170, 3, .6)); crease = g.math("ABSOLUTE", g.sub(g.noise(P, 34, 3, .55, .6), .5)); vein = g.mul(g.step(g.math("ABSOLUTE", g.sub(g.noise(g.scale(P, (1.0, .55, 1.0)), 5.2, 2, .45, .5), .5)), .020, .004), g.step(tone, .42, .18))
    c = g.mix(.30, c, (.034, .021, .020)); c = g.mix(g.mul(g.step(ao, .70, .25), .60), c, (.024, .012, .012)); c = g.mix(g.mul(scar, .85), c, g.mix(mid, (.150, .088, .078), (.250, .172, .150))); c = g.mix(callus, c, g.mix(g.step(small, .4, .62), (.060, .046, .044), (.150, .122, .108)))
    st = g.step(g.add(stripe, g.mul(g.sub(small, .5), .55)), .42, .58); pit = g.step(g.cells(P, 150), .30, .12); leather = g.mix(g.step(small, .35, .65), (.0125, .0085, .0095), (.034, .024, .023)); leather = g.mix(g.mul(pit, .6), leather, (.006, .004, .005)); c = g.mix(st, c, leather); ring = g.step(lid, .10, .75); c = g.mix(g.mul(ring, .88), c, (.026, .014, .014)); c = g.mix(g.step(lid, .93, .995), c, (.270, .085, .026)); c = g.mix(g.mul(lip, .92), c, (.014, .008, .009))
    band = g.noise(g.scale(P, (6, 6, 60)), 3.0, 3, .5); hc = g.mix(g.step(band, .35, .65), (.026, .019, .018), (.090, .068, .055)); c = g.mix(horn, c, hc); d = g.step(g.add(g.mul(dust, .95), g.add(g.mul(g.sub(mid, .5), .9), g.mul(g.sub(small, .5), .5))), .38, .92); c = g.mix(g.mul(d, .78), c, CLAY)
    r = g.fmix(g.mul(wet, .8), g.fmix(g.step(mid, .35, .7), .50, .66), .26); r = g.fmix(st, r, g.fmix(g.step(small, .3, .7), .26, .42)); r = g.fmix(g.math("MAXIMUM", g.step(lid, .80, .98), lip), r, .22); r = g.fmix(horn, r, g.fmix(g.step(mid, .4, .6), .30, .52)); r = g.fmix(d, r, .90)
    b = g.bump(g.add(g.mul(g.step(crease, .10, .0), -.22), g.add(g.mul(fibre, .35), g.add(g.mul(small, .25), g.mul(vein, .9)))), .0045, .6, g.facing()); b = g.bump(g.add(pore, g.mul(g.mul(pit, st), -1.2)), .0016, .5, b); return g.skin(Base_Color=c, Roughness=r, Normal=b, Specular_IOR_Level=.42, Subsurface_Weight=g.fmix(horn, .06, .0), Subsurface_Radius=(.014, .005, .003), Subsurface_Scale=1.0)
def coat():
    """One hair: dark at the root, worn and dusty at the tip; on the back some are silver from the middle up."""
    g = G("runner coat"); P = g.attr("rest", True); tone, dust, wet, up, chance = (g.attr(k) for k in ("tone", "dust", "wet", "up", "chance")); a = g.n("HairInfo").outputs["Intercept"]; c, mid, small = pelt(g, P, tone, .30); c = g.mix(g.step(a, .0, .8), g.mix(.5, c, (.012, .007, .009)), c); k = g.mul(g.step(g.add(chance, g.mul(g.sub(g.noise(P, 6.5, 4), .5), 1.1)), .50, .72), g.add(.16, g.mul(up, .80))); k = g.mul(k, g.step(tone, .38, .62)); c = g.mix(g.mul(g.mul(k, .62), g.step(a, .30, .55)), c, SILVER); c = g.mix(g.mul(g.sub(chance, .5), .5), c, g.mix(.5, c, (.16, .10, .08)))
    d = g.step(g.add(g.mul(dust, 1.0), g.add(g.mul(g.sub(mid, .5), .9), g.mul(g.sub(chance, .5), .5))), .38, .95); c = g.mix(g.mul(g.mul(d, .80), g.step(a, -.2, .6)), c, CLAY); c = g.mix(g.mul(wet, .55), c, g.mix(.75, c, (.010, .006, .008)))
    b = g.n("BsdfHairPrincipled"); b.model = "CHIANG"; b.parametrization = "COLOR"; g.set(b.inputs["Color"], c); g.set(b.inputs["Roughness"], g.fmix(wet, g.fmix(d, .29, .55), .18)); g.set(b.inputs["Radial Roughness"], .55); g.set(b.inputs["Coat"], .0); g.set(b.inputs["Random Roughness"], .1); g.nt.links.new(b.outputs[0], g.out.inputs[0]); return g.m
def fan():
    """The folded ear fans: thin orange skin with dark red veins that the sun shines through, ribs with pale bands. place: rib number 0..5, how far out 0..1, how much rib (never call an attribute uv: Cycles takes that name for itself)."""
    g = G("runner fan"); P = g.attr("rest", True); uv = g.n("SeparateXYZ"); g.set(uv.inputs[0], g.attr("place", True)); c_, out, rib = uv.outputs; side = g.noise(P, 9.0, 2, .5); q = g.n("CombineXYZ"); g.set(q.inputs[0], g.add(c_, g.mul(g.sub(side, .5), .22))); g.set(q.inputs[1], g.mul(out, .34)); q = q.outputs[0]
    line = lambda f, w, k: g.mul(g.step(g.math("ABSOLUTE", g.sub(g.noise(q, f, 1, .4, .0), .5)), w, w * .2), k); net = g.mul(g.step(g.cells(P, 62, "DISTANCE_TO_EDGE"), .060, .012), .28); vein = g.math("MAXIMUM", line(4.2, .022, .85), g.math("MAXIMUM", line(10.5, .026, .50), net)); mid = g.noise(P, 14, 4, .6, .3); small = g.noise(P, 120, 3, .6); c = g.mix(g.step(mid, .32, .68), (.400, .118, .036), (.590, .215, .078)); c = g.mix(g.mul(g.step(out, .72, 1.0), .45), c, (.300, .095, .050)); c = g.mix(g.step(out, .22, .02), c, (.110, .036, .024)); c = g.mix(g.mul(vein, .72), c, (.150, .026, .020))
    band = g.step(g.math("FRACT", g.add(g.mul(out, 6.5), g.mul(g.math("ROUND", c_), .37))), .70, .76); r = g.step(rib, .30, .72); rc = g.mix(g.mul(band, g.step(out, .12, .2)), (.150, .045, .030), (.400, .285, .205)); c = g.mix(r, c, rc); d = g.mul(g.step(g.add(mid, g.mul(g.sub(small, .5), .4)), .52, .80), .30); c = g.mix(d, c, CLAY); fold = g.noise(g.scale(q, (9, 1.6, 1)), 4, 2, .5)
    return g.skin(Base_Color=c, Roughness=g.fmix(small, .42, .64), Specular_IOR_Level=.40, Normal=g.bump(g.add(g.mul(fold, .8), g.add(g.mul(vein, .7), g.mul(small, .2))), .0028, .7, g.facing()), glow=(g.fmix(r, .42, .08), g.mix(vein, (.90, .30, .085), (.35, .030, .020))))
def eye():
    """Wet amber with a dark bar. place: where on the ball as seen by the eye itself: right, up, ahead."""
    g = G("runner eye"); uv = g.n("SeparateXYZ"); g.set(uv.inputs[0], g.attr("place", True)); sd, up, fw = uv.outputs; r = g.math("SQRT", g.add(g.mul(sd, sd), g.mul(up, up))); an = g.math("ARCTAN2", sd, up); q = g.n("CombineXYZ"); g.set(q.inputs[0], g.mul(an, 3.0)); g.set(q.inputs[1], g.mul(r, 2.2)); ray = g.noise(q.outputs[0], 3.2, 4, .6); c = g.mix(g.step(ray, .34, .66), (.36, .100, .010), (.80, .360, .040)); c = g.mix(g.step(r, .42, .62), c, (.20, .040, .008)); c = g.mix(g.step(r, .64, .70), c, (.030, .018, .016)); s2 = g.math("DIVIDE", sd, .56); u2 = g.math("DIVIDE", up, .19); bar = g.math("SQRT", g.add(g.mul(s2, s2), g.mul(u2, u2))); c = g.mix(g.step(bar, 1.06, .94), c, (.004, .003, .003)); return g.skin(Base_Color=c, Roughness=.32, Coat_Weight=1.0, Coat_Roughness=.03, Specular_IOR_Level=.5)
def whisker():
    g = G("runner whisker"); a = g.n("SeparateXYZ"); g.set(a.inputs[0], g.attr("place", True)); return g.skin(Base_Color=g.mix(g.step(a.outputs[0], .02, .30), (.10, .07, .06), (.62, .57, .50)), Roughness=.38)
def dark():
    """For copies that only throw a shadow."""
    g = G("runner dark"); a = g.n("MixShader"); g.set(a.inputs[0], g.math("GREATER_THAN", g.attr("seen"), .002)); g.set(a.inputs[1], g.n("BsdfTransparent").outputs[0]); d = g.n("BsdfDiffuse"); d.inputs[0].default_value = (.05, .03, .03, 1); g.set(a.inputs[2], d.outputs[0]); g.nt.links.new(a.outputs[0], g.out.inputs[0]); return g.m
