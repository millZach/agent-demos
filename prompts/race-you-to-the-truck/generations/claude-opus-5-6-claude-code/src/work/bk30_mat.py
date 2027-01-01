"""bk30_mat.py: materials of the bikes. Every surface carries the same dirt network: thin brown film, spatter in three sizes, thick wet mud, small beads of water. Amount = mesh attribute 'mud' (0..1)."""
import bpy
class G:
    def __init__(s, nt): s.nt = nt; s.N = nt.nodes.new; s.L = nt.links.new
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L(v, sock)
        elif isinstance(v, (tuple, list)): sock.default_value = (*v, 1) if len(v) == 3 and sock.type == "RGBA" else v
        else: sock.default_value = v
    def m(s, op, a, b=0., c=0., clamp=False): n = s.N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp; s.set(n.inputs[0], a); s.set(n.inputs[1], b); s.set(n.inputs[2], c); return n.outputs[0]
    def add(s, a, b): return s.m("ADD", a, b)
    def mul(s, a, b): return s.m("MULTIPLY", a, b)
    def ma(s, a, b, c): return s.m("MULTIPLY_ADD", a, b, c)
    def ss(s, x, a, b, lo=0., hi=1.):
        n = s.N("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"; s.set(n.inputs[0], x); s.set(n.inputs[1], a); s.set(n.inputs[2], b); s.set(n.inputs[3], lo); s.set(n.inputs[4], hi); return n.outputs[0]
    def noise(s, P, scale, detail=3., rough=.55): n = s.N("ShaderNodeTexNoise"); s.set(n.inputs["Vector"], P); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = rough; return n.outputs[0]
    def vor(s, P, scale): n = s.N("ShaderNodeTexVoronoi"); s.set(n.inputs["Vector"], P); n.inputs["Scale"].default_value = scale; q = s.N("ShaderNodeSeparateColor"); s.L(n.outputs["Color"], q.inputs[0]); return n.outputs["Distance"], q.outputs[0], q.outputs[1]
    def mix(s, f, a, b): n = s.N("ShaderNodeMix"); n.data_type = "RGBA"; s.set(n.inputs[0], f); s.set(n.inputs[6], a); s.set(n.inputs[7], b); return n.outputs[2]
    def fm(s, f, a, b): n = s.N("ShaderNodeMix"); s.set(n.inputs[0], f); s.set(n.inputs[2], a); s.set(n.inputs[3], b); return n.outputs[0]
    def attr(s, name, kind="GEOMETRY"): n = s.N("ShaderNodeAttribute"); n.attribute_name = name; n.attribute_type = kind; return n.outputs["Fac"]
def polar(g, P0):
    """round a wheel: streaks that run outwards, and the distance from the axle"""
    q = g.N("ShaderNodeSeparateXYZ"); g.L(P0, q.inputs[0]); r = g.m("SQRT", g.add(g.mul(q.outputs[1], q.outputs[1]), g.mul(q.outputs[2], q.outputs[2]))); c = g.N("ShaderNodeCombineXYZ"); g.set(c.inputs[0], g.add(g.mul(r, .22), g.mul(q.outputs[0], .5))); g.set(c.inputs[1], g.m("DIVIDE", q.outputs[1], g.mul(r, 3.))); g.set(c.inputs[2], g.m("DIVIDE", q.outputs[2], g.mul(r, 3.))); return c.outputs[0], r
MUD_D, MUD_L = (.029, .0205, .0132), (.084, .0600, .0395)
def coords(g):
    tc = g.N("ShaderNodeTexCoord"); a = g.N("ShaderNodeVectorMath"); a.operation = "ADD"; g.L(tc.outputs["Object"], a.inputs[0]); c = g.N("ShaderNodeCombineXYZ"); sd = g.attr("seed", "OBJECT"); [g.L(sd, c.inputs[i]) for i in range(3)]; g.L(c.outputs[0], a.inputs[1]); return tc.outputs["Object"], a.outputs[0]
SPEC = {          # colour, roughness, metallic, coat, coat roughness, extras
    "paint red": ((.165, .0046, .0060), .29, .52, .09, .08, "decal_r tint"), "paint black": ((.0170, .0178, .0190), .42, .25, .0, .3, "decal_b"), "black": ((.0190, .0190, .0200), .36, .35, 0, .2, ""), "bar": ((.0165, .0165, .0170), .34, .2, 0, .2, ""), "lowers": ((.0135, .0135, .0140), .33, .0, .22, .16, "decal_f"),
    "raw": ((.40, .40, .405), .34, 1., 0, .2, ""), "raw2": ((.16, .165, .17), .34, .9, 0, .2, ""), "redano": ((.30, .018, .015), .32, .8, 0, .2, ""), "steel": ((.36, .35, .34), .28, 1., 0, .2, ""), "lever": ((.030, .030, .031), .30, .6, 0, .2, "worn"), "crank": ((.0200, .0200, .0205), .43, .3, 0, .2, "worn"), "pedal": ((.0300, .0300, .0310), .40, .5, 0, .2, "worn"),
    "ring": ((.030, .030, .030), .38, .6, 0, .2, "worn"), "cog": ((.30, .29, .28), .33, 1., 0, .2, "grease"), "chain": ((.24, .222, .20), .34, 1., 0, .2, "grease"), "disc": ((.42, .41, .40), .30, 1., 0, .2, "brushed"),
    "rubber": ((.0175, .0170, .0165), .68, 0, 0, .2, ""), "grip": ((.0165, .0162, .0160), .62, 0, 0, .2, ""), "plastic": ((.0180, .0180, .0185), .46, 0, 0, .2, ""), "saddle": ((.0190, .0185, .0185), .50, 0, 0, .2, "grain"), "hose": ((.0140, .0140, .0140), .36, 0, 0, .2, ""), "stanchion": ((.120, .112, .103), .20, 1., 0, .2, "clean"), "letter": ((.115, .110, .103), .55, 0, 0, .2, ""), "decal": ((.17, .17, .175), .34, .1, 0, .2, ""),
    "spoke": ((.028, .028, .029), .34, .7, 0, .2, ""), "rim": ((.0290, .0290, .0300), .30, .25, 0, .2, "")}
def get(n):
    name = "bk30 paint red" if n == "paint" else "bk30 " + n; key = name[5:]
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_fake_user = True; g = G(m.node_tree); b = m.node_tree.nodes["Principled BSDF"]; I = b.inputs
    if key == "water": I["Base Color"].default_value = (1, 1, 1, 1); I["Transmission Weight"].default_value = 1; I["IOR"].default_value = 1.33; I["Roughness"].default_value = .0; return m
    P0, P = coords(g); mud = g.attr("mud"); n1 = g.noise(P, 38, 4, .6); n2 = g.noise(P, 230, 3); mc = g.mix(g.ss(g.add(g.mul(n1, .6), g.mul(n2, .5)), .38, .75), MUD_D, MUD_L)
    if key == "lump":
        g.set(I["Base Color"], g.mix(g.ss(g.noise(P, 420, 3), .35, .65, .15, .9), mc, MUD_D)); g.set(I["Roughness"], g.ss(n2, .3, .7, .22, .62)); bu = g.N("ShaderNodeBump"); bu.inputs["Distance"].default_value = .0014; g.L(g.noise(P, 620, 4, .65), bu.inputs["Height"]); g.L(bu.outputs[0], I["Normal"]); return m
    if key == "tyre":
        n3 = g.noise(P, 900, 3); c = g.ss(g.add(mud, g.mul(g.add(n3, -.5), .55)), .22, .62); rub = g.mix(g.ss(n1, .3, .7), (.0135, .0128, .0120), (.0260, .0235, .0205)); film = g.ss(g.add(mud, g.mul(g.add(n1, -.5), .8)), .0, .6, .10, .50); rub = g.mix(film, rub, (.052, .037, .024)); PO, rr = polar(g, P0); sk = g.add(g.mul(g.noise(PO, 70, 5, .62), .62), g.mul(g.noise(P, 13, 2), .50)); dry = g.mul(g.ss(g.add(sk, g.mul(g.add(n2, -.5), .22)), .575, .615), g.ss(rr, .352, .345, 0., .85)); sp = None
        for sc, r1, cut in ((95, .33, .30), (210, .36, .42)): d_, a_, c_ = g.vor(P, sc); k_ = g.mul(g.ss(g.add(c_, g.mul(sk, .5)), cut + .22, cut + .18), g.ss(g.ma(g.add(n2, -.5), .30, d_), g.mul(a_, r1 * .75), g.mul(a_, r1), 1., 0.)); sp = k_ if sp is None else g.m("MAXIMUM", sp, k_)
        rub = g.mix(dry, rub, g.mix(g.ss(n2, .35, .65), (.070, .0500, .0325), (.115, .0835, .0560))); rub = g.mix(g.mul(sp, g.ss(rr, .354, .348, 0., .9)), rub, (.047, .0335, .0220)); g.set(I["Base Color"], g.mix(c, rub, g.mix(g.ss(n1, .35, .65), (.034, .0240, .0155), (.076, .0545, .0360)))); wet = g.ss(g.noise(P, 60, 3), .42, .62)
        g.set(I["Roughness"], g.fm(c, g.fm(wet, .62, .40), g.fm(wet, .60, .24))); bu = g.N("ShaderNodeBump"); bu.inputs["Distance"].default_value = .0007; g.L(g.add(g.add(g.mul(n3, .7), n2), g.add(g.mul(dry, .9), g.mul(sp, 1.3))), bu.inputs["Height"]); g.L(bu.outputs[0], I["Normal"]); return m
    base, rough, met, coat, crough, ex = SPEC[key]; col = base; ro = g.add(rough, g.mul(g.add(n1, -.5), .16)); me = met
    if "decal" in ex:
        s = g.N("ShaderNodeSeparateXYZ"); g.L(P0, s.inputs[0]); x, y, z = s.outputs
        if "decal_f" in ex: u = g.add(g.mul(y, -.4067), g.mul(z, .9135)); u = g.add(u, g.mul(y, .25)); lines = ((.318, .373), (.381, .386), (.392, .3945)); side = 1.0; dc = (.105, .105, .110)
        else: v = g.add(g.add(g.mul(y, .72), g.mul(z, -.69)), .331); u = g.add(g.add(g.mul(y, .69), g.mul(z, .72)), g.mul(v, .8)); lines = ((.395, .520), (.530, .536), (.545, .5475)); side = g.m("COMPARE", v, 0., .0265); dc = (.045, .0045, .0055) if "decal_r" in ex else (.105, .106, .110)
        d = None
        for a, b_ in lines: e = g.mul(g.ss(u, a - .0004, a + .0004), g.ss(u, b_ - .0004, b_ + .0004, 1., 0.)); d = e if d is None else g.add(d, e)
        d = g.mul(d, side); col = g.mix(d, col, dc)
    if "worn" in ex: st = g.N("ShaderNodeVectorMath"); st.operation = "MULTIPLY"; g.L(P, st.inputs[0]); st.inputs[1].default_value = (1., .35, 1.6); w = g.ss(g.add(g.noise(st.outputs[0], 330, 2), g.mul(g.add(n1, -.5), .55)), .60, .68, 0., .75); col = g.mix(w, col, (.27, .27, .27)); me = g.fm(w, met, 1.)
    if "grease" in ex: q = g.ss(g.add(g.mul(n2, .6), g.mul(n1, .5)), .47, .68, 0., .70); col = g.mix(q, col, (.016, .0135, .011)); me = g.fm(q, met, .1); ro = g.fm(q, ro, .30)
    if "grain" in ex: pass
    if "brushed" in ex: st = g.N("ShaderNodeSeparateXYZ"); g.L(P0, st.inputs[0]); r = g.m("SQRT", g.add(g.mul(st.outputs[1], st.outputs[1]), g.mul(st.outputs[2], st.outputs[2]))); col = g.mix(g.ss(r, .070, .074), (.030, .030, .031), col); ro = g.add(ro, g.mul(g.add(g.m("FRACT", g.mul(r, 900.)), -.5), .10))
    if key == "rim": PO, rr = polar(g, P0); mud = g.add(mud, g.add(g.mul(g.ss(rr, .3085, .3178), .42), g.mul(g.add(g.noise(PO, 70, 4, .6), -.5), .70))); q_ = g.N("ShaderNodeSeparateXYZ"); g.L(P0, q_.inputs[0]); an = g.m("FRACT", g.ma(g.m("ARCTAN2", q_.outputs[1], q_.outputs[2]), .4774648, 3.)); ln = g.mul(g.ss(rr, .3030, .3033), g.ss(rr, .3058, .3061, 1., 0.)); col = g.mix(g.mul(ln, g.mul(g.ss(an, .20, .201), g.ss(an, .52, .521, 1., 0.))), col, (.27, .27, .275))
    nb = g.noise(P, 15, 2); dens = g.add(g.mul(mud, 1.62), g.add(g.mul(n1, .55), g.ma(nb, 1.1, -.86))); tot, hgt = None, None; nv = g.N('ShaderNodeTexNoise'); g.L(P, nv.inputs['Vector']); nv.inputs['Scale'].default_value = 210; nv.inputs['Detail'].default_value = 2; dv = g.N('ShaderNodeVectorMath'); dv.operation = 'MULTIPLY_ADD'; g.L(nv.outputs['Color'], dv.inputs[0]); dv.inputs[1].default_value = (.0060,) * 3; g.L(P, dv.inputs[2]); PD = dv.outputs[0]; dr = g.N("ShaderNodeVectorMath"); dr.operation = "MULTIPLY"; g.L(PD, dr.inputs[0]); dr.inputs[1].default_value = (1., 1., .42)          # torn outlines
    for i, (sc, r0, r1, h) in enumerate(((82, .04, .30, .00030), (165, .08, .34, .00022), (370, .10, .38, .00016))):
        d, a, c = g.vor(dr.outputs[0] if i == 1 else PD, sc); rad = g.ma(g.mul(a, a), r1, r0); wob = g.ma(g.add(n2, -.5), .16, d); on = g.ss(g.add(dens, g.ma(c, -1., (0., .05, .15)[i])), -.02, .02); k = g.mul(on, g.ss(wob, g.mul(rad, .72), rad, 1., 0.)); dm = g.mul(k, h)
        tot = k if tot is None else g.m("MAXIMUM", tot, k); hgt = dm if hgt is None else g.m("MAXIMUM", hgt, dm)
    spot = tot; low = .10 if "clean" in ex else 1.; st = g.N("ShaderNodeVectorMath"); st.operation = "MULTIPLY"; g.L(P, st.inputs[0]); st.inputs[1].default_value = (1., 1., .10); run = g.ss(g.noise(st.outputs[0], 135, 2), .53, .63)          # water ran down here
    film = g.mul(g.mul(g.ss(g.add(mud, g.add(g.mul(g.add(n1, -.5), 1.1), g.mul(g.add(nb, -.5), .9))), .28, .92), .46 * low), g.ma(run, -.8, 1.)); thick = g.ss(g.add(g.mul(mud, 1.15), g.add(g.mul(n1, .95), g.mul(n2, .38))), 1.33, 1.43)
    if low < 1: spot = g.mul(spot, .12)
    inv = lambda q: g.m("SUBTRACT", 1., q); keep = g.mul(g.mul(inv(film), inv(g.mul(spot, .93))), inv(thick)); tot = inv(keep); hgt = g.add(hgt, g.mul(thick, g.ma(n2, .0022, .0004)))
    d, a, c = g.vor(P, 260); bead = g.mul(g.mul(g.mul(g.ss(g.ma(nb, .9, c), 1.13, 1.16), 0. if "clean" in ex else 1.), g.ss(d, g.ma(a, .22, .10), g.ma(a, .26, .16), 1., 0.)), keep)
    g.set(I["Base Color"], g.mix(tot, col, g.mix(g.mul(g.mul(spot, inv(thick)), .55), g.mix(g.mul(film, .25), mc, MUD_L), MUD_D))); ro = g.fm(tot, ro, g.ss(g.add(g.mul(n2, .5), g.mul(n1, .5)), .38, .62, .26, .62)); g.set(I["Roughness"], g.fm(bead, ro, .06)); g.set(I["Metallic"], g.mul(g.m("SUBTRACT", 1., tot), me)); g.set(I["Coat Weight"], g.mul(keep, coat)) if coat else None; I["Coat Roughness"].default_value = crough
    if "tint" in ex: I["Specular IOR Level"].default_value = .06; g.set(I["Specular Tint"], g.mix(tot, (1., .10, .09), (1., 1., 1.)))
    bu = g.N("ShaderNodeBump"); bu.inputs["Distance"].default_value = 1.; g.L(g.add(hgt, g.add(g.mul(bead, .0004), g.mul(g.noise(P, 1400, 2), .00012 if "grain" in ex or key in ("rubber", "grip") else .000006))), bu.inputs["Height"]); g.L(bu.outputs[0], I["Normal"]); return m
