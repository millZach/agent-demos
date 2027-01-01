"""light30.py: the light of the forest and the room between its trees.  Runs inside scene30.py, after everything is planted.
Measured on photographs of real forests (16 panoramas of Poly Haven and pictures of the Hoh and Quinault rain forests, used for comparison only): a third as much light comes from the sides as from above, sky shows between the trunks,
leaves let about as much light through as they throw back, and the trail is not brighter than the plants.  LIGHT=sun (the sun comes through after the rain) or LIGHT=cloud (bright overcast)"""
def pts_(o):
    me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); ro = np.empty(n * 3, np.float32); me.attributes["rot"].data.foreach_get("vector", ro); sc_ = np.empty(n, np.float32); me.attributes["scl"].data.foreach_get("value", sc_); return co.reshape(-1, 3), ro.reshape(-1, 3), sc_
def setpts(o, co, ro, sc_):
    me = bpy.data.meshes.new(o.name + " kept"); me.vertices.add(len(co)); me.vertices.foreach_set("co", np.asarray(co, np.float32).ravel()); me.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(ro, np.float32).ravel()); me.attributes.new("scl", "FLOAT", "POINT").data.foreach_set("value", np.asarray(sc_, np.float32)); me.update(); o.data = me
def objs(*pre): return [o for o in bpy.data.objects if o.modifiers.get("copies") and o.name.startswith(pre)]
def thin(pre, keep):
    a = b = 0
    for o in objs(*pre): co, ro, s_ = pts_(o); m = keep(co); setpts(o, co[m], ro[m], s_[m]); a += len(m); b += int(m.sum())
    print("light30: of", a, pre, "stay", b, flush=True)
def vnoise(p, L, seed):
    """soft noise 0..1 over the ground with waves of about L metres"""
    r_ = np.random.default_rng(seed); G = r_.random((64, 64)); q = np.asarray(p)[:, :2] / L; i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f); g = lambda a, b: G[(i[:, 0] + a) % 64, (i[:, 1] + b) % 64]; return (g(0, 0) * (1 - f[:, 0]) + g(1, 0) * f[:, 0]) * (1 - f[:, 1]) + (g(0, 1) * (1 - f[:, 0]) + g(1, 1) * f[:, 0]) * f[:, 1]
def poisson(P, pr, g):
    """keeps points in the order of pr (big first) that stay at least g (one value per point) away from each other"""
    c_ = {}; keep = np.zeros(len(P), bool); CE = float(np.max(g))
    for i in np.argsort(-pr):
        p = P[i]; a, b = int(p[0] // CE), int(p[1] // CE); near_ = [j for u in (-1, 0, 1) for v in (-1, 0, 1) for j in c_.get((a + u, b + v), ())]
        if any((P[j, 0] - p[0]) ** 2 + (P[j, 1] - p[1]) ** 2 < max(g[i], g[j]) ** 2 * .9 for j in near_): continue
        keep[i] = True; c_.setdefault((a, b), []).append(i)
    return keep
def wood(near=4.3, far_=5.6, seed=5, spread=.55):
    """room between the trunks as in a real wood: near trees at least about `near` metres apart, those around the modelled piece `far_`, closer in some places and wider in others"""
    F_ = [pts_(o) for o in objs("Far trunks")]; P = np.concatenate([tp[:, :2]] + [x_[0][:, :2] for x_ in F_]); S_z = np.concatenate([ts] + [x_[2] for x_ in F_]); g = np.r_[np.full(len(tp), near), np.full(len(P) - len(tp), far_)] * (1 - spread / 2 + spread * vnoise(P, 14., seed)); r_ = np.random.default_rng(seed); k = poisson(P, S_z * .8 + r_.random(len(P)), g); T_ = {(round(float(a), 2), round(float(b), 2)) for a, b in P[k]}
    thin(("Trunks", "Boughs", "Dead branches", "Far trunks", "Far boughs"), lambda co: np.array([(round(float(a), 2), round(float(b), 2)) in T_ for a, b in co[:, :2]], bool)); print("light30: trees", int(k.sum()), "of", len(P), flush=True)
def honest():
    """every bough throws its shadow"""
    for o in objs("Boughs"): o.visible_shadow = True; o.visible_diffuse = True
def window(L):
    """takes the living branches off single trees that stand between the sun and a place on the way; the trunks stay"""
    n_ = 0
    for o in objs("Boughs", "Slim boughs", "Far boughs"):
        co, ro, s_ = pts_(o); m = np.ones(len(co), bool)
        for a, b in L: m &= ~((np.abs(co[:, 0] - a) < .06) & (np.abs(co[:, 1] - b) < .06))
        if not m.all(): n_ += int((~m).sum()); setpts(o, co[m], ro[m], s_[m])
    print("light30:", n_, "trees without living branches", flush=True)
TIMES_ = {}
def alb(names, f):
    """colour of surfaces times f"""
    for m in bpy.data.materials:
        if not m.use_nodes or not m.name.startswith(tuple(names)): continue
        nt = m.node_tree; b_ = nt.nodes.get("Principled BSDF"); q = (f,) * 3 if isinstance(f, (int, float)) else f
        if b_ is None: continue
        s_ = b_.inputs["Base Color"]
        if m.name in TIMES_: TIMES_[m.name](q); continue
        if not s_.is_linked: c0 = tuple(s_.default_value)[:3]; fn = lambda q_, s_=s_, c0=c0: setattr(s_, "default_value", tuple(min(1, a * b) for a, b in zip(c0, q_)) + (1,))
        else:
            src_ = s_.links[0].from_socket; to = [l_.to_socket for l_ in nt.links if l_.from_socket == src_]; v_ = nt.nodes.new("ShaderNodeVectorMath"); v_.operation = "MULTIPLY"; nt.links.new(src_, v_.inputs[0]); [nt.links.new(v_.outputs[0], t_) for t_ in to]; fn = lambda q_, v_=v_: setattr(v_.inputs[1], "default_value", q_)
        TIMES_[m.name] = fn; fn(q)
def trans(names, f):
    """share of the light that goes through leaves"""
    for m in bpy.data.materials:
        if m.use_nodes and m.name.startswith(tuple(names)):
            for t_ in m.node_tree.nodes:
                if t_.type == "BSDF_TRANSLUCENT":
                    for l_ in t_.outputs[0].links:
                        if l_.to_node.type == "MIX_SHADER": l_.to_node.inputs[0].default_value = f
def sundir(az, el): a, e = math.radians(az), math.radians(el); return (math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))
def sky2(top=4.0, glow=0.0, gp=5.0, az=-35.0, el=32.0, edge_=.10, er=.22, tilt=.10, far__=.02, col_=(.86, .94, 1.0), gcol=(1.0, .97, .90), low=1.0):
    """sky, brighter overhead; glow = how much brighter around the place of the sun; edge_ = height of the far tree line, lower where the valley is (ahead, +y)"""
    nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; bg = N("ShaderNodeBackground"); ou = N("ShaderNodeOutputWorld"); L(bg.outputs[0], ou.inputs[0]); tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sp.inputs[0])
    def ma(op, a_, b_=None, c_=None):
        q = N("ShaderNodeMath"); q.operation = op
        for i_, v_ in enumerate((a_, b_, c_)):
            if v_ is None: continue
            if isinstance(v_, (int, float)): q.inputs[i_].default_value = v_
            else: L(v_, q.inputs[i_])
        return q.outputs[0]
    def noi(s_, d_, st=(1, 1, 1)):
        mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = st; L(tc.outputs["Generated"], mp.inputs["Vector"]); t_ = N("ShaderNodeTexNoise"); t_.inputs["Scale"].default_value = s_; t_.inputs["Detail"].default_value = d_; L(mp.outputs[0], t_.inputs["Vector"]); return t_.outputs[0]
    z_ = sp.outputs[2]; over = ma("MULTIPLY", ma("MULTIPLY_ADD", ma("MAXIMUM", z_, 0.0), 3.0 - low, low), top / 3); dt = N("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; L(tc.outputs["Generated"], dt.inputs[0]); dt.inputs[1].default_value = sundir(az, el); gl = ma("MULTIPLY", ma("POWER", ma("MAXIMUM", dt.outputs["Value"], 0.0), gp), glow * top)
    ed = ma("ADD", ma("MULTIPLY_ADD", noi(5.0, 6), er, edge_ - er / 2), ma("MULTIPLY_ADD", sp.outputs[1], -tilt, 0.0)); ed = ma("ADD", ed, ma("MULTIPLY_ADD", noi(42.0, 3), .10, -.05)); mr = N("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; L(ma("SUBTRACT", z_, ed), mr.inputs["Value"]); mr.inputs["From Min"].default_value = -.03; mr.inputs["From Max"].default_value = .04
    fo = ma("MULTIPLY", ma("MULTIPLY_ADD", noi(26.0, 4, (1, 1, .12)), 1.5, .30), far__ * top); c1, c2 = N("ShaderNodeCombineColor"), N("ShaderNodeCombineColor")
    for i_, (u1, u2, u3) in enumerate(zip(col_, (.80, .98, .72), gcol)): L(ma("ADD", ma("MULTIPLY", over, u1), ma("MULTIPLY", gl, u3)), c1.inputs[i_]); L(ma("MULTIPLY", fo, u2), c2.inputs[i_])
    mi = N("ShaderNodeMix"); mi.data_type = "RGBA"; L(mr.outputs[0], mi.inputs["Factor"]); L(c2.outputs[0], mi.inputs[6]); L(c1.outputs[0], mi.inputs[7]); L(mi.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = 1.0
def sun2(power=0.0, az=-35.0, el=32.0, soft=1.0, col_=(1.0, .90, .74)):
    """the sun; power in the sky's own measure, soft = width in degrees"""
    sun.data.energy = power; sun.data.angle = math.radians(soft); sun.data.color = col_; sun.rotation_mode = "QUATERNION"; sun.rotation_quaternion = Vector(sundir(az, el)).to_track_quat("Z", "Y")
def under(n=9000, gap=3.2, near=3.4, k=2.1, tint=(.34, .50, .20), seed=12, lo_s=.55, hi_s=1.35):
    """a layer of tall leafy bushes (vine maple, huckleberry) between the trunks: in clumps, away from both ways"""
    for o in [o for o in bpy.data.objects if o.name.startswith("Tall bush")]: bpy.data.objects.remove(o)
    r_ = np.random.default_rng(seed); a_, b_ = lo[:2] - 40, hi[:2] + 40; P = r_.uniform(a_, b_, (n, 2)); d1 = np.concatenate([trail_only(P[q:q + 3000]) for q in range(0, len(P), 3000)]); d2 = np.sqrt((((P[:, None] - dog_xy[None, ::6]) ** 2).sum(-1)).min(1)); m = (d1 > near) & (d2 > near * .75) & (r_.random(len(P)) < np.clip((vnoise(P, 11., seed + 1) - .38) * 2.6, 0, 1)) & (np.linalg.norm(P - (truck + [0, 5]), axis=1) > 7.5); P, d1 = P[m], d1[m]; kp = poisson(P, r_.random(len(P)), np.full(len(P), gap) * (.6 + .8 * vnoise(P, 6., seed + 2))); P, d1 = P[kp], d1[kp]; z = ground(P)[0]
    s_ = r_.uniform(lo_s, hi_s, len(P)) * np.clip(.55 + d1 / 14, .6, 1.0); M_ = scan_mat("shrub_02", tint, .50, .45, .8, "tall", tuple(np.array(tint) * (1.25, 1.02, .8)))
    for j, nm in enumerate("abd"): q = np.arange(len(P)) % 3 == j; inst("Tall bush%d" % j, scan_me("shrub_02", "shrub_02_%s_LOD1" % nm, M_, k), None, np.c_[P[q], z[q] - .08], r_.uniform(0, 6.28, q.sum()), s_[q], r_.normal(0, .08, (q.sum(), 2)))
    print("light30: tall bushes", len(P), flush=True)
# trees between the sun and the places where he needs it: the left turn, the puddle, the leap, the ferns, the truck, the last straight
WINDOWS = [(-33.38, 70.82), (-40.94, 82.72), (-40.55, 77.51), (-37.17, 79.52)] + [(-36.21, 114.66), (-33.71, 107.33), (-30.83, 100.31), (-34.68, 114.74), (-31.03, 107.73), (-28.65, 107.38), (-29.64, 103.55), (-35.44, 123.28), (-31.77, 116.03), (-26.74, 108.14), (-26.8, 111.49)] + [(-34.86, 161.78), (-26.06, 147.68), (-28.13, 154.27), (-29.47, 156.43), (-31.26, 159.13), (-27.4, 156.13), (-28.44, 152.59), (-29.6, 145.93), (-26.22, 149.35), (-27.1, 151.19), (-28.87, 149.54), (-30.89, 151.6)] + [(-42.43, 210.11), (-36.8, 202.61), (-30.83, 195.05), (-29.51, 193.99), (-29.36, 198.22), (-27.41, 198.06)] + [(-30.95, 291.44), (-42.54, 302.3), (-32.69, 285.74), (-40.03, 297.87)] + [(-36.61, 279.21), (-32.92, 278.33)]
WINDOWS += [(-9.51, 35.03), (-13.38, 35.76), (-13.74, 45.79), (-15.79, 49.99), (-6.19, 35.62)] + [(-37.92, 271.56), (-38.05, 266.51), (-34.48, 257.41)]          # the first seconds, the road beside him
PLANTS_ = ("scan_fern", "scan_shrub_04", "scan_shrub_02", "scan_fir", "fern", "lowgreen", "sorrel", "grass30")
def firs():
    """the little firs had their needles in the colour of bark"""
    for o in bpy.data.objects:
        if o.name.startswith("Young fir") and o.name.endswith("shape") and len(o.data.materials) > 1: o.data.materials[0] = o.data.materials[1]
def gloss(names, spec, rough):
    """how much leaves shine"""
    for m in bpy.data.materials:
        b_ = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes and m.name.startswith(tuple(names)) else None
        if b_:
            for k_, v_ in (("Specular IOR Level", spec), ("Roughness", rough)):
                if not b_.inputs[k_].is_linked: b_.inputs[k_].default_value = v_
def glow(names, q):
    """light that came through a leaf is yellower than light thrown back by it"""
    for m in bpy.data.materials:
        if not m.use_nodes or not m.name.startswith(tuple(names)): continue
        nt = m.node_tree
        for t_ in [n_ for n_ in nt.nodes if n_.type == "BSDF_TRANSLUCENT"]:
            s_ = t_.inputs["Color"]
            if s_.is_linked: v_ = nt.nodes.new("ShaderNodeVectorMath"); v_.operation = "MULTIPLY"; v_.inputs[1].default_value = q; nt.links.new(s_.links[0].from_socket, v_.inputs[0]); nt.links.new(v_.outputs[0], s_)
def light30(kind="sun"):
    if kind == "sun": sky2(top=3.4, glow=.7, gp=5.0, edge_=.15, tilt=.06, col_=(.66, .83, 1.0)); sun2(22.0, az=-35.0, el=32.0, soft=1.2)
    else: sky2(top=4.0, glow=1.0, gp=4.0, edge_=.12, tilt=.08); sun2(0.0)
LEAF_ = ("scan_fern", "scan_shrub", "scan_fir", "lowgreen", "sorrel", "grass30", "needles30", "fern")
wood(); honest(); window(WINDOWS); under(); firs()
alb(("needles30",), 1.7); alb(("bark30",), 1.35); alb(PLANTS_, 1.35); alb(("scan_fern", "scan_shrub_04", "scan_shrub_02"), (1.50, 1.35, .95)); alb(("scan_shrub_02tall",), (2.4, 2.2, 1.2)); alb(("scan_fir",), (1.55, 1.05, .55))
trans(("scan_fern", "scan_shrub", "scan_fir"), .42); trans(("needles30",), .35); trans(("scan_shrub_02tall",), .55); glow(LEAF_, (1.15, 1.10, .42))
gloss(("scan_fern_02", "scan_shrub", "scan_fir"), .05, .70); gloss(("scan_fern_02dead",), .24, .78); gloss(("lowgreen", "sorrel"), .05, .70); light30(os.environ.get("LIGHT", "sun")); print("light30:", os.environ.get("LIGHT", "sun"), flush=True)
def bare(names, L):
    """takes the dead branches off single trees: in the slow motion one of them stood exactly behind his head and looked like a horn"""
    n_ = 0
    for o in objs(*names):
        co, ro, s_ = pts_(o); m = np.ones(len(co), bool)
        for a, b in L: m &= ~((np.abs(co[:, 0] - a) < .06) & (np.abs(co[:, 1] - b) < .06))
        if not m.all(): n_ += int((~m).sum()); setpts(o, co[m], ro[m], s_[m])
    print("light30:", n_, "trees without dead branches", flush=True)
bare(("Slim dead branches",), [(-26.06, 147.68)])

def rim30(tag="B", top=.04, cell=.07):
    """the coarse forest floor reached up to a metre into the road and ended there as a small wall, with the leaf litter stretched over it like bricks.  Inside the road's own soil it now goes below it, so the road's soft shoulder and its plants show; whatever stood on that part comes down with it"""
    import time as tm_; t0 = tm_.time(); dg = bpy.context.evaluated_depsgraph_get(); F, T = bpy.data.objects["Forest floor"], bpy.data.objects["Trail30" + tag]; L = bpy.data.objects.get("Floor30")
    tv = np.empty(len(T.data.vertices) * 3, np.float32); T.data.vertices.foreach_get("co", tv); tv = tv.reshape(-1, 3); lo_, hi_ = tv[:, :2].min(0) - .3, tv[:, :2].max(0) + .3; nx, ny = np.ceil((hi_ - lo_) / cell).astype(int) + 1; near = np.zeros((nx, ny), bool); i = ((tv[:, :2] - lo_) / cell).round().astype(int); near[i[:, 0], i[:, 1]] = True
    for _ in range(2): near |= np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1) | np.roll(near, -1, 1)
    def z(o, x, y): ok, loc, _, _ = o.ray_cast(Vector((x, y, 60.)), Vector((0, 0, -1)), distance=200., depsgraph=dg); return loc.z if ok else np.nan
    I = np.argwhere(near); X = lo_ + I * cell; zT, zF, zL = (np.full((nx, ny), np.nan) for _ in range(3))
    for (a, b), (x, y) in zip(I, X.astype(float)): zT[a, b] = z(T, x, y)
    ins = np.isfinite(zT); deep = ins.copy()          # deep: at least 12 cm inside the road's soil
    for k in (1, 2): deep &= np.roll(ins, k, 0) & np.roll(ins, -k, 0) & np.roll(ins, k, 1) & np.roll(ins, -k, 1)
    for a, b in np.argwhere(deep): x, y = (lo_ + np.array([a, b]) * cell).astype(float); zF[a, b] = z(F, x, y); zL[a, b] = z(L, x, y) if L else np.nan
    up = deep & np.isfinite(zF) & (zF > zT + .02); D = np.where(up, zF - zT, 0.); bare_ = up & ~(zL > zF - .01)          # bare_: the coarse floor itself is what one sees there
    print("rim30: road soil %.0f m2, coarse floor above it on %.0f m2 (seen on %.0f m2), by up to %.2f m" % (ins.sum() * cell ** 2, up.sum() * cell ** 2, bare_.sum() * cell ** 2, D.max()), "%.1f s" % (tm_.time() - t0), flush=True)
    def at(G, p):
        j = ((p[:, :2] - lo_) / cell).round().astype(int); ok = ((j >= 0) & (j < [nx, ny])).all(1); o = np.zeros(len(p), G.dtype); o[ok] = G[j[ok, 0], j[ok, 1]]; return o
    n_ = []
    for o in list(col.objects):          # only what was scattered as copies: leaves, sorrel, moss, grass, needles, stones
        if o.type != "MESH" or "copies" not in o.modifiers or not len(o.data.vertices): continue
        v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); m = ((v[:, :2] > lo_) & (v[:, :2] < hi_)).all(1); m[m] = at(bare_, v[m]); k = np.flatnonzero(m)
        if len(k): d = at(D, v[k]); h = v[k, 2] - at(np.nan_to_num(zF), v[k]); g = (h > -.5 * d) & (h < .05); k, d = k[g], d[g]          # what stands on the road's soil already stays
        if len(k): v[k, 2] -= d; o.data.vertices.foreach_set("co", v.ravel()); o.data.update(); n_.append((o.name, len(k)))
    fv = np.empty(len(F.data.vertices) * 3, np.float32); F.data.vertices.foreach_get("co", fv); fv = fv.reshape(-1, 3); low = np.where(np.isfinite(zT), zT, 1e9); low = np.min([np.roll(np.roll(low, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)], 0); m = at(up, fv); fv[m, 2] = at(low, fv[m]) - top; F.data.vertices.foreach_set("co", fv.ravel()); F.data.update()
    print("rim30: %d points of the coarse floor lowered; came down with it: %d copies of %d kinds" % (m.sum(), sum(x[1] for x in n_), len(n_)), sorted(n_, key=lambda x: -x[1])[:8], "%.1f s" % (tm_.time() - t0), flush=True)
    hem30(T, L, lo_, hi_, nx, ny, cell, zT, ins, z)
    far = bpy.data.objects.get("Far floor")          # the plain floor of the distance lay just below the coarse one and would show now
    if far:
        v = np.empty(len(far.data.vertices) * 3, np.float32); far.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); j = ((v[:, :2] - lo_) / cell).round().astype(int); w = int(3.5 / cell); k = [i for i in np.flatnonzero(((j > -w) & (j < np.array([nx, ny]) + w)).all(1)) if ins[max(j[i, 0] - w, 0):j[i, 0] + w, max(j[i, 1] - w, 0):j[i, 1] + w].any() and np.isfinite(z(F, float(v[i, 0]), float(v[i, 1])))]
        v[k, 2] -= .8; far.data.vertices.foreach_set("co", v.ravel()); far.data.update(); print("rim30: %d points of the far floor lowered" % len(k), flush=True)
def hem30(T, L, lo_, hi_, nx, ny, cell, zT, ins, z, wide=.42, under=.03):
    """where the fine forest floor ends above the road's soil its edge hovered 10 to 25 cm in the air (the coarse floor used to hide that).  The last 42 cm of it now slope down to the road, and what stands there comes along"""
    import time as tm_; t0 = tm_.time(); zL = np.full((nx, ny), np.nan)
    for a, b in np.argwhere(ins): x, y = (lo_ + np.array([a, b]) * cell).astype(float); zL[a, b] = z(L, x, y)
    cov = np.isfinite(zL); gone = ins & ~cov; d = np.where(gone, 0., 9.); k2 = 2 ** .5
    for _ in range(12):
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                if i or j: d = np.minimum(d, np.roll(np.roll(d, i, 0), j, 1) + cell * (k2 if i and j else 1.))
    def fill(G):
        G = G.copy()
        for _ in range(6):
            m = ~np.isfinite(G)
            if not m.any(): break
            S = np.stack([np.roll(np.roll(G, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)]); c = np.isfinite(S).sum(0); G = np.where(m & (c > 0), np.nansum(S, 0) / np.maximum(c, 1), G)
        return np.nan_to_num(G)
    def bil(G, p): q = (p[:, :2] - lo_) / cell; i = np.floor(q).astype(int).clip(0, [nx - 2, ny - 2]); f = q - i; return (G[i[:, 0], i[:, 1]] * (1 - f[:, 0]) + G[i[:, 0] + 1, i[:, 1]] * f[:, 0]) * (1 - f[:, 1]) + (G[i[:, 0], i[:, 1] + 1] * (1 - f[:, 0]) + G[i[:, 0] + 1, i[:, 1] + 1] * f[:, 0]) * f[:, 1]
    T_, L_, I_ = fill(zT), fill(zL), ins.astype(float)
    def low(p, h): w = (bil(np.minimum(d, 1.), p) / wide).clip(0, 1); w = w * w * (3 - 2 * w); t = bil(T_, p) - under; return np.maximum(h - t, 0) * (1 - w) * (bil(I_, p) > .5)          # by how much a point of the fine floor at height h comes down
    n_ = 0
    for o in list(col.objects):
        if o.type != "MESH" or "copies" not in o.modifiers or not len(o.data.vertices): continue
        v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); k = np.flatnonzero(((v[:, :2] > lo_ + .1) & (v[:, :2] < hi_ - .1)).all(1))
        if not len(k): continue
        h = bil(L_, v[k]); g = (np.abs(v[k, 2] - h) < .06) & (bil(cov.astype(float), v[k]) > .5); g &= np.abs(v[k, 2] - h) < np.abs(v[k, 2] - bil(T_, v[k])); k, h = k[g], h[g]; dz = low(v[k], h); g = dz > .004
        if g.any(): v[k[g], 2] -= dz[g]; o.data.vertices.foreach_set("co", v.ravel()); o.data.update(); n_ += int(g.sum())
    fv = np.empty(len(L.data.vertices) * 3, np.float32); L.data.vertices.foreach_get("co", fv); fv = fv.reshape(-1, 3); k = np.flatnonzero(((fv[:, :2] > lo_ + .1) & (fv[:, :2] < hi_ - .1)).all(1)); dz = low(fv[k], fv[k, 2]); fv[k, 2] -= dz; L.data.vertices.foreach_set("co", fv.ravel()); L.data.update(); print("hem30: %d points of the fine floor lowered by up to %.2f m, %d copies with them, %.1f s" % ((dz > .004).sum(), dz.max(), n_, tm_.time() - t0), flush=True)
def moss30(y0=236., y1=250., tint=(.62, .46, .50)):
    """the moss on the trunks beside the pickup stood in full sun and shone lime green: darker and more olive there, the rest of the forest stays as it is"""
    n_ = 0
    for nm, m in MATS.items():
        if not nm.startswith("bark30_"): continue
        nt = m.node_tree; near = lambda u, v: all(abs(float(a) - b) < 2e-4 for a, b in zip(u, v)); x = [q for q in nt.nodes if q.type == "MIX" and q.data_type == "VECTOR" and near(q.inputs[4].default_value, (.0100, .0150, .0042)) and near(q.inputs[5].default_value, (.0460, .0610, .0150)) and not q.inputs[5].links]
        for q in x:
            out = q.outputs[1]; to = [l.to_socket for l in nt.links if l.from_socket == out]; g = nt.nodes.new("ShaderNodeNewGeometry"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Position"], sp.inputs[0]); r_ = nt.nodes.new("ShaderNodeMapRange"); r_.interpolation_type = "SMOOTHSTEP"; r_.inputs["From Min"].default_value = y0; r_.inputs["From Max"].default_value = y1; nt.links.new(sp.outputs[1], r_.inputs["Value"])
            c = nt.nodes.new("ShaderNodeMix"); c.data_type = "VECTOR"; nt.links.new(r_.outputs[0], c.inputs["Factor"]); c.inputs[4].default_value = (1, 1, 1); c.inputs[5].default_value = tint; u = nt.nodes.new("ShaderNodeVectorMath"); u.operation = "MULTIPLY"; nt.links.new(out, u.inputs[0]); nt.links.new(c.outputs[1], u.inputs[1]); [nt.links.new(u.outputs[0], t) for t in to]; n_ += 1
    print("moss30: calmer moss in %d kinds of bark" % n_, flush=True)
rim30(); moss30()

def prints30(name="Trail30A"):
    """the tyre prints were straight ribs, as even as a ladder.  Now they are staggered blocks like the knobs of a real tyre, and in many places half smeared or gone"""
    m = bpy.data.objects[name].data.materials[0]; q = NT(m); M, R = q.M, q.R; x = [n for n in m.node_tree.nodes if n.type == "MATH" and n.operation == "SINE"]; assert len(x) == 1, len(x); x = x[0]; to = [l.to_socket for l in x.outputs[0].links]; l, s, e = q.attr("sl"); old = x.inputs[0].links[0].from_socket
    u = M("DIVIDE", l, .0165); odd = M("GREATER_THAN", M("FRACT", M("MULTIPLY", M("FLOOR", u), .5)), .25); q.put(x.inputs[0], M("MULTIPLY_ADD", odd, 3.1416, old)); side = M("ABSOLUTE", M("SUBTRACT", M("FRACT", u), .5))
    knob = M("MULTIPLY", R(x.outputs[0], -.25, .45), R(side, .46, .33)); mask = M("MULTIPLY", R(q.noise(1.7, 4), .42, .60, .10, 1.0), R(q.noise(9., 3), .32, .56, .35, 1.0)); o = M("MULTIPLY", M("MULTIPLY_ADD", knob, -2.3, 1.1), mask); [q.put(t, o) for t in to]; print("prints30: knobs in %s" % m.name, flush=True)
def calm30(name="grass30", y0=236., y1=250., tint=(.58, .56, .55)):
    """the grass in the middle of the road shone neon green in the full sun beside the pickup"""
    m = MATS[name]; nt = m.node_tree; g = nt.nodes.new("ShaderNodeNewGeometry"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Position"], sp.inputs[0]); r_ = nt.nodes.new("ShaderNodeMapRange"); r_.interpolation_type = "SMOOTHSTEP"; r_.inputs["From Min"].default_value = y0; r_.inputs["From Max"].default_value = y1; nt.links.new(sp.outputs[1], r_.inputs["Value"])
    c = nt.nodes.new("ShaderNodeMix"); c.data_type = "VECTOR"; nt.links.new(r_.outputs[0], c.inputs["Factor"]); c.inputs[4].default_value = (1, 1, 1); c.inputs[5].default_value = tint; n_ = 0
    for b in [x for x in nt.nodes if x.type in ("BSDF_PRINCIPLED", "BSDF_TRANSLUCENT", "BSDF_DIFFUSE")]:
        i = b.inputs["Base Color"] if "Base Color" in b.inputs else b.inputs["Color"]
        if i.is_linked: u = nt.nodes.new("ShaderNodeVectorMath"); u.operation = "MULTIPLY"; nt.links.new(i.links[0].from_socket, u.inputs[0]); nt.links.new(c.outputs[1], u.inputs[1]); nt.links.new(u.outputs[0], i); n_ += 1
    print("calm30:", name, n_, flush=True)
def bank30(tag="B", s0=250., s1=300., dens=(70, 26, 9, 2.2)):
    """the steep little banks beside the road were bare, with the photo of the soil stretched over them: moss, sorrel, grass and small ferns grow there now"""
    T = T30[tag]; o = bpy.data.objects["Trail30" + tag]; me = o.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); w = np.empty(n * 3, np.float32); me.vertex_normals.foreach_get("vector", w); w = w.reshape(-1, 3); Z = T["Z"].shape; assert Z[0] * Z[1] == n; S = np.repeat(np.asarray(T["S"], float), Z[1]); E = np.asarray(T["E"], float).ravel(); r = np.random.default_rng(90210)
    ok = np.flatnonzero((w[:, 2] < .84) & (w[:, 2] > .15) & (E > -.20) & (E < .44) & (S > s0) & (S < s1) & ~((S > C.S_TAIL - .6) & (np.abs((v[:, :2] - np.asarray(C.at(S))[:, :2])).max(1) < 1.4))); cell = .04 * 2 * (np.asarray(T["WR"]).mean() + .5) / Z[1]; area = cell / w[ok, 2].mean(); tot = len(ok) * area; c_ = []
    for k, (nm, per) in enumerate(zip(("moss", "sorrel", "grass", "fern"), dens)):
        i = r.choice(ok, min(int(tot * per), len(ok)), replace=False); p = v[i].copy(); t = (w[i, :2] / np.maximum(w[i, 2:], .3)).clip(-.9, .9); y = r.uniform(0, 6.28, len(i)); c_.append(len(i))
        for j in range(3):
            m = np.arange(len(i)) % 3 == j
            if nm == "moss": inst("Bank moss%d" % j, bpy.data.meshes["Moss clump%d" % j], None, p[m] - [0, 0, .006], y[m], r.uniform(.45, .95, m.sum()), t[m])
            if nm == "sorrel": inst("Bank sorrel%d" % j, sorrel(840 + j, 40, .16), SOR, p[m] - [0, 0, .004], y[m], r.uniform(.7, 1.1, m.sum()), t[m])
            if nm == "grass": inst("Bank grass%d" % j, tuft(980 + j, 30, .05, .16, .03), GRASS, p[m] - [0, 0, .004], y[m], r.uniform(.6, 1.2, m.sum()), t[m] * .4)
            if nm == "fern": inst("Bank ferns%d" % j, ferns_(j), None, p[m] - [0, 0, .02], y[m], r.uniform(.22, .42, m.sum()), t[m] * .5)
    print("bank30: %.0f m2 of steep bank, plants %s" % (tot, c_), flush=True)
prints30(); calm30(); bank30()
