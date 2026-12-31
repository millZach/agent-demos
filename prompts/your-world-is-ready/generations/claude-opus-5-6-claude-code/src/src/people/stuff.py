"""Materials, and how a stored person becomes a mesh in the scene."""
import bpy
import numpy as np

from people import person

_mats = {}


class N:
    """few words for shader nodes"""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.t.nodes.new("ShaderNodeOutputMaterial")

    def n(self, kind, _p=None, **k):
        x = self.t.nodes.new("ShaderNode" + kind)
        for a, b in (_p or {}).items():
            setattr(x, a, b)
        for a, b in k.items():
            s = x.inputs[int(a[1:])] if a[0] == "i" and a[1:].isdigit() else x.inputs[a.replace("_", " ")]
            if hasattr(b, "is_output") or isinstance(b, bpy.types.NodeSocket):
                self.t.links.new(b, s)
            else:
                s.default_value = b
        return x

    def attr(self, name):
        return self.n("Attribute", dict(attribute_name=name))

    def math(self, op, a, b=0.0, c=None, clamp=False):
        k = dict(i0=a, i1=b)
        if c is not None:
            k["i2"] = c
        return self.n("Math", dict(operation=op, use_clamp=clamp), **k).outputs[0]

    def noise(self, vec, scale, detail=3, rough=.55):
        return self.n("TexNoise", None, Vector=vec, Scale=scale, Detail=detail, Roughness=rough).outputs[0]

    def ramp(self, x, a, b, lo=0.0, hi=1.0):
        return self.n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=x, From_Min=a, From_Max=b, To_Min=lo, To_Max=hi).outputs[0]

    def mixc(self, f, a, b, mode="MIX"):
        x = self.t.nodes.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", mode
        for s, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, x.inputs[s])
            else:
                x.inputs[s].default_value = v
        return x.outputs[2]

    def done(self, sh):
        self.t.links.new(sh, self.out.inputs[0])
        return self.m


FRONTS = ("wool", "canvas", "leather", "nylon", "rain")


def mat(kind):
    """cloth and things: colour comes from the point attribute col, place in the rest pose from rest"""
    if kind in _mats:
        try:
            _mats[kind].name
            return _mats[kind]
        except ReferenceError:
            _mats.clear()
    if "_" in kind:                                                   # of the second crowd: the file it comes from makes it
        import importlib
        m = importlib.import_module("crowd2." + kind.split("_")[0]).MATS[kind]()
        _mats[kind] = m
        return m
    g = N("P_" + kind)
    c = g.attr("col")
    col, alpha = c.outputs["Color"], c.outputs["Alpha"]
    rest = g.attr("rest").outputs["Vector"]
    uv = g.attr("uv2").outputs["Vector"]
    geo = g.n("NewGeometry")
    nz = g.n("SeparateXYZ", None, Vector=geo.outputs["Normal"]).outputs[2]
    zz = g.n("SeparateXYZ", None, Vector=rest).outputs[2]
    cloth = kind in ("wool", "knit", "cotton", "denim", "canvas", "nylon", "rain", "tights", "hivis", "leather", "shoe", "canopy")
    big = g.noise(rest, 7, 4)
    fine = g.noise(rest, 160, 2)
    wet = None
    if cloth:                                                         # rain has fallen on everything that looks up; hems are splashed
        drops = g.noise(rest, 75, 3, .7)
        w1 = g.math("MULTIPLY", g.ramp(nz, .25, .80), g.ramp(g.math("ADD", big, g.math("MULTIPLY", drops, .5)), .55, .92), clamp=True)
        w2 = g.math("MULTIPLY", g.ramp(zz, .32, .04), g.ramp(big, .30, .62), clamp=True)
        wet = g.math("MAXIMUM", w1, g.math("MULTIPLY", w2, .8), clamp=True)
        col = g.mixc(g.math("MULTIPLY", wet, .55 if kind != "canopy" else .18), col, (.0, .0, .0, 1))
        col = g.mixc(.35, col, g.mixc(1, col, g.n("ValToRGB", None, Fac=big).outputs[0], "MULTIPLY"))
    if kind in FRONTS:                                                # the open collar with shirt and lapels, the closing edge, buttons: drawn from the place on the rest pose, so the lines are sharp
        o3 = lambda n: g.n("Attribute", dict(attribute_type="OBJECT", attribute_name=n))
        lap, on, z0 = o3("lap").outputs["Color"], o3("lapon").outputs["Fac"], o3("lapz").outputs["Fac"]
        sx = g.n("SeparateXYZ", None, Vector=rest).outputs[0]
        ax = g.math("ABSOLUTE", sx)
        fr = g.math("GREATER_THAN", alpha, .5)
        w = g.math("MULTIPLY", g.math("SUBTRACT", zz, z0), .42)              # half width of the V at this height
        e = g.math("SUBTRACT", w, ax)
        V_ = g.math("MULTIPLY", g.ramp(e, -.0012, .0012), g.math("MULTIPLY", fr, on))
        lw = g.math("MULTIPLY", g.ramp(g.math("SUBTRACT", zz, z0), .0, .10), .048)      # lapel: widest above
        lo = g.math("ADD", e, lw)
        L_ = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(lo, -.001, .001), g.math("SUBTRACT", 1.0, V_)), g.math("MULTIPLY", g.math("MULTIPLY", fr, on), g.ramp(lw, .004, .012)))
        edge = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", lo), .0050, .0018), g.math("MULTIPLY", fr, on)), g.ramp(lw, .004, .012))
        low = g.ramp(g.math("SUBTRACT", z0, zz), -.004, .004)
        clo = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", sx, .020)), .0046, .0016), fr), low)
        saw = g.math("SUBTRACT", g.math("FRACT", g.math("DIVIDE", g.math("SUBTRACT", z0, zz), .105)), .5)
        bd = g.n("CombineXYZ", None, X=g.math("SUBTRACT", sx, -.004), Y=g.math("MULTIPLY", saw, .105))
        btn = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(g.n("VectorMath", dict(operation="LENGTH"), i0=bd.outputs[0]).outputs[1], .0125, .0095), g.math("MULTIPLY", fr, on)), low)
        col = g.mixc(g.math("MULTIPLY", L_, .35), col, g.mixc(1, col, (1.7, 1.7, 1.7, 1), "MULTIPLY"))
        col = g.mixc(g.math("MULTIPLY", g.math("MAXIMUM", edge, clo), .72), col, (.0, .0, .0, 1))
        col = g.mixc(g.math("MULTIPLY", btn, .8), col, (.006, .005, .005, 1))
        shirt = g.mixc(g.math("MULTIPLY", g.ramp(e, .016, .0), .75), lap, (.0, .0, .0, 1))      # the coat shades what is under it
        col = g.mixc(V_, col, shirt)
    b = dict(wool=(.92, .30, 0), knit=(.95, .20, 0), cotton=(.88, .10, 0), denim=(.82, .10, 0), canvas=(.62, .05, 0), nylon=(.36, 0, .0), rain=(.24, 0, .35), tights=(.55, .15, 0), hivis=(.55, 0, 0), leather=(.36, 0, .0), shoe=(.55, 0, 0),
             canopy=(.56, 0, .0), rubber=(.45, 0, 0), plastic=(.32, 0, 0), metal=(.28, 0, 0), wood=(.42, 0, .3), paper=(.62, 0, 0), bread=(.45, 0, .2), fur=(.9, .4, 0)).get(kind, (.5, 0, 0))
    rough = b[0]
    if wet is not None:
        rough = g.math("SUBTRACT", g.math("ADD", b[0], g.math("MULTIPLY", g.math("SUBTRACT", fine, .5), .16)), g.math("MULTIPLY", wet, .14 if kind in ("wool", "knit") else .24 if b[0] > .5 else .14), clamp=True)
    bump = fold = None
    fd = dict(wool=.0050, cotton=.0062, canvas=.0052, denim=.0058, hivis=.0050, knit=.0035, leather=.0042, nylon=.0028, rain=.0045).get(kind, 0)
    fk = {}
    if fd:                                                            # folds: long and mostly upright on coats, in all directions on the legs
        mp = g.n("VectorMath", dict(operation="MULTIPLY"), i0=rest, i1=(9.5, 9.5, 4.2)).outputs[0]
        nf = g.n("TexNoise", None, Vector=mp, Scale=1.0, Detail=2.0, Roughness=.42, Distortion=.45).outputs[0]
        rid = g.math("SUBTRACT", 1.0, g.math("ABSOLUTE", g.math("SUBTRACT", g.math("MULTIPLY", nf, 5.0), 2.5)), clamp=True)
        fold = g.n("Bump", None, Strength=1, Distance=fd, Height=g.math("ADD", g.math("POWER", rid, 1.4), g.math("MULTIPLY", nf, 1.3)))
        fk = dict(Normal=fold.outputs[0])
        bump = fold
    if kind in ("wool", "cotton", "canvas", "denim", "hivis", "tights"):
        s, d = dict(wool=(420, .0006), cotton=(700, .0002), canvas=(600, .0002), denim=(800, .0003), hivis=(500, .0002), tights=(900, .0001))[kind]
        bump = g.n("Bump", None, Strength=.8, Distance=d, Height=g.noise(rest, s, 2), **fk)
    if kind == "knit":
        u = g.n("SeparateXYZ", None, Vector=uv)
        a = g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", u.outputs[0], 560)))
        r = g.math("ABSOLUTE", g.math("SINE", g.math("ADD", g.math("MULTIPLY", u.outputs[1], 640), g.math("MULTIPLY", a, 1.2))))
        h = g.math("ADD", a, g.math("MULTIPLY", r, .5))
        bump = g.n("Bump", None, Strength=1, Distance=.0022, Height=h, **fk)
        col = g.mixc(.5, col, g.mixc(1, col, g.n("ValToRGB", None, Fac=g.math("MULTIPLY", h, .75)).outputs[0], "MULTIPLY"))
    if kind in ("nylon", "rain", "leather", "canopy"):
        k = dict(nylon=(48, .0035), rain=(30, .0030), leather=(60, .0014), canopy=(60, .0010))[kind]
        n1 = g.n("TexNoise", None, Vector=rest, Scale=k[0], Detail=4, Distortion=1.1).outputs[0]
        bump = g.n("Bump", None, Strength=.8, Distance=k[1], Height=n1, **fk)
        dr = g.n("TexVoronoi", None, Vector=rest, Scale=130).outputs[0]                     # drops that stand on it
        dh = g.math("MULTIPLY", g.ramp(dr, .32, .05), g.ramp(g.noise(rest, 40, 2), .48, .62))
        bump = g.n("Bump", None, Strength=1, Distance=.0016 if kind != "leather" else .0008, Height=dh, Normal=bump.outputs[0])
    if kind == "denim":
        col = g.mixc(g.math("MULTIPLY", g.ramp(g.noise(rest, 16, 5), .45, .75), .22), col, (.16, .19, .24, 1))
    if kind == "screen":
        e = g.n("Emission", None, Color=col, Strength=1.0)
        n1 = g.n("TexBrick", dict(offset=.3), Vector=uv, Color1=(.9, .9, .9, 1), Color2=(.25, .3, .4, 1), Mortar=(.02, .02, .03, 1), Scale=1.6, Row_Height=.32, Brick_Width=.9)
        g.t.links.new(g.mixc(.8, col, g.mixc(1, col, n1.outputs[0], "MULTIPLY")), e.inputs[0])
        e.inputs[1].default_value = 1.6
        m = g.done(e.outputs[0])
        m.cycles.emission_sampling = "NONE"
        _mats[kind] = m
        return m
    if kind == "clear":                                              # clear umbrella: thin wet foil
        gl = g.n("BsdfGlossy", None, Color=(1, 1, 1, 1), Roughness=.06)
        tr = g.n("BsdfTransparent", None, Color=(.90, .93, .95, 1))
        lw = g.n("LayerWeight", None, Blend=.32)
        dr = g.n("TexVoronoi", None, Vector=rest, Scale=95).outputs[0]
        dh = g.math("MULTIPLY", g.ramp(dr, .36, .05), g.ramp(g.noise(rest, 30, 2), .42, .58))
        bu = g.n("Bump", None, Strength=1, Distance=.002, Height=dh)
        g.t.links.new(bu.outputs[0], gl.inputs["Normal"])
        f = g.math("ADD", g.math("MULTIPLY", lw.outputs[0], .55), g.math("MULTIPLY", dh, .25), clamp=True)
        m = g.done(g.n("MixShader", None, Fac=f, i1=tr.outputs[0], i2=gl.outputs[0]).outputs[0])
        _mats[kind] = m
        return m
    p = g.n("BsdfPrincipled", None, Base_Color=col, Roughness=rough, IOR=1.5)
    if bump:
        g.t.links.new(bump.outputs[0], p.inputs["Normal"])
    if b[1]:
        p.inputs["Sheen Weight"].default_value = b[1]
        p.inputs["Sheen Roughness"].default_value = .45
    if b[2]:
        p.inputs["Coat Weight"].default_value = b[2]
        p.inputs["Coat Roughness"].default_value = .12
    sh = p.outputs[0]
    if kind == "metal":
        p.inputs["Metallic"].default_value = 1
    if kind in ("skin",):
        eye = g.math("GREATER_THAN", alpha, .9)
        p.inputs["Subsurface Weight"].default_value = .65
        p.inputs["Subsurface Radius"].default_value = (.0036, .0013, .0006)
        p.inputs["Subsurface Scale"].default_value = 1.0
        r = g.math("ADD", .44, g.math("MULTIPLY", g.math("SUBTRACT", g.noise(rest, 260, 3), .5), .25))
        r = g.math("SUBTRACT", r, g.math("MULTIPLY", eye, .36), clamp=True)
        g.t.links.new(r, p.inputs["Roughness"])
        blot = g.noise(rest, 28, 4)
        g.t.links.new(g.mixc(.16, col, g.mixc(1, col, g.n("ValToRGB", None, Fac=blot).outputs[0], "MULTIPLY")), p.inputs["Base Color"])
        bu = g.n("Bump", None, Strength=.5, Distance=.0004, Height=g.noise(rest, 900, 3))
        g.t.links.new(bu.outputs[0], p.inputs["Normal"])
    if kind == "hair":                                               # the mass under the strands
        u = g.n("SeparateXYZ", None, Vector=uv)
        v2 = g.n("CombineXYZ", None, X=g.math("MULTIPLY", u.outputs[0], 1100), Y=g.math("MULTIPLY", u.outputs[1], 26))
        st = g.n("TexNoise", None, Vector=v2.outputs[0], Scale=1.0, Detail=3, Distortion=.6).outputs[0]
        g.t.links.new(g.mixc(.75, col, g.mixc(1, col, g.n("ValToRGB", None, Fac=st).outputs[0], "MULTIPLY")), p.inputs["Base Color"])
        g.t.links.new(g.n("Bump", None, Strength=1, Distance=.0022, Height=st).outputs[0], p.inputs["Normal"])
        p.inputs["Roughness"].default_value = .42
        p.inputs["Specular IOR Level"].default_value = .5
    if kind == "canopy":                                             # light comes through a little
        tl = g.n("BsdfTranslucent", None, Color=col)
        sh = g.n("MixShader", None, Fac=.22, i1=sh, i2=tl.outputs[0]).outputs[0]
    m = g.done(sh)
    _mats[kind] = m
    return m


def mesh(name, V, Q, mats, mi, attrs, uv=None):
    me = bpy.data.meshes.new(name)
    Q = np.asarray(Q, "i4")
    tri = Q[:, 2] == Q[:, 3]
    n = len(Q)
    tot = np.where(tri, 3, 4).astype("i4")
    start = np.concatenate([[0], np.cumsum(tot)[:-1]]).astype("i4")
    li = np.ones(Q.shape, bool)
    li[tri, 3] = False
    loops = Q[li]
    me.vertices.add(len(V)); me.loops.add(len(loops)); me.polygons.add(n)
    me.vertices.foreach_set("co", np.asarray(V, "f4").ravel())
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.foreach_set("loop_start", start)
    me.polygons.foreach_set("loop_total", tot)
    me.polygons.foreach_set("material_index", np.asarray(mi, "i4"))
    me.polygons.foreach_set("use_smooth", np.ones(n, bool))
    for m in mats:
        me.materials.append(m)
    for k, (kind, a) in attrs.items():
        at = me.attributes.new(k, kind, "POINT")
        at.data.foreach_set("color" if kind == "FLOAT_COLOR" else "vector", np.asarray(a, "f4").ravel())
    if uv is not None:                                                # uv per corner (n, 4, 2)
        l = me.uv_layers.new(name="UV")
        l.data.foreach_set("uv", np.asarray(uv, "f4")[li].ravel())
    me.update()
    return me


def velocity(me, v):
    """metres a second of every point, in the object's own axes: Cycles draws the motion blur from it (render.use_motion_blur)"""
    a = me.attributes.new("velocity", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", np.asarray(v, "f4").ravel())


def keys(o, before, after):
    """place and turn of an object one frame before and after now, for motion blur: ((x, y, z), (rx, ry, rz)) each"""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    f = bpy.context.scene.frame_current
    for k, (loc, rot) in ((f - 1, before), (f + 1, after)):
        if loc is not None:
            o.location = loc
            o.keyframe_insert("location", frame=k)
        if rot is not None:
            o.rotation_euler = rot
            o.keyframe_insert("rotation_euler", frame=k)
    for i, n in ((0, "location"), (1, "rotation_euler")):
        if before[i] is not None:
            setattr(o, n, [(a + b) / 2 for a, b in zip(before[i], after[i])])


HAIR = [None]                                                            # curves of the person put last, for moving.py


def put(sc, A, f, loc, yaw, seed=0, near=False, scale=1.0, tint=None, mirror=False, skip=(), name=None, lod=0, hairs=False, step=0.0, walk=0.0, without=()):
    """person A at frame f, standing at loc (feet), yaw in degrees counter-clockwise from +Y"""
    i = A[f"i{lod}"] if lod else slice(None)
    V = person.at_frame(A, f, i if lod else None).astype("f4") * scale
    Q, uv = A[f"q{lod}" if lod else "q"], np.concatenate([A["uv"][i], np.zeros((len(V), 1), "f4")], 1)
    mi = A[f"m{lod}" if lod else "mat"]
    if mirror:
        V = V * np.array([-1, 1, 1], "f4")
        Q = np.where((Q[:, 2] == Q[:, 3])[:, None], Q[:, [1, 0, 2, 2]], Q[:, ::-1])
    col = A["col"]
    if tint is not None:
        col = tint(A, col)
    if "Mh" in A and lod < 2:                                         # the inside of the hair lies in the shadow of the strands
        col = col.copy()
        hm = A["pid"] == person.HAIR
        if hm.any():                                                  # light hair: less, or every gap between the locks reads as a dent
            col[hm, :3] *= np.interp(np.median(col[hm, :3].max(1)), [.06, .20], [.42, .75])
    col = col[i]
    nm = [str(x) for x in A["names"]]
    if without:                                                       # legs of somebody who sits in a car
        keep = ~np.isin(A["pid"][i][Q[:, 0]], without)
        Q, mi = Q[keep], mi[keep]
    if skip:
        keep = ~np.isin(mi, [nm.index(s) for s in skip if s in nm])
        Q, mi = Q[keep], mi[keep]
    me = mesh(name or f"P_{A['id']}", V, Q, [mat(k) for k in nm], mi, dict(col=("FLOAT_COLOR", col), rest=("FLOAT_VECTOR", A["rest"][i]), uv2=("FLOAT_VECTOR", uv)))
    if step or walk:                                                  # step = stored frames a second, walk = m/s ahead
        d = 1 / 120
        n_ = A["frames"]
        g = f + step * d
        if not bool(A["loop"]):
            g = min(g, n_ - 1)
        v = (person.at_frame(A, g, i if lod else None).astype("f4") * scale * np.array([-1 if mirror else 1, 1, 1], "f4") - V) / d if step else np.zeros_like(V)
        velocity(me, v + np.array([0, walk, 0], "f4"))
    ob = bpy.data.objects.new(me.name, me)
    if "lap" in A:
        q = [float(v) for v in A["lap"]]
        ob["lap"], ob["lapon"], ob["lapz"] = q[:3], q[3], q[4]
    ob["seed"], ob["wet"] = (seed % 1000) / 1000, .5
    ob.location = loc
    ob.rotation_euler = (0, 0, np.radians(yaw))
    sc.collection.objects.link(ob)
    if hairs and not lod or "Mh" in A and lod < 2:
        try:
            from people import hair
            if "Mh" in A:
                HAIR[:] = [hair.grown(sc, A, f, A["col"] if tint is None else tint(A, A["col"]), ob, scale, mirror, tint, lod)]
            else:
                hair.put(sc, A, V, col, ob, mirror)
        except Exception as e:                                          # the smooth mass is there anyway
            print(f"people: no single hairs on {A['id']}: {type(e).__name__} {e}", flush=True)
    if near:
        s = ob.modifiers.new("S", "SUBSURF")
        s.levels = s.render_levels = 1
    return ob
