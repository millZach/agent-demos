"""sky dome, land below, cloud volume"""
from kit import *
MA = lambda M, a, b, c: M("ADD", M("MULTIPLY", a, b), c)
W_ = "/root/work/christmas/w_balloon/"
def sep(n, v): q = n("SeparateXYZ", None, Vector=v); return q.outputs[0], q.outputs[1], q.outputs[2]
def burn(m, socket, lo, hi, rest):
    """a value that follows the burner: 0 before 21.2, roars two seconds, then a third"""
    f = lambda t, v: (t, lo + (hi - lo) * v)
    key(socket, "default_value", [(0, lo), (21.2, lo), f(21.30, .35), f(21.46, .92), f(21.60, 1.0), f(21.78, .90), f(21.95, 1.0), f(22.2, .93), f(22.42, 1.0), f(22.7, .92), f(22.95, 1.0), f(23.18, .95), f(23.42, .55), f(23.9, rest + .06), f(24.6, rest), f(26.0, rest * .93), f(28, rest)])
def sky(c):
    def build(n, d):
        x, y, z = sep(n, d); M = n.math; sun = (.430, .895, .112)
        up = n.ramp(MA(M, z, .5, .5), [(.44, (.20, .085, .12)), (.50, (.62, .215, .17)), (.535, (.46, .17, .20)), (.60, (.155, .098, .215)), (.72, (.036, .050, .150)), (.92, (.009, .017, .062))])
        dt = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=d, i1=sun).outputs["Value"]; dt = M("MAXIMUM", dt, 0.0)
        g1 = M("POWER", dt, 7.0); g2 = M("POWER", dt, 60.0); g3 = M("POWER", dt, 900.0); disc = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=dt, i1=.99905, i2=.9995, i3=0.0, i4=1.0).outputs[0]
        def mix(a, b, f, t="MIX"): q = n("Mix", dict(data_type="RGBA", blend_type=t, clamp_factor=False)); n.put(q, "i0", f); q.inputs[6].default_value = (0, 0, 0, 1); (n.t.links.new(a, q.inputs[6]) if isinstance(a, bpy.types.NodeSocket) else setattr(q.inputs[6], "default_value", (*a, 1))); (n.t.links.new(b, q.inputs[7]) if isinstance(b, bpy.types.NodeSocket) else setattr(q.inputs[7], "default_value", (*b, 1))); return q.outputs[2]
        low = n("MapRange", None, i0=z, i1=.42, i2=.02, i3=.25, i4=1.0).outputs[0]
        col = mix(up, (1.0, .36, .13), M("MULTIPLY", M("MULTIPLY", g1, low), .85), "ADD"); col = mix(col, (1.0, .50, .20), M("MULTIPLY", g2, 1.3), "ADD"); col = mix(col, (1.0, .66, .34), M("MULTIPLY", g3, 2.2), "ADD"); col = mix(col, (1.0, .62, .30), M("MULTIPLY", disc, 14.0), "ADD")
        # high thin clouds, combed by the wind, lit from below
        k = M("DIVIDE", 1.0, M("MAXIMUM", M("ADD", z, .16), .05)); pv = n("CombineXYZ", None, X=M("MULTIPLY", x, k), Y=M("MULTIPLY", y, k), Z=0.0)
        mp = n("Mapping", None, Vector=pv, Rotation=(0, 0, .5), Scale=(.55, 2.6, 1)); c1 = n("TexNoise", None, Vector=mp, Scale=1.5, Detail=9, Roughness=.62, Distortion=.55).outputs[0]
        cir = n.ramp(c1, [(.50, 0.0), (.74, 1.0)]); cir = M("MULTIPLY", cir, n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=z, i1=.04, i2=.20, i3=0.0, i4=1.0).outputs[0]); cir = M("MULTIPLY", cir, n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=z, i1=.85, i2=.45, i3=0.25, i4=1.0).outputs[0])
        cc = mix((.17, .070, .125), (1.15, .36, .20), M("POWER", dt, 2.2)); col = mix(col, cc, M("MULTIPLY", cir, .62))
        # stars, only high up and away from the sun
        vo = n("TexVoronoi", None, Vector=d, Scale=46.0); s1 = n.ramp(vo.outputs["Distance"], [(0.0, 1.0), (.045, 1.0), (.085, 0.0)]); br = M("POWER", n("SeparateColor", None, Color=vo.outputs["Color"]).outputs[0], 5.0)
        hi = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=z, i1=.20, i2=.62, i3=0.0, i4=1.0).outputs[0]; col = mix(col, (.85, .92, 1.0), M("MULTIPLY", M("MULTIPLY", s1, M("MULTIPLY", br, 1.7)), hi), "ADD")
        # far below: land at dusk, seen in perspective on a plane under us
        zi = M("DIVIDE", -1.0, M("MINIMUM", z, -.02)); px = M("MULTIPLY", x, zi); py = M("MULTIPLY", y, zi); pl = n("CombineXYZ", None, X=px, Y=py, Z=0.0)
        t1 = n("TexNoise", None, Vector=pl, Scale=2.3, Detail=10, Roughness=.6).outputs[0]; fld = n("TexVoronoi", dict(feature="F1"), Vector=n("Mapping", None, Vector=pl, Rotation=(0, 0, .4), Scale=(1.0, 1.7, 1)), Scale=13.0); f0 = n("SeparateColor", None, Color=fld.outputs["Color"]).outputs[0]
        land = n.ramp(M("ADD", M("MULTIPLY", t1, .93), M("MULTIPLY", f0, .07)), [(.30, (.0035, .0060, .0130)), (.46, (.0090, .0140, .0260)), (.56, (.0300, .0340, .0560)), (.68, (.0850, .0800, .1100))])
        ry = M("ADD", M("ADD", M("MULTIPLY", M("SINE", M("MULTIPLY", px, 2.9)), .16), M("MULTIPLY", M("SINE", MA(M, px, 7.7, 1.0)), .05)), MA(M, px, .32, .62)); rd = M("ABSOLUTE", M("SUBTRACT", py, ry))
        rw = n("TexNoise", None, Vector=pl, Scale=5.0, Detail=5, Roughness=.6).outputs[0]; rd = M("ABSOLUTE", M("ADD", M("SUBTRACT", py, ry), M("MULTIPLY", M("SUBTRACT", rw, .5), .22))); rd = M("ADD", rd, M("MULTIPLY", M("SUBTRACT", t1, .5), .045)); riv = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=rd, i1=.026, i2=.012, i3=0.0, i4=1.0).outputs[0]; land = mix(land, (.150, .078, .115), riv)
        cl = n("TexNoise", None, Vector=pl, Scale=3.6, Detail=3).outputs[0]; tw = n.ramp(M("ADD", cl, M("MULTIPLY", n("MapRange", None, i0=rd, i1=.30, i2=.03, i3=0.0, i4=.13).outputs[0], 1.0)), [(.55, 0.0), (.68, 1.0)])
        li = n("TexVoronoi", None, Vector=pl, Scale=48.0); lp = n.ramp(li.outputs["Distance"], [(0.0, 1.0), (.10, .8), (.24, 0.0)]); lr = n("SeparateColor", None, Color=li.outputs["Color"]).outputs[1]
        # the tiny city: three quarters round the river, streets, squares and a warm haze over the roofs
        cm = 0.0
        for cx, cy, cr in ((-.64, .32, .22), (.10, .30, .16), (.74, .34, .20), (-.23, .52, .12), (.02, .06, .08)): cd = n("VectorMath", dict(operation="DISTANCE"), i0=pl, i1=(cx, cy, 0)).outputs["Value"]; cm = M("ADD", cm, M("EXPONENT", M("MULTIPLY", M("POWER", M("DIVIDE", cd, cr), 2.0), -1.6)))
        cm = M("MINIMUM", M("MULTIPLY", cm, M("ADD", .35, M("MULTIPLY", cl, 1.3))), 1.0); wp = n("VectorMath", None, i0=pl, i1=n("VectorMath", dict(operation="SCALE"), i0=n("TexNoise", None, Vector=pl, Scale=7.0, Detail=2).outputs[1], Scale=.05).outputs[0]).outputs[0]
        def streets(sc_, w): e = n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=wp, Scale=sc_).outputs[0]; return n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=e, i1=w, i2=w * .25, i3=0.0, i4=1.0).outputs[0]
        land = mix(land, (1.0, .42, .13), M("MULTIPLY", M("MULTIPLY", cm, cm), M("ADD", M("ADD", M("MULTIPLY", streets(21.0, .050), .24), M("MULTIPLY", streets(58.0, .10), .34)), .040)), "ADD")
        l2 = n("TexVoronoi", None, Vector=wp, Scale=104.0); q2 = n.ramp(l2.outputs["Distance"], [(0.0, 1.0), (.16, .7), (.30, 0.0)]); r2 = n("SeparateColor", None, Color=l2.outputs["Color"]); land = mix(land, mix((1.0, .52, .18), (1.0, .86, .66), r2.outputs[0]), M("MULTIPLY", M("MULTIPLY", q2, cm), M("MULTIPLY", M("POWER", r2.outputs[1], 2.5), 6.0)), "ADD")
        far = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=z, i1=-.58, i2=-.10, i3=0.0, i4=1.0).outputs[0]; land = mix(land, (1.0, .50, .17), M("MULTIPLY", M("MULTIPLY", lp, tw), M("MULTIPLY", M("POWER", lr, 1.6), 7.0)), "ADD"); land = mix(land, (.135, .070, .125), M("MULTIPLY", far, .92))
        # the cloud sea goes on to the horizon
        fv = n("CombineXYZ", None, X=M("MULTIPLY", px, 1.0), Y=M("MULTIPLY", py, .55), Z=0.0); fn = n("TexNoise", None, Vector=fv, Scale=1.1, Detail=8, Roughness=.62).outputs[0]; fc = n.ramp(M("ADD", fn, M("MULTIPLY", z, .30)), [(.36, (.045, .034, .085)), (.50, (.130, .062, .115)), (.60, (.42, .165, .150)), (.72, (.80, .36, .22))])
        land = mix(land, fc, n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=z, i1=-.52, i2=-.24, i3=0.0, i4=1.0).outputs[0])
        col = mix(land, col, n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=z, i1=-.10, i2=-.02, i3=0.0, i4=1.0).outputs[0])
        return col, 1.0
    return ball("dome", .788, c, dome_material("balloon sky", build), 160, 100)
def cloud(c, path=W_ + "clouds.vdb"):
    v = bpy.data.volumes.new("cloud sea"); v.filepath = path; o = bpy.data.objects.new("cloud sea", v); c.objects.link(o); v.render.precision = "HALF"
    n = N("cloud sea"); M = n.math; at = lambda s: n("Attribute", dict(attribute_name=s))
    den = at("density").outputs["Fac"]; K = 230.0; k = M("MULTIPLY", den, K); zo = sep(n, n("TexCoord").outputs["Object"])[2]; s = M("MULTIPLY", at("sun").outputs["Fac"], n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=zo, i1=-.50, i2=-.20, i3=.04, i4=1.0).outputs[0])
    sc = n.ramp(s, [(0.0, (0, 0, 0)), (.12, (.022, .005, .014)), (.34, (.19, .040, .050)), (.60, (.74, .215, .085)), (.84, (1.0, .43, .19)), (1.0, (1.0, .66, .36))])
    sc = n("VectorMath", dict(operation="SCALE"), i0=sc, Scale=2.75); g = n("Value"); burn(None, g.outputs[0], .0, 1.65, .33); gl = n("VectorMath", dict(operation="SCALE"), i0=(1.0, .27, .30), Scale=M("MULTIPLY", at("glow").outputs["Fac"], g.outputs[0])); dn_ = n("VectorMath", dict(operation="DISTANCE"), i0=n("VectorMath", dict(operation="MULTIPLY"), i0=n("TexCoord").outputs["Object"], i1=(1, 1, .8)), i1=(-.055, -.135, -.19)).outputs["Value"]; pool = M("EXPONENT", M("MULTIPLY", M("POWER", M("DIVIDE", dn_, .185), 2.0), -1.0)); g3_ = n("VectorMath", dict(operation="SCALE"), i0=(1.0, .37, .15), Scale=M("MULTIPLY", M("MULTIPLY", at("glow").outputs["Fac"], pool), M("MULTIPLY", g.outputs[0], 11.0)))
    co = n("VectorMath", None, i0=n("VectorMath", None, i0=sc.outputs[0], i1=n("VectorMath", dict(operation="SCALE"), i0=at("amb").outputs["Color"], Scale=M("ADD", .56, M("MULTIPLY", n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=zo, i1=-.36, i2=-.52, i3=0.0, i4=1.0).outputs[0], 1.1))).outputs[0]).outputs[0], i1=n("VectorMath", None, i0=gl.outputs[0], i1=g3_.outputs[0]).outputs[0]).outputs[0]
    n.out(None or n("AddShader", None, i0=n("VolumeAbsorption", None, Color=(0, 0, 0), Density=k), i1=n("Emission", None, Color=co, Strength=k)))
    ou = [q for q in n.t.nodes if q.type == "OUTPUT_MATERIAL"][0]; l = ou.inputs["Surface"].links[0]; so = l.from_socket; n.t.links.remove(l); n.t.links.new(so, ou.inputs["Volume"]); v.materials.append(n.m); o.visible_shadow = False
    d = o.driver_add("rotation_euler", 2).driver; d.type = "SCRIPTED"; d.expression = "(frame-1320)*0.00016"; return o
