"""Materials of the hands. Colours, hair and the way to write node trees come straight from alien/skin.py, so the hand always matches the rest of the body. Only used inside Blender.
Points carry: rest (place in the resting body, cm), skin (coat, wet, hollow), mark (scar, blood, dark fold at a joint), own (dust, worn pad, thin web), prints (ridge number, how much ridge, bed of the nail)."""
import bpy, importlib.util, os, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
def _alien():
    if "alien_skin_for_hand" not in sys.modules: q = importlib.util.spec_from_file_location("alien_skin_for_hand", ROOT / os.environ.get("ALIEN_SKIN", "alien/skin.py")); m = importlib.util.module_from_spec(q); sys.modules["alien_skin_for_hand"] = m; q.loader.exec_module(m)
    return sys.modules["alien_skin_for_hand"]
# The coat of body and arms: a warm fawn brown, dark at the root, pale at the tip. The same numbers belong into BODY_COAT of alien/skin.py (and COARSE into its hair_material), so that upper arm and forearm have one coat; mine count here.
WARM = dict(hair=((.047, .030, .021, 1), (.205, .131, .093, 1)), under=((.051, .033, .0242, 1), (.090, .058, .0425, 1)), under_pale=(.263, .192, .141, 1), dust=(.435, .320, .218, 1), ash=((.203, .155, .125, 1), (.455, .360, .290, 1)), bone=((.228, .169, .1255, 1), (.565, .443, .3375, 1)), sheen=(.12, .45, (.62, .48, .36, 1)), ior=1.36, rough=.42)      # deer brown. Hair makes the ratios stronger than they stand here: a little less blue looks olive in the film, a little more looks purple
COARSE = (.061, .039, .0285, 1)                                                          # the darker single hairs among them
def body_coat(): return {**getattr(_alien(), "BODY_COAT", {}), **WARM}
DUST = (.330, .262, .196, 1); PAD = (.200, .138, .117, 1); FOLD = (.016, .0095, .009, 1); DARK = (.018, .012, .012, 1); SCAR = (.235, .165, .142, 1)
DULL = (1., 1.)                                                                          # our image in the water, against the sun: how much of the shine goes altogether, on bare skin and under the coat
NAKED = (.85, .70, .60)                                                                  # and what bare skin is multiplied with there (the skin under the coat takes BEHIND of alien/skin.py)
def skin(image=False):
    S = _alien(); B = body_coat(); m, k, out = S.new("hd_skin_wet" if image else "hd_skin"); rest = k.attr("rest"); theirs, jpale, jdust = k.sep(k.attr("join")); coat, wet, cav = k.sep(k.attr("skin")); scar, blood, fold = k.sep(k.attr("mark")); dust, pad, thin = k.sep(k.attr("own")); num, ridge, bed = k.sep(k.attr("prints")); n1, n2, n3, n4 = k.noise(rest, .30, 4), k.noise(rest, 1.7, 4), k.noise(rest, 8., 3), k.noise(rest, .75, 5, .62)
    c = k.mix(k.step(n1, .32, .68), S.BARE[0], S.BARE[1]); c = k.mix(k.mul(k.step(n2, .48, .72), .55), c, S.BARE[2]); c = k.mix(k.mul(k.step(n3, .55, .75), .30), c, (.17, .13, .11, 1)); c = k.mix(k.mul(blood, k.m("MULTIPLY_ADD", n2, .7, .45)), c, S.BLOOD)
    c = k.mix(k.mul(k.step(n4, .47, .62), .62, k.sub(1., pad)), c, (.030, .0185, .0175, 1)); fr = k.noise(rest, 3.4, 4, .62); c = k.mix(k.mul(k.step(fr, .56, .66), .55, k.sub(1., k.mul(pad, .6))), c, (.024, .015, .0145, 1)); c = k.mix(k.mul(pad, k.m("MULTIPLY_ADD", n2, .8, .40)), c, PAD); c = k.mix(k.mul(scar, .8), c, SCAR); c = k.mix(k.mul(bed, .6), c, (.05, .030, .026, 1))
    c = k.mix(k.mul(cav, .80), c, DARK); c = k.mix(k.mul(fold, .88), c, FOLD); c = k.mix(1., c, k.mix(k.m("MULTIPLY_ADD", k.big(pad, scar), .8, 0., clamp=True), (.70, .66, .66, 1), (.92, .88, .87, 1)), "MULTIPLY"); c = k.mix(coat, c, k.mix(n2, *B["under"])); grain = k.step(k.noise(rest, 14., 3, .7), .30, .62); powder = k.mul(dust, k.m("MULTIPLY_ADD", grain, .75, .30), clamp=False) if False else k.mul(dust, k.m("MULTIPLY_ADD", grain, .75, .30)); c = k.mix(powder, c, k.mix(coat, DUST, B["dust"])); c = k.mix(k.mul(wet, .30), c, (.020, .013, .012, 1))
    u = k.mix(k.mul(jpale, .75), k.mix(n2, *B["under"]), B["under_pale"]); u = k.mix(k.mul(cav, .66), u, (.012, .008, .0072, 1)); c = k.mix(theirs, c, k.mix(k.mul(jdust, .55), u, B["dust"]))          # at the elbow: exactly the ground of the alien's own coat, with its dust and its pale places (api.Pair._join)
    e1, e2 = k.step(k.cells(rest, 9.5), 0, .20), k.step(k.cells(rest, 21.), 0, .26); pore = k.noise(rest, 42., 2, .6); micro = k.mul(k.add(k.mul(e1, .55), k.mul(e2, .30), k.mul(pore, .32)), k.sub(1., k.mul(coat, .6)), k.sub(1., k.mul(pad, .72))); N = k.bump(micro, .00016, .85); line = k.m("MULTIPLY_ADD", k.m("SINE", k.mul(num, 6.28318)), .5, .5); N = k.bump(k.mul(k.m("POWER", line, .55), ridge), .00013, .9, N)
    rough = k.m("SUBTRACT", k.m("MULTIPLY_ADD", n3, .20, .39), k.mul(wet, .20)); rough = k.add(rough, k.mul(coat, .25), k.mul(powder, .42), k.mul(pad, -.055), k.mul(cav, .08))
    shine = still = 1.                                                                         # image = our image in the water: we look at it against the sun, so no white shine and a deeper brown, like the alien's own coat (alien/skin.py behind()). The hands we see directly go without: light that runs from hair to hair passes through that rule too and would make them darker
    if image and hasattr(S, "behind"): on = S.behind(k, True); c = k.mix(on, c, k.v("MULTIPLY", c, k.mix(coat, (*NAKED, 1), (*S.BEHIND["skin"], 1)))); shine = k.m("MULTIPLY_ADD", on, S.BEHIND["shine"], 1.); still = k.sub(1., k.mul(S.behind(k), k.m("MULTIPLY_ADD", coat, DULL[1] - DULL[0], DULL[0])))          # still: also where the sun only grazes the skin. At so flat an angle the least shine mirrors nearly all of it and the palm was chalk white (23.0 s)
    out(k.bsdf(Base_Color=c, Roughness=rough, Specular_IOR_Level=k.mul(k.m("MULTIPLY_ADD", k.big(coat, powder), -.27, .44), shine, still), Subsurface_Weight=k.add(.12, k.mul(blood, .30), k.mul(thin, .22)), Subsurface_Radius=(1., .42, .27), Subsurface_Scale=k.m("MULTIPLY_ADD", thin, .0012, .0028), Coat_Weight=k.mul(wet, .9, shine, still), Coat_Roughness=.09, Coat_IOR=1.36, Sheen_Weight=k.mul(coat, B["sheen"][0], shine), Sheen_Roughness=B["sheen"][1], Sheen_Tint=B["sheen"][2], Normal=N)); return m
def hair(name="hd_hair", packed=False, wet=False):
    """The alien's hair material with the colours above. My own hairs also carry their brightness (attribute shade, hand/fur.py). wet: for our image in the water, see skin()."""
    S = _alien(); S.BODY_COAT = body_coat(); rule = getattr(S, "BEHIND", None)
    if rule and not wet: S.BEHIND = dict(hair=(1., 1., 1.), ior=0., skin=(1., 1., 1.), shine=0.)
    m = S.hair_material(name, packed=packed); nt = m.node_tree; k = S.K(nt); k.x = 300
    if rule: S.BEHIND = rule
    for n in nt.nodes:
        for q in n.inputs:
            if q.type == "RGBA" and not q.is_linked and max(abs(a - b) for a, b in zip(q.default_value, (.030, .0225, .019, 1))) < 1e-4: q.default_value = COARSE
    if not packed: h = next(n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED").inputs["Color"]; f = k.attr("shade", "Fac"); k.put(h, k.v("MULTIPLY", h.links[0].from_socket, k.xyz(f, f, k.m("MULTIPLY", f, k.m("POWER", k.m("MINIMUM", f, 1.), -.30)))))          # dark hair makes the ratios stronger still, so it gets more blue: chestnut, not mustard
    return m
SLEEVE = dict(ior=1.02, hair=None)                                                         # the long hairs on my forearm in the water, against the sun: how much their surface bends the light (1.12 in the alien's coat, 1 = no shine at all), hair = another BEHIND["hair"]
def sleeve():
    """The alien's coat once more, for the long hairs of sleeve.py: the same colours, but hardly any white shine on the single hair. The sun behind us only grazes them there, and the lit piece above the elbow looked like a pale cuff (22.9 s)."""
    S = _alien(); rule = S.BEHIND; S.BEHIND = {**rule, "ior": SLEEVE["ior"] - body_coat()["ior"], "hair": SLEEVE["hair"] or rule["hair"]}
    try: m = hair("hd_sleeve_wet", packed=True, wet=True)
    finally: S.BEHIND = rule
    for n in m.node_tree.nodes:
        if n.type == "MATH" and n.operation == "MAXIMUM" and any(not q.is_linked and abs(q.default_value - 1.10) < 1e-4 for q in n.inputs[:2]):
            for q in n.inputs[:2]:
                if not q.is_linked: q.default_value = 1.02
    return m
def nail():
    """Dark horn, ribbed lengthwise, dull and dusty at the root, worn pale at the edge."""
    S = _alien(); m, k, out = S.new("hd_nail"); rest = k.attr("rest"); w, u, dirt = k.sep(k.attr("nail")); f = k.noise(k.xyz(k.mul(u, 7.), k.mul(w, 1.1), k.v("DOT_PRODUCT", rest, (.31, .17, .23))), 1.6, 4, .6); g = k.noise(rest, 9., 4, .6)
    c = k.mix(f, (.014, .010, .009, 1), (.050, .034, .028, 1)); c = k.mix(k.mul(k.step(w, .74, 1.), k.m("MULTIPLY_ADD", f, .7, .30)), c, (.150, .108, .080, 1)); c = k.mix(k.mul(k.step(w, .26, .08), .5), c, (.070, .044, .036, 1)); c = k.mix(k.mul(k.step(g, .62, .74), .35), c, (.12, .09, .07, 1)); p = k.mul(dirt, k.step(g, .38, .68), .62); c = k.mix(p, c, DUST)
    N = k.bump(k.add(k.mul(f, .7), k.mul(k.noise(rest, 30., 2), .25)), .00012, .8); out(k.bsdf(Base_Color=c, Roughness=k.add(.33, k.mul(g, .22), k.mul(p, .40), k.mul(k.step(w, .82, .97), .18)), Specular_IOR_Level=.5, Subsurface_Weight=.12, Subsurface_Radius=(1., .5, .3), Subsurface_Scale=.0012, Normal=N)); return m
def cord(name="hd_cord", loose=0.):
    """Silver plant thread, grubby in the hollows, twisted fibres."""
    S = _alien(); m, k, out = S.new(name); rest = k.attr("rest"); s, a, h = k.sep(k.attr("thread")); fib = k.m("SINE", k.add(k.mul(s, 21.), k.mul(a, 18.85))); n, g = k.noise(rest, 1.15, 4, .6), k.noise(rest, 7., 4, .65); c = k.mix(g, (.33, .315, .285, 1), (.52, .505, .465, 1)); c = k.mix(k.mul(k.step(n, .36, .62), .70), c, (.200, .158, .116, 1)); c = k.mix(k.mul(h, .75), c, (.085, .066, .052, 1)); c = k.mix(k.mul(k.step(fib, .1, -.9), .35), c, (.17, .15, .125, 1))
    out(k.bsdf(Base_Color=c, Roughness=.56, Specular_IOR_Level=.45, Sheen_Weight=.45, Sheen_Roughness=.35, Sheen_Tint=(.92, .92, .9, 1), Subsurface_Weight=.12, Subsurface_Radius=(1., .8, .6), Subsurface_Scale=.0008, Normal=k.bump(k.add(k.mul(fib, .5), k.mul(g, .6)), .00016, .9))); return m
def bead():
    S = _alien(); m, k, out = S.new("hd_bead"); rest = k.attr("rest"); i, edge, _ = k.sep(k.attr("thread")); n, g = k.noise(rest, 2.6, 5, .6), k.noise(rest, 15., 3, .6); c = k.mix(k.m("GREATER_THAN", i, .5), (.215, .088, .044, 1), (.270, .165, .100, 1)); c = k.mix(k.mul(k.step(n, .44, .64), .7), c, (.095, .045, .030, 1)); c = k.mix(k.mul(k.step(g, .62, .72), .6), c, (.42, .30, .20, 1)); c = k.mix(k.mul(edge, .8), c, (.07, .045, .034, 1)); out(k.bsdf(Base_Color=c, Roughness=k.m("MULTIPLY_ADD", n, -.35, .72), Specular_IOR_Level=.35, Normal=k.bump(k.add(k.mul(n, .6), k.mul(g, .4)), .00035, .8))); return m
def bone():
    S = _alien(); m, k, out = S.new("hd_bone"); rest = k.attr("rest"); n, g = k.noise(rest, 1.9, 5, .6), k.noise(k.v("MULTIPLY", rest, (6., 6., 1.4)), 2.2, 4, .6); c = k.mix(n, (.40, .325, .225, 1), (.63, .56, .44, 1)); crack = k.step(k.m("ABSOLUTE", k.sub(g, .5)), .018, .0); c = k.mix(k.mul(crack, .8), c, (.11, .075, .050, 1)); c = k.mix(k.mul(k.step(n, .50, .30), .5), c, (.22, .155, .10, 1)); out(k.bsdf(Base_Color=c, Roughness=k.m("MULTIPLY_ADD", n, .25, .26), Specular_IOR_Level=.5, Subsurface_Weight=.25, Subsurface_Radius=(1., .7, .45), Subsurface_Scale=.002, Normal=k.bump(k.sub(k.mul(n, .5), k.mul(crack, .6)), .0002, .7))); return m
def fuzz():
    S = _alien(); m, k, out = S.new("hd_fuzz"); h = k.new("ShaderNodeBsdfHairPrincipled"); h.model = "CHIANG"; h.parametrization = "COLOR"
    for n, v in (("Color", (.60, .58, .53, 1)), ("Roughness", .42), ("Radial Roughness", .6), ("Coat", 0.), ("IOR", 1.5)): k.put(h.inputs[n], v)
    out(h.outputs[0]); return m
MAKE = dict(skin=skin, coat=hair, skin_wet=lambda: skin(True), coat_wet=lambda: hair("hd_hair_wet", wet=True), sleeve_wet=sleeve, nails=nail, cord=cord, tails=lambda: cord("hd_tails"), beads=bead, ring=bone, fuzz=fuzz); _made = {}
def get(kind):
    m = _made.get(kind)
    try: ok = m is not None and m.name in bpy.data.materials
    except ReferenceError: ok = False
    if not ok: _made[kind] = m = MAKE[kind]()
    return m
