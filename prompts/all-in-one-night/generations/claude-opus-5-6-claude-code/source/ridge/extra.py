"""lamps that belong to the ridge, breath of the animals and of the man, snow lying on things, sack cloth"""
from santa import *; import santa
def soft(c, name, loc, to, size, watt, col):
    o = lamp(name, c, loc, 0, col, kind="AREA"); o.data.shape = "DISK"; o.data.size = size; o.rotation_euler = (Vector(loc) - Vector(to)).to_track_quat("Z", "Y").to_euler(); o.visible_camera = False; o.visible_glossy = False; key(o.data, "energy", [(42.0, 0.0), (45.0, watt)]); return o
def lamps(c):
    """the lit tree stands 150 m in front of him: warm light comes round his edges and through his breath; behind him only the night: a cold moon from the upper left and the pale snow"""
    d = bpy.data.lights.new("ridge tree rim", "SPOT"); d.color = (1.0, .72, .45); d.spot_size = math.radians(17); d.spot_blend = .55; d.shadow_soft_size = 3.6; o = bpy.data.objects.new("ridge tree rim", d); c.objects.link(o); o.location = (.4, -104, 35.0); o.rotation_euler = (Vector(o.location) - Vector((.0, -143, 33.7))).to_track_quat("Z", "Y").to_euler(); o.visible_camera = False; o.visible_glossy = False; key(d, "energy", [(42.0, 0.0), (45.0, 165000.0)])
    soft(c, "ridge gold right", (1.45, -147.35, 36.05), (-.35, -148.60, 35.20), .7, 74.0, (1.0, .70, .40)).data.spread = math.radians(62)
    soft(c, "ridge gold left", (-2.45, -147.25, 36.10), (-.45, -148.60, 35.20), .7, 58.0, (1.0, .72, .43)).data.spread = math.radians(62)
    soft(c, "ridge night", (-4.9, -150.5, 37.4), (-.4, -149.2, 34.8), 1.1, 44.0, (.62, .74, 1.0))          # moonlit sky, low from the left, so that it draws the folds of his back
    soft(c, "ridge snow light", (1.2, -153.8, 33.7), (-.4, -149.2, 34.8), 2.4, 11.0, (.86, .90, 1.0))       # what the snow gives back from below
    soft(c, "ridge moon on the board", (-3.9, -152.0, 35.0), (-.35, -149.9, 34.0), .6, 15.0, (.64, .77, 1.0)).data.spread = math.radians(44)
def smoke_material(name, k):
    n = N(name); a = n("Attribute", dict(attribute_name="density")).outputs["Fac"]; q = n("OutputMaterial"); n.put(q, "Volume", n("VolumeScatter", None, Color=(.76, .87, 1.0), Density=n.math("MULTIPLY", a, k), Anisotropy=.42)); return n.m
def smoke(c, name, mat, later=0):
    """the density files of breathsim.py, one per picture; later: pictures by which this copy runs behind. file number = picture - frame_start + 1 + frame_offset"""
    v = bpy.data.volumes.new(name); v.filepath = HERE + "smoke/b_2700.vdb"; v.is_sequence = True; v.frame_start = 2700 + later; v.frame_duration = 336; v.frame_offset = 2699; v.sequence_mode = "CLIP"; o = bpy.data.objects.new(name, v); c.objects.link(o); o.visible_shadow = False; v.materials.append(mat); return o
MOUTH = Vector((.012, .372, .835))
def breath_cloud(c, deers, k=float(os.environ.get("K", ".030"))):
    """his three breaths and, a little earlier or later, those of three animals"""
    o = smoke(c, "breath of the figure", smoke_material("breath smoke", k)); o.location = HIP; m = smoke_material("deer smoke", k * .8)
    for i, later, sc, yaw in ((7, 68, .95, -.35), (5, 38, .85, -.10), (4, 9, .80, .15)):
        d = deers[i]; o = smoke(c, f"steam {i}", m, later); o.rotation_euler = (0, 0, yaw); o.scale = (sc, sc, sc); p = d["e"].matrix_world @ Vector(np.mean(d["bit"], 0) + np.array([0, .16, -.05])); o.location = p - o.rotation_euler.to_matrix() @ (MOUTH * sc)
def bells(deers):
    """every bell hangs on its ring and swings a little, each in its own time; more when its animal turns the head"""
    g = np.random.default_rng(5); t = np.arange(43.0, 51.6, .1); k = 0
    me = next(o for o in bpy.data.objects if " bell" in o.name).data; V = np.array([v.co for v in me.vertices]) - (0, 0, .029); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    for i, d in enumerate(deers):
        for o in [q for q in d["e"].children if " bell" in q.name]:
            R0 = o.rotation_euler.copy(); o.location = Vector(o.location) + R0.to_matrix() @ Vector((0, 0, .029)); w, p = g.uniform(8.5, 11.0), g.uniform(0, 6); am = .045 + .05 * np.sin(t * g.uniform(.7, 1.3) + g.uniform(0, 6)) ** 2 + (.16 * np.exp(-((t - 48.6) / .8) ** 2) if i == 7 else 0); am = am * (1 - .75 * ss(49.0, 50.0, t))
            for ax, f_ in ((0, 1.0), (1, .6)):
                o.keyframe_insert("rotation_euler", index=ax, frame=int(t[0] * 60)); fc = [q for q in fcurves(o) if q.array_index == ax][0]; fc.keyframe_points.add(len(t) - 1); co = np.empty(len(t) * 2, np.float32); co[0::2] = np.round(t * 60); co[1::2] = R0[ax] + f_ * am * np.sin(w * t + p + ax * 1.1); fc.keyframe_points.foreach_set("co", co); fc.update()
            k += 1
    print("bells that swing", k)
def post_bells(c, se, M):
    """two small bells on a strap at each corner post of the sleigh"""
    me = next(o for o in bpy.data.objects if " bell" in o.name).data; t = np.arange(43.0, 51.6, .1); g = np.random.default_rng(8)
    for s in (-1, 1):
        lean = lambda z: -.10 * (z - .8); zz = 1.555; ct = np.array([s * .672, -.80 + lean(zz), zz]); R_, _ = ring3(ct, (0, .10, 1), .027, .027, 40); V, F = torus(R_, .0055, 8); o = quads(f"post strap {s}", V, F, c, M["leather"]); o.parent = se
        for j, (dx, dy, ln) in enumerate(((s * .070, -.046, .050), (s * .004, -.088, .098))):
            piv = ct + (dx, dy, -.002); u_ = np.array([dx, dy, 0]) / math.hypot(dx, dy); V, F = tb_(np.array([ct + u_ * .026, ct + u_ * .045 + (0, 0, .010), ct + (dx, dy, .008), piv]), .0030); quads(f"post hook {s} {j}", V, F, c, bpy.data.materials["sleigh iron"]).parent = se; e = bpy.data.objects.new(f"post swing {s} {j}", None); c.objects.link(e); e.parent = se; e.location = piv; e.rotation_euler = (math.radians(6), 0, 0); V, F = tb_(np.array([(0, 0, .004), (0, -.002, -ln * .5), (0, 0, -ln)]), .0028); q = quads(f"post thong {s} {j}", V, F, c, M["leather"]); q.parent = e; b = bpy.data.objects.new(f"post bell {s} {j}", me); c.objects.link(b); b.parent = e; b.location = (0, 0, -ln + .004); b.scale = (1.35,) * 3; b.rotation_euler = (0, 0, g.uniform(0, 3)); w, p = math.sqrt(9.81 / (ln + .03)) * .8, g.uniform(0, 6); am = .060 * np.exp(-np.clip(t - 47.0, 0, 9) / 2.2) + .014
            for ax, f_ in ((0, .6), (1, 1.0)):
                r0 = e.rotation_euler[ax]; e.keyframe_insert("rotation_euler", index=ax, frame=int(t[0] * 60)); fc = [q_ for q_ in fcurves(e) if q_.array_index == ax][0]; fc.keyframe_points.add(len(t) - 1); co = np.empty(len(t) * 2, np.float32); co[0::2] = np.round(t * 60); co[1::2] = r0 + f_ * am * np.sin(w * t + p + ax * .9); fc.keyframe_points.foreach_set("co", co); fc.update()
def tb_(P, r): from sleigh import tb; return tb(P, r, 8)
def steam_material():
    n = N("breath"); tc = n("TexCoord"); ob = tc.outputs["Object"]; oi = n("ObjectInfo"); fade = oi.outputs["Color"]; f = n("SeparateColor", None, Color=fade); uv = n("VectorMath", dict(operation="LENGTH"), i0=ob).outputs["Value"]
    off = n("VectorMath", dict(operation="SCALE"), i0=(1.0, 2.0, 3.0), Scale=n.math("MULTIPLY", oi.outputs["Random"], 40.0)); p = n("VectorMath", dict(operation="ADD"), i0=ob, i1=off); mv = n("CombineXYZ", None, X=0.0, Y=0.0, Z=n.math("MULTIPLY", f.outputs[1], 1.0)); no = n("TexNoise", dict(noise_dimensions="4D"), Vector=n("VectorMath", dict(operation="SUBTRACT"), i0=p, i1=mv), Scale=.85, Detail=3, Roughness=.5, Distortion=.8, W=n.math("MULTIPLY", f.outputs[1], .55)).outputs[0]
    fall = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=uv, From_Min=1.0, From_Max=.10).outputs[0]; d = n.math("MULTIPLY", n.math("MULTIPLY", n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=n.math("ADD", no, n.math("MULTIPLY", fall, .22)), From_Min=.44, From_Max=1.02).outputs[0], fall), f.outputs[0], True)
    sh = n("AddShader", None, i0=n("BsdfTranslucent", None, Color=(.24, .31, .50)), i1=n("BsdfDiffuse", None, Color=(.22, .28, .42))); return n.out(n("MixShader", None, Fac=n.math("MULTIPLY", d, .50), i1=n("BsdfTransparent"), i2=sh))
def puffs(c, mat, name, mouth, direction, times, size=.34, strength=.32, yaw=None):
    """three crossed soft cards per breath, drifting forward and up, thinning out"""
    me = bpy.data.meshes.get("breath card")
    if me is None: X = np.linspace(-1, 1, 2); o = quads("breath card", [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [[0, 1, 2, 3]], c, mat); me = o.data; me.name = "breath card"; bpy.data.objects.remove(o)
    g = np.random.default_rng(abs(hash(name)) % 9999 if False else sum(map(ord, name))); direction = np.array(direction, float); direction /= np.linalg.norm(direction)
    for i, t in enumerate(times):
        for j in range(2):
            o = bpy.data.objects.new(f"breath {name} {i} {j}", me); c.objects.link(o); d0 = t + j * .13; p = np.array(mouth(d0)); o.visible_shadow = False; T_ = np.array([0, .18, .5, 1.0, 1.7, 2.6]); dist = np.array([0, .13, .25, .37, .49, .60]) * (1 + .15 * j); rise = np.array([0, .01, .05, .14, .28, .46]); sc = np.array([.14, .42, .74, 1.05, 1.35, 1.6]) * size; al = np.array([0, .85, .55, .27, .09, 0]) * strength * 1.35; wob = g.normal(0, .03, 3); ry = g.uniform(-.7, .7)
            for k, u in enumerate(T_):
                f = (d0 + u) * 60; o.location = p + direction * dist[k] + np.array([0, 0, rise[k]]) + wob * u; o.scale = (sc[k] * (1.25 + .12 * j), sc[k], sc[k] * (.72 + .10 * k * .5)); o.rotation_euler = (g.uniform(-.0, .0), ry + .25 * u * (1 if j % 2 else -1), .25 * (j - 1)); o.color = (al[k], u, 0, 1)
                for q in ("location", "scale", "rotation_euler", "color"): o.keyframe_insert(q, frame=f)
            for v, q in ((True, 0), (False, d0 * 60 - 1), (True, (d0 + T_[-1]) * 60 + 1)): o.hide_render = v; o.keyframe_insert("hide_render", frame=math.floor(q))      # switched off outside its own breath: a pile of invisible cards uses up the transparent bounces and turns black
def breath(c, deers):
    m = steam_material()
    for i, d in enumerate(deers):
        if i in (4, 5, 7): continue
        T = d["T"]; first = 44.2 - d["ph"] % T + T * .55; ts = [first + k * T for k in range(5) if 43.5 < first + k * T < 55.8]; mw = d["e"].matrix_world; base = np.array(mw @ Vector(np.mean(d["bit"], 0) + np.array([0, .16, -.05]))); f = np.array(mw.to_3x3() @ Vector((0, 1, -.12))); puffs(c, m, f"deer {i}", lambda t, b=base: b, f, ts, .40, .34)
def clumps(name, P, R, c, mat, vox=.0022, k=.006, parent=None):
    """little heaps of snow: many soft balls melted together"""
    P = np.asarray(P, float); v = Vol(P.min(0) - .03, P.max(0) + .03, vox, .012)
    for p, r in zip(P, R): v.cap(p, p + 1e-6, r, None, k, (1.15, 1.0, .72))
    V, F = v.mesh(); n = normals(V, F); V = V + n * (.0009 * np.sin(V[:, 0] * 900 + 3 * np.sin(V[:, 1] * 700)) * np.sin(V[:, 2] * 800 + 2 * np.sin(V[:, 0] * 500)))[:, None]; o = quads(name, V, F, c, mat); o.parent = parent; return o
def clump_material():
    n = N("lying snow"); p = n("TexCoord").outputs["Object"]; b = n("Bump", None, Height=n("TexNoise", None, Vector=p, Scale=900, Detail=3).outputs[0], Strength=.5, Distance=.0012)
    return n.out(n("BsdfPrincipled", None, Base_Color=(.82, .87, .93), Roughness=.5, Subsurface_Weight=.35, Subsurface_Radius=(.012, .013, .015), Subsurface_Scale=.4, Specular_IOR_Level=.4, Normal=b.outputs[0]))
def patches(g, n, freq, thr, Pfn):
    """random points that gather in patches"""
    P = Pfn(n); ph = g.uniform(0, 6, 6); f = np.sin(P[:, 0] * freq + ph[0] + 2 * np.sin(P[:, 1] * freq * .8 + ph[1])) * np.sin(P[:, 1] * freq * 1.1 + ph[2] + 2 * np.sin(P[:, 0] * freq * .7 + ph[3])) + .5 * np.sin((P[:, 0] + P[:, 1]) * freq * 2.1 + ph[4]); return P[f > thr]
def lying(c, fig, se):
    m = clump_material(); g = np.random.default_rng(77)
    def on_ring(cen, nrm, rx, ry, tube_r, spread):
        def f(n): R_, a = ring3(cen, nrm, rx, ry, 720); i = g.integers(0, 720, n); O = R_[i] - np.array(cen); O /= np.linalg.norm(O, axis=1)[:, None]; u = np.array(nrm, float) / np.linalg.norm(nrm); b = g.uniform(-spread, spread, n); return R_[i] + tube_r * (np.sin(b)[:, None] * O + np.cos(b)[:, None] * u)
        return f
    from sleigh import dash_profile, W; D_ = dash_profile(); i0 = int(np.argmax(D_[:, 1])); k = float(ss(20, 69, i0))
    def top(n): x = g.uniform(-1, 1, n); j = np.clip(i0 + g.normal(0, 3.2, n), i0 - 9, i0 + 8); y = np.interp(j, np.arange(80), D_[:, 0]); z = np.interp(j, np.arange(80), D_[:, 1]); return np.stack([x * W * .985, y, z + .07 * k * (1 - x * x) + .008 + .016 * g.random(n)], 1)
    P = patches(g, 9000, 3.1, -.35, top); near = np.array([(np.linalg.norm(P[k:k + 1] - P, axis=1) < .045).sum() for k in range(len(P))]); k_ = (near > 26) & (np.abs(np.abs(P[:, 0]) - .15) > .088); P = P[k_]; near = near[k_]
    clumps("snow on the front", P, g.uniform(.006, .012, len(P)) + .010 * ss(26, 110, near), c, m, .0050, .020, se)
def burlap():
    n = N("sack cloth"); ob = n("TexCoord").outputs["Object"]; a = n("TexWave", dict(wave_type="BANDS", bands_direction="X"), Vector=ob, Scale=95.0, Distortion=1.2, Detail=2, Detail_Scale=3.0).outputs[0]; b = n("TexWave", dict(wave_type="BANDS", bands_direction="Z"), Vector=ob, Scale=95.0, Distortion=1.2, Detail=2, Detail_Scale=3.0).outputs[0]; big = n("TexNoise", None, Vector=ob, Scale=6, Detail=8, Roughness=.65).outputs[0]
    h = n.math("ADD", a, b); up = n("SeparateXYZ", None, Vector=n("NewGeometry").outputs["Normal"]).outputs[2]; fr = n("TexNoise", None, Vector=ob, Scale=55, Detail=8, Roughness=.72).outputs[0]; d = n.math("MULTIPLY", n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=n.math("ADD", n.math("MULTIPLY", up, .6), n.math("MULTIPLY", fr, .7)), From_Min=.80, From_Max=1.0).outputs[0], .8)
    base = n("MixRGB", dict(blend_type="MULTIPLY"), Fac=.6, Color1=n.ramp(big, [(.3, (.13, .075, .036)), (.7, (.27, .175, .092))]), Color2=n.ramp(n.math("MULTIPLY", h, .5), [(.15, (.35, .33, .30)), (.7, (1.2, 1.2, 1.2))])); return n.out(n("BsdfPrincipled", None, Base_Color=n("MixRGB", None, Fac=d, Color1=base, Color2=(.78, .83, .9)), Roughness=.95, Specular_IOR_Level=.1, Normal=n("Bump", None, Height=h, Strength=.6, Distance=.0015).outputs[0]))
def make(c, deers, se, fig, M):
    import carve; lamps(c); breath(c, deers); breath_cloud(c, deers); bells(deers); post_bells(c, se, M); lying(c, fig, se); carve.make(c, se, M)
