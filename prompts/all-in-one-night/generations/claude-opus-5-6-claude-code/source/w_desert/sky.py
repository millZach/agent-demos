"""painted night: stars, milky way, last rows of dunes in haze, caravan. saved as half float picture, laid flat over the back of the globe (x to the right, z up)"""
from land import *
def dome(c, a, ze, path):
    n = N("desert dome"); tc = n("TexCoord").outputs["Object"]; x = n("SeparateXYZ", None, Vector=tc); uv = n("CombineXYZ", None, X=n.math("ADD", n.math("DIVIDE", x.outputs[0], 1.58), .5), Y=n.math("ADD", n.math("DIVIDE", x.outputs[2], 1.58), .5)).outputs[0]
    im = n.image(path, "Linear Rec.709", uv); im.extension = "EXTEND"; tw = n("TexNoise", dict(noise_dimensions="4D"), Vector=tc, Scale=30, Detail=1); t = tw.inputs["W"]
    t.default_value = 0; t.keyframe_insert("default_value", frame=0); t.default_value = 56*2.2/30; t.keyframe_insert("default_value", frame=3360)
    for f in action_curves(n.t): 
        for k in f.keyframe_points: k.interpolation = "LINEAR"
    st = n.ramp(tw.outputs[0], [(.35, .72), (.65, 1.22)]); em = n("Emission", None, Color=im.outputs[0], Strength=n.math("ADD", 1.0, n.math("MULTIPLY", n.math("SUBTRACT", st, 1.0), n.math("MULTIPLY", n.math("SUBTRACT", n("RGBToBW", None, Color=im.outputs[0]).outputs[0], .045), 9.0, True))))
    lp = n("LightPath"); back = n("NewGeometry").outputs["Backfacing"]; inside = n("MixShader", None, Fac=lp.outputs["Is Shadow Ray"], i1=em, i2=n("BsdfTransparent", None, Color=(.17, .27, .54)))
    m = n.out(n("MixShader", None, Fac=back, i1=n("BsdfTransparent"), i2=inside)); o = ball("dome", .788, c, m, 160, 110)
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); a2 = np.append(a, 2*np.pi); z2 = np.append(ze, ze[0]); kill = [f for f in b.faces if f.calc_center_median().z < np.interp(math.atan2(f.calc_center_median().y, f.calc_center_median().x) % (2*math.pi), a2, z2) - .006]
    bmesh.ops.delete(b, geom=kill, context="FACES"); 
    for v in b.verts:
        if v.is_boundary and v.co.z < .4: q = np.interp(math.atan2(v.co.y, v.co.x) % (2*math.pi), a2, z2); r = math.sqrt(.788**2 - q*q)/max(1e-6, math.hypot(v.co.x, v.co.y)); v.co = (v.co.x*r, v.co.y*r, q)
    b.to_mesh(o.data); b.free(); return o
def action_curves(idb):
    ad = idb.animation_data; ac = ad.action if ad else None
    if not ac: return []
    if hasattr(ac, "fcurves"): 
        try: return list(ac.fcurves)
        except Exception: pass
    return [f for l in ac.layers for st in l.strips for b in st.channelbags for f in b.fcurves]
