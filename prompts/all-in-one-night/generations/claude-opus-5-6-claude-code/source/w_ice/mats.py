"""materials of the ice world. Water is not a volume: every wet material fades into the water colour with the length of the path through the water"""
from lib import *
TX = "/root/work/christmas/tex/"; TI = "/root/work/christmas/w_ice/tex/"; RZ = az(0) + math.pi / 2          # turn of the globe in the film
CLUE = (np.array([-.255, -.50]), np.array([-.300, .09])); GAUGE = .050                                        # the two scored lines
_cd = unit(CLUE[1] - CLUE[0]); _cn = np.array([_cd[1], -_cd[0]]); LINES = [(CLUE[0] + _cn * GAUGE * s, CLUE[1] + _cn * GAUGE * s) for s in (-.5, .5)]
HOLE = np.array([.13, -.14]); HOLE_R = .017
G_ = {}
def water_group(center):
    g = bpy.data.node_groups.new("WATER", "ShaderNodeTree"); t = g
    for nm, ty in (("Fac", "Float"), ("Color", "Color"), ("Tint", "Color"), ("P", "Vector"), ("I", "Vector"), ("Dist", "Float")): g.interface.new_socket(nm, in_out="OUTPUT", socket_type="NodeSocket" + ty)
    o = t.nodes.new("NodeGroupOutput"); tc = t.nodes.new("ShaderNodeTexCoord"); tc.object = center; P = tc.outputs["Object"]; ge = t.nodes.new("ShaderNodeNewGeometry")
    r = t.nodes.new("ShaderNodeVectorRotate"); r.rotation_type = "Z_AXIS"; put(t, r.inputs["Vector"], ge.outputs["Incoming"]); r.inputs["Angle"].default_value = -RZ; I = r.outputs[0]
    b = X(t, vm(t, "DOT_PRODUCT", P, I)); c = X(t, vm(t, "DOT_PRODUCT", P, P)); d = ((b * b - c + .785 ** 2).max(0.0).sqrt() - b).max(0.0)
    fac = 1.0 - (d * -.92).exp(); x, y, z = sep(t, P)
    nz = t.nodes.new("ShaderNodeTexNoise"); put(t, nz.inputs["Vector"], P); nz.inputs["Scale"].default_value = 1.7; nz.inputs["Detail"].default_value = 2.0; m = X(t, nz.outputs[0]) * 1.3 + .35
    h = z.ss(-.72, .36); h2 = (h ** 1.5) * m; side = (x * .45 + 1.0); lead = ((x - .30) * (x - .30) * -14.0 + (z + .03) * (z + .03) * -16.0 - (y - .7) * (y - .7) * 1.6).exp()
    col = comb(t, h2 * side * .0060 + .0005 + lead * .0050, h2 * side * .046 + .0040 + lead * .040, h2 * side * .0385 + .0043 + lead * .034); tint = comb(t, (d * -1.2).exp(), (d * -.12).exp(), (d * -.45).exp())
    for nm, v in (("Fac", fac), ("Color", col), ("Tint", tint), ("P", P), ("I", I), ("Dist", d)): put(t, o.inputs[nm], v)
    G_["w"] = g; return g
def W(n):
    if not hasattr(n, "w"): q = n("Group"); q.node_tree = G_["w"]; n.w = q.outputs
    return n.w
def tinted(n, col): return vm(n.t, "MULTIPLY", rgb(n, col), W(n)["Tint"])
def rgb(n, c):
    if hasattr(c, "__len__"): return comb(n.t, *map(float, c[:3]))
    return c
def mixc(n, f, a, b): return n("Mix", dict(data_type="RGBA"), i0=f, i6=(*a, 1) if hasattr(a, "__len__") else a, i7=(*b, 1) if hasattr(b, "__len__") else b).outputs[2]
def noise(n, vec, scale, detail=4, rough=.55, dist=0.0): return X(n.t, n("TexNoise", None, Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0])
def off(m): m.cycles.emission_sampling = "NONE"; return m
def wet(n, sh, dry=False, fade=None):
    if dry: return off(n.out(sh))
    w = W(n); f = w["Fac"] if fade is None else X(n.t, w["Fac"]) * fade; return off(n.out(n("MixShader", None, Fac=f, i1=sh, i2=n("Emission", None, Color=w["Color"], Strength=1.0))))
def glow(n, sh, col, st=1.0): return n("AddShader", None, i0=sh, i1=n("Emission", None, Color=col, Strength=st))
def attr(n, name, out="Fac"): return X(n.t, n("Attribute", dict(attribute_name=name)).outputs[out])
def bump(n, h, st, dist=.002, nrm=None):
    q = n("Bump", None, Height=h.v if isinstance(h, X) else h, Strength=st, Distance=dist)
    if nrm is not None: n.put(q, "Normal", nrm)
    return q.outputs[0]
def v(x): return x.v if isinstance(x, X) else x
def crack(n, P, scale, width, warp=.25, seed=0.0):
    """thin lines between cells, crooked: 1 on the crack"""
    q = n("TexNoise", None, Vector=P, Scale=scale * 1.3, Detail=5, Roughness=.6); w = vm(n.t, "MULTIPLY_ADD", vm(n.t, "SUBTRACT", q.outputs["Color"], (.5, .5, .5)), (warp, warp, warp * .3)); w.node.inputs[2].default_value = (seed, seed * .7, seed * 1.3)
    e = X(n.t, n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=vm(n.t, "ADD", vm(n.t, "MULTIPLY", P, (1, 1, .35)), w), Scale=scale).outputs[0]); return 1.0 - e.ss(0.0, width)
def line_dist(n, P):
    """distance to the nearer of the two scored lines, and 0..1 along them"""
    x, y, z = sep(n.t, P); r = None
    c = (CLUE[0] + CLUE[1]) / 2; L = np.linalg.norm(CLUE[1] - CLUE[0]) / 2
    u = (x - float(c[0])) * float(_cd[0]) + (y - float(c[1])) * float(_cd[1]); w = (x - float(c[0])) * float(_cn[0]) + (y - float(c[1])) * float(_cn[1])
    wob = noise(n, P, 22, 3) * .006 - .003; a = ((w + wob).abs() - GAUGE / 2).abs(); e = (u.abs() - L).max(0.0); return (a * a + e * e).sqrt()
def ice_under():
    n = N("ice from below"); w = W(n); P, I = w["P"], w["I"]; t = n.t
    deep = [vm(t, "ADD", P, vm(t, "MULTIPLY", I, (-d, -d, -d))) for d in (.018, .05)]
    snow = noise(n, deep[0], 2.3, 5, .6); fine = noise(n, P, 24, 8, .70); plate = X(t, n("TexVoronoi", dict(feature="F1"), Vector=vm(t, "ADD", P, vm(t, "SCALE", n("TexNoise", None, Vector=P, Scale=30, Detail=3).outputs["Color"], scale=.022)), Scale=120).outputs[0]); specks = (1.0 - plate.ss(.12, .30)) * noise(n, P, 12, 3).ss(.48, .66); hair = crack(n, P, 19, .045, .10, 5.0) * noise(n, P, 5, 2).ss(.46, .62); lead = noise(n, P, 1.4, 2)
    c0 = crack(n, P, 3.1, .035, .28); c1 = crack(n, deep[0], 6.5, .05, .22, 3.1); c2 = crack(n, deep[1], 5.2, .09, .30, 7.7); gate = noise(n, P, 2.1, 1).ss(.42, .62)
    thick = attr(n, "thick"); base = n.ramp(v(snow * .72 + fine * .28), [(.38, (.001, .008, .008)), (.50, (.006, .033, .030)), (.61, (.025, .12, .102)), (.73, (.095, .34, .285))], "B_SPLINE")
    ld = line_dist(n, P); chip = noise(n, P, 95, 4, .7); worn = noise(n, P, 13, 3).ss(.26, .46); cut = (1.0 - (ld + (chip - .5) * .0036).ss(.0005, .0026)) * worn * (chip * .8 + .55); halo = (ld * ld * -900.0).exp()
    x, y, z = sep(t, P); hd = ((x - float(HOLE[0])) * (x - float(HOLE[0])) + (y - float(HOLE[1])) * (y - float(HOLE[1]))).sqrt(); hole = (hd * -28.0).exp()
    cr = (c0 * (gate * .60 + .05) + c1 * .13 + c2 * .07 + hair * .10 + specks * .11) * (1.0 - thick * .8)
    e = vm(t, "ADD", vm(t, "SCALE", base, scale=(1.0 - thick * .78) * (1.0 - halo * .25)), vm(t, "SCALE", (.30, .95, .78), scale=cr + halo * .05 + (1.0 - ld.ss(.003, .0075)) * chip.ss(.45, .7) * .07))
    e = vm(t, "ADD", e, vm(t, "ADD", vm(t, "SCALE", (.42, .92, .88), scale=cut * .42), vm(t, "SCALE", (1.0, .52, .18), scale=hole * .30)))
    scal = X(t, n("TexVoronoi", dict(feature="SMOOTH_F1"), Vector=P, Scale=46).outputs[0]); bm = bump(n, fine * 1.0 + scal * .35 + plate * .25 + c0 * -.5 + cut * -.8, .75, .007)
    b = n("BsdfPrincipled", None, Base_Color=tinted(n, mixc(n, v(fine), (.065, .15, .135), (.27, .37, .35))), Roughness=.28, Normal=bm, IOR=1.31)
    lp = n("LightPath"); k = X(t, lp.outputs["Is Camera Ray"]) * -47.0 + 48.0 - X(t, lp.outputs["Is Glossy Ray"]) * 28.0      # as a lamp for the sea below it the ice is stronger than it looks
    e = vm(t, "ADD", e, vm(t, "SCALE", (.034, .012, .016), scale=1.0 - X(t, lp.outputs["Is Camera Ray"])))
    return wet(n, glow(n, b, e, k))
def ice_hang():
    n = N("hanging ice"); w = W(n); P = w["P"]; t = n.t; s = attr(n, "s"); r = attr(n, "rnd"); f = noise(n, P, 60, 4, .6); fa = X(t, n("TexVoronoi", None, Vector=P, Scale=170).outputs[0])
    rg = X(t, n("TexWave", dict(bands_direction="Z"), Vector=P, Scale=70, Distortion=5.0, Detail=3).outputs[1]); bm = bump(n, f * .6 + fa * .5 + rg * .10, .45, .0024); frost = (noise(n, P, 24, 4) + r * .35 + s * -.15).ss(.52, .90); tp = s.ss(.02, .42) * .72 + .28; c = tinted(n, vm(t, "SCALE", (.29, .37, .355), scale=tp))
    milk = n("MixShader", None, Fac=.55, i1=n("BsdfDiffuse", None, Color=c, Normal=bm), i2=n("BsdfTranslucent", None, Color=c, Normal=bm))
    clear = n("BsdfGlass", None, Color=tinted(n, (.82, .98, .94)), Roughness=.10, IOR=1.22, Normal=bm)
    core = X(t, n("LayerWeight", None, Blend=.5).outputs["Facing"]); sh = n("MixShader", None, Fac=(frost * .50 + (1.0 - core) * .30 + s * -.15 + .12).clamp(), i1=clear, i2=milk); gl = n("BsdfGlossy", None, Color=(1, 1, 1), Roughness=.085, Normal=bm)
    sh = n("MixShader", None, Fac=v(X(t, n("Fresnel", None, IOR=1.36, Normal=bm).outputs[0]) * 1.25), i1=sh, i2=gl)
    # frost crystals: every cell looks its own way, so the lamp lights them one after another as it swings by
    cr = n("TexVoronoi", None, Vector=P, Scale=270); cn_ = vm(t, "NORMALIZE", vm(t, "ADD", n("NewGeometry").outputs["Normal"], vm(t, "SCALE", vm(t, "SUBTRACT", cr.outputs["Color"], (.5, .5, .5)), scale=1.5)))
    sh = n("MixShader", None, Fac=v(sep(t, cr.outputs["Color"])[0].ss(.45, .75) * (1.0 - X(t, cr.outputs[0]) * 1.2).clamp() * .30), i1=sh, i2=n("BsdfGlossy", None, Color=(.95, 1, .98), Roughness=.13, Normal=cn_))
    up = (1.0 - s); e = vm(t, "SCALE", (.10, .42, .35), scale=up * (1.0 - up) * (r * .20 + .08)); return wet(n, n("MixShader", None, Fac=attr(n, "a"), i1=n("BsdfTransparent"), i2=glow(n, sh, e)), fade=attr(n, "a"))
def snow_mat(name="snow", under=None):
    n = N(name); ob = n("TexCoord").outputs["Object"]; t = n.t; q = n("Mapping", None, Vector=ob, Scale=(5, 5, 5)); nr = n("TexImage", dict(projection="BOX", projection_blend=.3)); nr.image = bpy.data.images.load(TX + "snow_02_nor_gl.jpg", check_existing=True); nr.image.colorspace_settings.name = "Non-Color"; n.put(nr, "Vector", q)
    a = noise(n, ob, 30, 6, .65); bl = noise(n, ob, 5, 3); bm = bump(n, a * .7 + noise(n, ob, 240, 2) * .25, .5, .004, n("NormalMap", None, Color=nr.outputs[0], Strength=.5).outputs[0])
    b = n("BsdfPrincipled", None, Base_Color=mixc(n, v(bl), (.70, .77, .86), (.88, .91, .95)), Roughness=.55, Normal=bm, Subsurface_Weight=0.0); b = glow(n, b, (.016, .024, .038), sep(n.t, n("NewGeometry").outputs["Normal"])[2].max(0.0)) if name == "fir snow" else b; return off(n.out(b))
def ice_cut():
    n = N("ice against the glass"); w = W(n); P, I = w["P"], w["I"]; t = n.t; h = attr(n, "v"); fl = noise(n, P, 7, 5, .6); e = None
    snow = (h + (fl - .5) * .30).ss(.70, .735); base = n.ramp(v(h + (noise(n, P, 5, 3) - .5) * .5), [(.0, (.012, .075, .066)), (.45, (.030, .15, .135)), (.95, (.070, .27, .26))])
    for d, k in ((.006, .34), (.022, .22), (.05, .12)):
        q = vm(t, "ADD", P, vm(t, "MULTIPLY", I, (-d, -d, -d))); vo = n("TexVoronoi", None, Vector=vm(t, "MULTIPLY", q, (1, 1, 3.4)), Scale=52 - d * 300); rr = sep(t, vo.outputs["Color"])
        bub = (1.0 - X(t, vo.outputs[0]).ss(.20, .27)) * rr[0].ss(.45, .9); ck = crack(n, vm(t, "MULTIPLY", q, (1, 1, .5)), 9 - d * 60, .03, .3, d * 90); e = (bub + ck * .55) * k if e is None else e + (bub + ck * .55) * k
    em = vm(t, "ADD", base, vm(t, "SCALE", (.42, .95, .86), scale=e * (h * .8 + .3)))
    ic = glow(n, n("BsdfPrincipled", None, Base_Color=(.10, .26, .25), Roughness=.12, IOR=1.31, Normal=bump(n, fl, .25, .004)), em); sn = glow(n, n("BsdfPrincipled", None, Base_Color=(.80, .86, .93), Roughness=.6, Normal=bump(n, noise(n, P, 45, 6, .6), .35, .003)), (.010, .015, .024), 1.0)
    return off(n.out(n("MixShader", None, Fac=v(snow), i1=ic, i2=sn)))
def boxtex(n, vec, path, scale, space="sRGB"):
    q = n("TexImage", dict(projection="BOX", projection_blend=.25)); q.image = bpy.data.images.load(path, check_existing=True); q.image.colorspace_settings.name = space; n.put(q, "Vector", vm(n.t, "SCALE", vec, scale=scale)); return q.outputs[0]
def sand():
    n = N("sea floor"); w = W(n); P = w["P"]; t = n.t; a = boxtex(n, P, TI + "coast_sand_rocks_02_diffuse.jpg", 4.6); b = boxtex(n, P, TI + "shell_floor_01_diffuse.jpg", 6.3); f = noise(n, P, 5, 5); k = f.ss(.50, .62)
    c = mixc(n, v(k), a, b); c = vm(t, "MULTIPLY", c, mixc(n, v(noise(n, P, 2.4, 3)), (1.0, 1.05, .88), (2.0, 1.9, 1.65))); nr = boxtex(n, P, TI + "coast_sand_rocks_02_nor_gl.jpg", 4.6, "Non-Color")
    ds = X(t, boxtex(n, P, TI + "coast_sand_rocks_02_displacement.jpg", 4.6, "Non-Color")); return wet(n, n("BsdfPrincipled", None, Base_Color=tinted(n, c), Roughness=.8, Normal=bump(n, ds + noise(n, P, 90, 4) * .3, .8, .008)))
def stone():
    n = N("sea stone"); w = W(n); P = w["P"]; t = n.t; a = boxtex(n, P, TX + "rock_face_diffuse.jpg", 3.4); d = X(t, boxtex(n, P, TX + "rock_face_displacement.jpg", 3.4, "Non-Color")); up = sep(t, n("NewGeometry").outputs["Normal"])[2]
    f = noise(n, P, 13, 6, .65); crust = f.ss(.56, .60); algae = noise(n, P, 7, 5).ss(.50, .68); c = vm(t, "MULTIPLY", a, (.95, 1.0, .88)); c = mixc(n, v(algae * .75), c, (.055, .080, .028)); c = mixc(n, crust * .8, c, (.52, .20, .27)); c = mixc(n, v((up * .8 + f * .5).ss(.75, 1.15) * .75), c, (.42, .38, .28))
    return wet(n, n("BsdfPrincipled", None, Base_Color=tinted(n, c), Roughness=.62, Normal=bump(n, d + f * .5 + crust * .15, .9, .010)))
def soft(name, c0, c1, trans=.45, rough=.35, spec=.5, glowc=None, vary="rnd", grad=None):
    """leaf, tentacle, cloth: colour between c0 and c1 by the piece, light shines through"""
    n = N(name); w = W(n); P = w["P"]; r = attr(n, vary); h = attr(n, "h"); f = noise(n, P, 70, 4); c = mixc(n, v((r * .7 + f * .6 - .15).clamp()), c0, c1)
    if grad: c = mixc(n, v(h.ss(.55, 1.0)), c, grad)
    c = tinted(n, c); nm = bump(n, f, .3, .002); s = n("BsdfPrincipled", None, Base_Color=c, Roughness=rough, Normal=nm, Specular_IOR_Level=spec); s = n("MixShader", None, Fac=trans, i1=s, i2=n("BsdfTranslucent", None, Color=c))
    if glowc: s = glow(n, s, glowc)
    return wet(n, s)
def plain(name, c, rough=.5, metal=0.0, dirt=.25, dry=False, em=None, est=1.0, bump_=.25, scale=40, **kw):
    n = N(name); P = n("TexCoord").outputs["Object"]; f = noise(n, P, scale, 6, .65); f2 = noise(n, P, scale * 6, 3); k = tuple(x * (1 - dirt * 1.6) for x in c); cc = mixc(n, v((f * 1.6 - .3).clamp()), k, c)
    s = n("BsdfPrincipled", None, Base_Color=cc if dry else tinted(n, cc), Roughness=v(f * .3 + rough - .15), Metallic=metal, Normal=bump(n, f * .7 + f2 * .3, bump_, .0012), **kw)
    if em: s = glow(n, s, em, est)
    return wet(n, s, dry)
def brass_mat(name="sea brass", c=((.20, .105, .030), (.78, .50, .17)), patina=(.16, .42, .33), amount=.5):
    n = N(name); ob = n("TexCoord").outputs["Object"]; t = n.t; f = noise(n, ob, 46, 8, .66); g = noise(n, ob, 14, 4); ao = attr(n, "occ")                  # baked by occ.py, no Ambient Occlusion node: OptiX compiles for minutes with one
    st = noise(n, vm(t, "MULTIPLY", ob, (90, 90, 14)), 1.0, 4); pl = X(t, n("TexNoise", None, Vector=vm(t, "FLOOR", vm(t, "MULTIPLY", ob, (30, 40, 40))), Scale=3.7, Detail=0).outputs[0]); drip = noise(n, vm(t, "MULTIPLY", ob, (150, 150, 9)), 1.0, 5, .65); dirt = ((1.0 - ao) * 1.7 + (f - .5) * 2.6 + (drip - .5) * 2.0 + (g - .5) * 1.6 + (pl - .5) * .5 + amount - .66).ss(0.0, .42)
    m = n("BsdfPrincipled", None, Base_Color=tinted(n, mixc(n, (f * 1.5 + pl * .7 - .55).clamp(), c[0], c[1])), Metallic=1.0, Roughness=(f * .42 + drip * .15 + .06), Normal=bump(n, f * .5 + noise(n, ob, 320, 2) * .2 + g * 1.2, .30, .0012))
    p = n("BsdfPrincipled", None, Base_Color=tinted(n, mixc(n, v(g), tuple(x * .28 for x in patina), patina)), Roughness=.72, Normal=bump(n, f, .5, .0012)); return wet(n, n("MixShader", None, Fac=v(dirt * .85), i1=m, i2=p))
def emit(name, col, st, dry=False):
    n = N(name); e = n("Emission", None, Color=col, Strength=st); m = wet(n, e, dry); m["strength"] = st; return m, e
def clear_glass(name="porthole glass", col=(1, 1, 1), k=1.0):
    n = N(name); f = n("Fresnel", None, IOR=1.5); return off(n.out(n("MixShader", None, Fac=v(X(n.t, f.outputs[0]) * k), i1=n("BsdfTransparent", None, Color=col), i2=n("BsdfGlossy", None, Color=(1, 1, 1), Roughness=.03))))
def air():
    """bubble of air in water: silver from the side, clear where one looks straight in"""
    n = N("air in water"); lw = X(n.t, n("LayerWeight", None, Blend=.5).outputs["Facing"]); r = lw.ss(.30, .72); return wet(n, n("MixShader", None, Fac=v(r * .9 + .05), i1=n("BsdfTransparent", None, Color=(.93, 1, .98)), i2=n("BsdfGlossy", None, Color=(.85, 1, .96), Roughness=.05)))

def block_mat():
    n = N("broken ice"); ob = n("TexCoord").outputs["Object"]; t = n.t; f = noise(n, ob, 26, 6, .65); up = sep(t, n("NewGeometry").outputs["Normal"])[2]; sn = (up + (f - .5) * 1.1).ss(.30, .52); bm = bump(n, f * .7 + noise(n, ob, 150, 3) * .3, .5, .004)
    ic = glow(n, n("BsdfPrincipled", None, Base_Color=n.ramp(noise(n, ob, 11, 3), [(.35, (.20, .42, .50)), (.65, (.50, .70, .76))]), Roughness=.22, Normal=bm, IOR=1.31), (.004, .012, .015)); return off(n.out(n("MixShader", None, Fac=sn, i1=ic, i2=n("BsdfPrincipled", None, Base_Color=(.84, .88, .94), Roughness=.6, Normal=bm))))
