"""one reindeer in metres: faces +y, stands on z = 0. Body outline from 'deer' by konstaintin (CC-BY 4.0), everything else ours."""
import sys, os; sys.path.insert(0, "/root/work/christmas/common"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *; from sdf import *; import bmesh
from mathutils.bvhtree import BVHTree
S = .263; HERE = "/root/work/christmas/ridge/"
def bend(P, up=.38, down=.30, rigid=False):
    """raise the neck, level the head. Same for body, hair; rigid for antlers and ears"""
    P = np.array(P, float); a = up * (np.ones(len(P)) if rigid else ss(.28, .74, P[:, 1])); y, z = P[:, 1] - .40, P[:, 2] - .98; c, s_ = np.cos(a), np.sin(a)
    P[:, 1] = .40 + y * c - z * s_; P[:, 2] = .98 + y * s_ + z * c
    H = np.array([.66 + .0, 1.21]); w = ss(.60, .78, P[:, 1] + (P[:, 2] - 1.2) * .5 * (P[:, 2] < 1.3)); w = np.ones(len(P)) if rigid else w; b = -down * w; y, z = P[:, 1] - H[0], P[:, 2] - H[1]; c, s_ = np.cos(b), np.sin(b)
    P[:, 1] = H[0] + y * c - z * s_; P[:, 2] = H[1] + y * s_ + z * c; return P
def body():
    """returns V, faces, uv per corner, unposed"""
    old_ = set(bpy.context.scene.objects); bpy.ops.import_scene.gltf(filepath=HERE + "dl/caribou/caribou.glb"); o = [o for o in bpy.context.scene.objects if o.type == "MESH" and "Cube" in o.name][-1]
    im = o.data.materials[0].node_tree.nodes; img = [n.image for n in im if n.type == "TEX_IMAGE"][0]; W, H = img.size; px = np.array(img.pixels[:], np.float32).reshape(H, W, -1)[..., :3].copy()
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    kill = [v for v in bm.verts if v.co.y < -1.45 and v.co.z > .62 + .36 * float(ss(-1.9, -2.7, v.co.y)) + (0.0 if abs(v.co.x) < .0 else 0)]
    bmesh.ops.delete(bm, geom=kill, context="VERTS"); 
    left = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=left, context="VERTS")
    # keep the biggest piece only
    seen = set(); best = []
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); c = []
        while st:
            x = st.pop(); c.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        if len(c) > len(best): best = c
    B = set(best); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in B], context="VERTS")
    ed = [e for e in bm.edges if e.is_boundary]; bmesh.ops.holes_fill(bm, edges=ed, sides=0); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=.6, angle_shape_threshold=.9); print("body verts", len(bm.verts), len(bm.faces))
    m = bpy.data.meshes.new("raw"); bm.to_mesh(m); ro = bpy.data.objects.new("raw", m); bpy.context.scene.collection.objects.link(ro); md = ro.modifiers.new("s", "SUBSURF"); md.levels = 2; md.quality = 3
    e = ro.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); n = len(e.vertices); V = np.empty(n * 3, np.float32); e.vertices.foreach_get("co", V); V = V.reshape(-1, 3); F = np.empty(len(e.loops), np.int32); e.loops.foreach_get("vertex_index", F); F = F.reshape(-1, 4)
    uvl = e.uv_layers[0]; U = np.empty(len(e.loops) * 2, np.float32); uvl.data.foreach_get("uv", U); U = U.reshape(-1, 2); uv = np.zeros((n, 2)); cnt = np.zeros(n); np.add.at(uv, F.ravel(), U); np.add.at(cnt, F.ravel(), 1); uv /= cnt[:, None]
    ix = np.clip((uv[:, 0] % 1 * W).astype(int), 0, W - 1); iy = np.clip((uv[:, 1] % 1 * H).astype(int), 0, H - 1); col = px[iy, ix]
    col = np.where(col <= .04045, col / 12.92, ((col + .055) / 1.055) ** 2.4)
    X = np.stack([-V[:, 0], -V[:, 1], V[:, 2] + 3.46], 1) * S; y, z = X[:, 1], X[:, 2]
    X[:, 0] *= 1 + .26 * ss(.35, .75, z) * ss(-.95, -.5, y) * (1 - ss(.45, .8, y)) + .10 * ss(.8, .95, z) * ss(.7, .85, y)      # winter belly is round
    X[:, 2] += .05 * np.exp(-((y - .30) / .16) ** 2) * ss(1.0, 1.2, z)                                                      # withers
    for q in [q for q in bpy.context.scene.objects if q not in old_]: bpy.data.objects.remove(q)          # only what this function made: the snow of the ridge is there already
    return X, F, col
def thin(P, F, ratio):
    """the same surface with fewer triangles"""
    o = quads("thin", P, F, bpy.context.scene.collection); m = o.modifiers.new("d", "DECIMATE"); m.ratio = ratio; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); V = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", V); T = np.empty(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get("vertices", T); bpy.data.objects.remove(o); return V.reshape(-1, 3).astype(float), T.reshape(-1, 3)
def antlers(seed):
    """both sides in head space, unposed; base at (+-.05, .70, 1.165). Wide lyre seen from behind, C curve from the side, a flat hand of points on top"""
    r = np.random.default_rng(seed); parts = []
    for sd in (1, -1):
        v = Vol((-.03, -.66, -.05), (.84, .66, 1.18), .0037); j = lambda s_=.02: r.normal(0, s_, 3); W = r.uniform(.94, 1.10); Hh = r.uniform(.94, 1.05)
        beam = np.array([(0, 0, 0), (.075, -.10, .085), (.22, -.24, .20), (.37, -.32, .36), (.455, -.29, .54), (.45, -.15, .70), (.385, .02, .79)]) * (W, 1, Hh); beam[2:] += np.stack([j(.016) for _ in range(5)])
        B = spline(beam, 60); R = np.interp(np.linspace(0, 1, 60), [0, .06, .3, .7, 1], [.029, .0220, .0180, .0140, .0060]); R = R * (1 + .05 * np.sin(np.linspace(0, 34, 60) + r.uniform(0, 6))); v.chain(B, R, .010)
        def tine(t, pts, r0, forks=(), k=.016):
            p = B[int(t * 59)]; q = spline(np.vstack([p, p + np.array(pts) * r.uniform(.86, 1.14) + np.stack([j(.012) for _ in pts])]), 22); v.chain(q, r0 + (.0022 - r0) * np.linspace(0, 1, 22) ** 1.15, k)
            for u, d, ln in forks:
                a = q[int(u * 21)]; d = np.array(d, float); d /= np.linalg.norm(d); e = spline([a, a + d * ln * .5 + j(.008), a + d * ln + np.array([0, .01, .03])], 12); v.chain(e, np.linspace(r0 * (1 - .45 * u), .0022, 12), k * .7)
        if sd == (1 if seed % 2 else -1): tine(.03, [(-.02, .10, .015), (-.045, .21, .06), (-.05, .29, .14)], .014, [(.45, (0, .5, 1), .11), (.62, (0, .9, .6), .10), (.75, (0, .1, 1), .08)])
        else: tine(.03, [(.0, .09, .02), (-.005, .16, .08)], .012)
        tine(.12, [(.05, .13, .07), (.08, .25, .19), (.05, .32, .31)], .0155, [(.45, (.5, .5, .8), .14), (.62, (-.4, .2, 1), .13), (.80, (.4, .5, .8), .08)])
        tine(.50, [(.05, -.07, .02), (.08, -.14, .07)], .013)
        # the flat hand: web between the last third of the beam and its points
        tops = [(.66, (.07, -.05, .13), .15), (.76, (.035, -.03, .17), .20), (.86, (-.01, .0, .18), .20), (.94, (-.05, .04, .16), .16), (1.0, (-.09, .10, .09), .11)]; web = []
        for t, d, ln in tops: d = np.array(d); d = d / np.linalg.norm(d) * ln * r.uniform(.95, 1.45); tine(t, [d * .5, d + (-.02, .012, .0)], .0108, (), .012); web.append((B[int(min(t, 1) * 59)], B[int(min(t, 1) * 59)] + d * .26))
        for (a0, a1), (b0, b1) in zip(web[:-1], web[1:]):
            for w in np.linspace(0, 1, 5): v.cap(a0 * (1 - w) + b0 * w, a1 * (1 - w) + b1 * w - np.array([0, 0, .02]) * np.sin(w * np.pi), .0062, .0040, .010)
        P, Q = thin(*v.mesh(), .30); P = P * (sd, 1, 1); Q = Q if sd == 1 else Q[:, ::-1]; parts.append((P + (.052 * sd, .705, 1.150), Q))
    n = len(parts[0][0]); return np.vstack([p for p, _ in parts]), np.vstack([parts[0][1], parts[1][1] + n])
def ears():
    P = []; Q = []; n = 0
    for k, sd in enumerate((1, -1)):
        u = np.linspace(0, 1, 13); a = np.linspace(-1, 1, 9); w = .040 * np.sin(np.pi * np.clip(u * .93 + .07, 0, 1)) ** .75; V = np.stack([np.outer(w, a), np.outer(u, np.ones(9)) * .155, np.outer(w, a ** 2) * .75], -1).reshape(-1, 3)
        up = np.array([0, 0, 1.0]); d = np.array([.80, -.42, .42]); d /= np.linalg.norm(d); f = np.array([.35, .9, .25]); f -= d * (f @ d); f /= np.linalg.norm(f); s_ = np.cross(d, f); X = V[:, :1] * s_ + V[:, 1:2] * d + V[:, 2:3] * f
        i, jj = np.meshgrid(np.arange(12), np.arange(8), indexing="ij"); q = i * 9 + jj; q = np.stack([q, q + 1, q + 10, q + 9], -1).reshape(-1, 4) + n; P.append((X + (.075, .655, 1.115)) * (sd, 1, 1)); Q.append(q if sd == 1 else q[:, ::-1]); n += len(X)
    return np.vstack(P), np.vstack(Q)
def hair_roots(V, F, n, rng):
    a, b, c, d = (V[F[:, i]] for i in range(4)); A1 = np.linalg.norm(np.cross(b - a, c - a), axis=1); A2 = np.linalg.norm(np.cross(c - a, d - a), axis=1); A = np.r_[A1, A2]; T = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    mid = V[T].mean(1); dens = np.where(mid[:, 2] < .55, .45, 1.0) * np.where(mid[:, 2] > .95, 1.5, 1.0); A = A * dens; t = rng.choice(len(T), n, p=A / A.sum()); r = np.sqrt(rng.random(n)); q = rng.random(n); w = np.stack([1 - r, r * (1 - q), r * q], 1); return T[t], w
def normals(V, F):
    n = np.zeros_like(V); f = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]] if F.shape[1] == 4 else V[F[:, 1]] - V[F[:, 0]]) * (1 if F.shape[1] == 4 else -1)
    for i in range(F.shape[1]): np.add.at(n, F[:, i], f)
    return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
def fur(V, F, col, n, seed, steps=5):
    """strand points (n, steps, 3), radius at root, colour"""
    g = np.random.default_rng(seed); T, w = hair_roots(V, F, n, g); N_ = normals(V, F); P = (V[T] * w[..., None]).sum(1); nn = (N_[T] * w[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None]; C = (col[T] * w[..., None]).sum(1); y, z = P[:, 1], P[:, 2]
    L = .034 + .0 * y; L = L + .022 * ss(.8, 1.1, z) * (1 - ss(.5, .7, y)); under = ss(.0, -.5, nn[:, 2]); neck = ss(.32, .5, y) * (1 - ss(.70, .78, y)); L += neck * (.018 + .10 * under); L *= 1 - .72 * ss(.70, .80, y); L *= .25 + .75 * ss(.35, .72, z); L += .03 * np.exp(-((y + .84) / .08) ** 2)
    L *= g.uniform(.7, 1.15, n); comb = np.stack([0 * y, -1 + 0 * y, -.35 - .5 * neck], 1); comb[z < .6] = (0, 0, -1); comb -= nn * (comb * nn).sum(1)[:, None]; comb /= np.linalg.norm(comb, axis=1)[:, None] + 1e-9
    cl = np.sin(P[:, 1] * 95 + 4 * np.sin(P[:, 2] * 60)) * np.sin(P[:, 2] * 80 + 3 * np.sin(P[:, 1] * 50 + P[:, 0] * 40)); jit = g.normal(0, .22, (n, 3)) + .16 * cl[:, None] * nn; d0 = nn * .75 + comb * .75 + jit; d0 /= np.linalg.norm(d0, axis=1)[:, None]
    t = np.linspace(0, 1, steps)[None, :, None]; Q = P[:, None] + L[:, None, None] * (d0[:, None] * t + (comb * .55 + np.array([0, 0, -.22]))[:, None] * t ** 2 * .8)
    tone = g.uniform(.72, 1.28, (n, 1)); return Q.astype(np.float32), .00055 + .0002 * g.random(n), np.clip(C * tone, .004, .95).astype(np.float32)
def curves(name, Q, rad, col, c, mat):
    n, k, _ = Q.shape; h = bpy.data.hair_curves.new(name); h.add_curves([k] * n); h.attributes["position"].data.foreach_set("vector", Q.ravel()) if "position" in h.attributes else None
    R = (rad[:, None] * np.linspace(1, .18, k)[None]).astype(np.float32); a = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", R.ravel())
    if col is not None: a = h.attributes.new("tint", "FLOAT_COLOR", "CURVE"); a.data.foreach_set("color", np.c_[col, np.ones(n)].astype(np.float32).ravel())
    h.materials.append(mat); o = bpy.data.objects.new(name, h); c.objects.link(o); return o
def color_attr(o, col): a = o.data.attributes.new("tint", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.c_[col, np.ones(len(col))].astype(np.float32).ravel())
def mats():
    M = {}; n = N("deer hair"); at = n("Attribute", dict(attribute_name="tint")); M["hair"] = n.out(n("BsdfHairPrincipled", dict(model="CHIANG", parametrization="COLOR"), Color=at.outputs["Color"], Roughness=.42, Radial_Roughness=.55, Coat=.0, Random_Roughness=.2))
    n = N("deer skin"); at = n("Attribute", dict(attribute_name="tint")); M["skin"] = n.out(n("BsdfPrincipled", None, Base_Color=n("MixRGB", dict(blend_type="MULTIPLY"), Fac=1.0, Color1=at.outputs["Color"], Color2=(.55, .52, .5)), Roughness=.8))
    n = N("antler"); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=n("Mapping", None, Vector=ob, Scale=(1, 1, .25)), Scale=60, Detail=5).outputs[0]; b = n("TexNoise", None, Vector=ob, Scale=5, Detail=2).outputs[0]
    M["antler"] = n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(n.math("ADD", n.math("MULTIPLY", a, .6), n.math("MULTIPLY", b, .4)), [(.35, (.055, .032, .018)), (.55, (.16, .10, .06)), (.7, (.34, .25, .17))]), Roughness=.48, Normal=n("Bump", None, Height=a, Strength=.5, Distance=.002).outputs[0]))
    n = N("harness leather"); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=45, Detail=8, Roughness=.65).outputs[0]
    M["leather"] = n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(a, [(.35, (.018, .008, .004)), (.6, (.075, .032, .014)), (.75, (.16, .075, .035))]), Roughness=n.math("ADD", .33, n.math("MULTIPLY", a, .3)), Normal=n("Bump", None, Height=a, Strength=.35, Distance=.0015).outputs[0]))
    M["brass"] = brass("bell brass"); return M
def pose_group():
    """geometry nodes: breath in the flanks, head turn, ear flick; weights are attributes hw (head), ear"""
    g = bpy.data.node_groups.get("deer pose")
    if g: return g
    g = bpy.data.node_groups.new("deer pose", "GeometryNodeTree"); I = g.interface; I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    for n_ in ("Breath", "Yaw", "Pitch", "Ear"): I.new_socket(n_, in_out="INPUT", socket_type="NodeSocketFloat")
    n = lambda t, **k: (lambda q: ([setattr(q, a, b) for a, b in k.items()], q)[1])(g.nodes.new(t)); L = g.links.new
    gi, go = n("NodeGroupInput"), n("NodeGroupOutput"); pos = n("GeometryNodeInputPosition"); at = []
    for a in ("hw", "ear"): q = n("GeometryNodeInputNamedAttribute", data_type="FLOAT"); q.inputs["Name"].default_value = a; at.append(q)
    def mul(a, b): q = n("ShaderNodeMath", operation="MULTIPLY"); L(a, q.inputs[0]); (L(b, q.inputs[1]) if hasattr(b, "links") or not isinstance(b, float) else setattr(q.inputs[1], "default_value", b)); return q.outputs[0]
    def rot(v, c, axis, ang): q = n("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE"); L(v, q.inputs["Vector"]); q.inputs["Center"].default_value = c; q.inputs["Axis"].default_value = axis; L(ang, q.inputs["Angle"]); return q.outputs[0]
    sx = n("ShaderNodeSeparateXYZ"); L(pos.outputs[0], sx.inputs[0]); fl = n("ShaderNodeMapRange", interpolation_type="SMOOTHERSTEP"); ab = n("ShaderNodeMath", operation="ABSOLUTE"); ad = n("ShaderNodeMath", operation="ADD"); L(sx.outputs[1], ad.inputs[0]); ad.inputs[1].default_value = .12; L(ad.outputs[0], ab.inputs[0]); L(ab.outputs[0], fl.inputs[0])
    for i, v in ((1, .55), (2, 0.0), (3, 0.0), (4, 1.0)): fl.inputs[i].default_value = v
    br = mul(fl.outputs[0], gi.outputs["Breath"]); cb = n("ShaderNodeCombineXYZ"); L(mul(sx.outputs[0], br), cb.inputs[0]); L(mul(br, .05), cb.inputs[2]); p = n("ShaderNodeVectorMath", operation="ADD"); L(pos.outputs[0], p.inputs[0]); L(cb.outputs[0], p.inputs[1])
    v = rot(p.outputs[0], tuple(float(x) for x in bend(np.array([[.078, .655, 1.115]]), rigid=True)[0]), (.2, .9, .3), mul(at[1].outputs[0], gi.outputs["Ear"]))
    v = rot(v, (0, .40, 1.08), (0, 0, 1), mul(at[0].outputs[0], gi.outputs["Yaw"])); v = rot(v, (0, .40, 1.08), (1, 0, 0), mul(at[0].outputs[0], gi.outputs["Pitch"]))
    sp = n("GeometryNodeSetPosition"); L(gi.outputs[0], sp.inputs[0]); L(v, sp.inputs["Position"]); L(sp.outputs[0], go.inputs[0]); return g
def fattr(o, name, w): a = o.data.attributes.new(name, "FLOAT", "POINT"); a.data.foreach_set("value", np.asarray(w, np.float32).ravel())
SLOPE = -.2
def shear(P): P = np.array(P, float); P[..., 2] += SLOPE * P[..., 1]; return P
def ring(bvh, c, nrm, off, n=72, up=(0, 0, 1), top=None):
    """closed loop round the body in a plane, laid on the coat"""
    c = np.array(c, float); nrm = np.array(nrm, float); nrm /= np.linalg.norm(nrm); u = np.array(up, float); u -= nrm * (u @ nrm); u /= np.linalg.norm(u); w = np.cross(nrm, u); r = []
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        d = u * np.cos(a) + w * np.sin(a); h = bvh.ray_cast(Vector(c + d * .7), Vector(-d), .7); r.append((np.array(h[0]) - c) @ d if h[0] else np.nan)
    r = np.array(r); ok = ~np.isnan(r); r = np.interp(np.arange(n), np.arange(n)[ok], r[ok], period=n); k = np.exp(-.5 * (np.arange(-6, 7) / 2.2) ** 2); k /= k.sum(); r = np.convolve(np.r_[r[-6:], r, r[:6]], k, "valid") + off; a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return c + r[:, None] * (u * np.cos(a)[:, None] + w * np.sin(a)[:, None]), nrm
def band(P, wdir, width, thick, closed=True):
    """flat strap along P; wdir = direction of its width"""
    n = len(P); T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; W = np.broadcast_to(np.asarray(wdir, float), P.shape); W = W - T * (W * T).sum(1)[:, None]; W /= np.linalg.norm(W, axis=1)[:, None]; Nn = np.cross(T, W)
    prof = [(-1, 0), (-.96, .5), (-.8, 1), (.8, 1), (.96, .5), (1, 0), (.96, -.5), (-.96, -.5)]; V = np.concatenate([P + W * (a * width / 2) + Nn * (b * thick / 2) for a, b in prof]); m = len(prof); F = []
    i = np.arange(n if closed else n - 1); j = (i + 1) % n
    for k in range(m): l = (k + 1) % m; F.append(np.stack([k * n + i, k * n + j, l * n + j, l * n + i], 1))
    return V, np.vstack(F)
def bell_mesh(r=.024):
    v = Vol((-.034,) * 3, (.034,) * 3, .0011); v.ell((0, 0, 0), (r, r, r * .97)); q = Vol((-.034,) * 3, (.034,) * 3, .0011); q.ell((0, 0, 0), (r * .9, r * .9, r * .87)); X, Y, Z = np.meshgrid(*[v.lo[i] + v.v * np.arange(v.n[i]) for i in range(3)], indexing="ij")
    slit = np.minimum(np.maximum(np.abs(X) - .0018, Z - .004), np.maximum(np.abs(Y) - .0018, Z - .004)); rim = np.sqrt((np.hypot(X, Y) - r) ** 2 + (Z - .002) ** 2) - .0022; lug = np.sqrt((np.hypot(Y, Z - r - .003) - .005) ** 2 + X ** 2) - .0017
    v.f = np.maximum(np.maximum(v.f, -q.f), -slit.astype(np.float32)); v.f = np.minimum(np.minimum(v.f, rim), lug).astype(np.float32); return v.mesh()
def head_w(P): return ss(.34, .72, np.asarray(P)[:, 1])
def data():
    f = HERE + "tmp/body.npz"
    if not os.path.exists(f): X, F, col = body(); np.savez(f, X=X, F=F, col=col)
    d = np.load(f); a = HERE + "tmp/antlers.npz"
    if not os.path.exists(a): A = [antlers(k) for k in range(4)]; np.savez(a, **{f"P{k}": q[0] for k, q in enumerate(A)}, **{f"Q{k}": q[1] for k, q in enumerate(A)})
    return d["X"], d["F"], d["col"], np.load(a)
def make(c, place, M, hairs=(70000, 40000, 26000, 18000)):
    """place: list of (x, y, z, heading, pair, seed). Returns list of dicts with the empty and all modifiers"""
    X, F, col, A = data(); up = X[:, 2] > .95; lum = col.mean(1); y = X[:, 1]
    # the photo is projected from the side and smears on the back: calm it there
    nr = normals(X, F); t = ss(.45, .85, nr[:, 2]) * ss(.9, 1.05, X[:, 2]); yy = np.linspace(-.9, .75, 34); side_ = (np.abs(nr[:, 2]) < .5) & (X[:, 2] > .95); prof = np.stack([[np.median(col[side_ & (abs(y - q) < .07)][:, k]) if (side_ & (abs(y - q) < .07)).any() else .1 for q in yy] for k in range(3)], 1); tp = np.stack([np.interp(y, yy, prof[:, k]) for k in range(3)], 1) * .8; col = col * (1 - t[:, None]) + tp * t[:, None]
    from mathutils.kdtree import KDTree; Xs, Fs3 = thin(X, F, .40); kd = KDTree(len(X)); [kd.insert(p, i) for i, p in enumerate(X)]; kd.balance(); near = np.array([kd.find(p)[1] for p in Xs])      # skin under the fur
    poses = {}; out = []; E_ = ears(); bm_ = bell_mesh(); bme = None
    for i, (x, yy_, z, head, pair, seed) in enumerate(place):
        kn = seed % 3; upa, dn = [(.38, .30), (.22, .20), (.52, .42)][kn]
        if kn not in poses:
            Y = bend(X, upa, dn); poses[kn] = dict(Y=Y, bvh=BVHTree.FromPolygons([Vector(p) for p in Y], [tuple(map(int, f)) for f in F]))
        Y, bvh = poses[kn]["Y"], poses[kn]["bvh"]; e = bpy.data.objects.new(f"deer {i}", None); c.objects.link(e); e.location = (x, yy_, z); e.rotation_euler = (0, 0, head); D = dict(e=e, mods=[], objs=[], pair=pair, seed=seed, col=[])
        def add(o, w, mod=True, ear=None):
            fattr(o, "hw", w); o.parent = e; D["objs"].append(o)
            if ear is not None: fattr(o, "ear", ear)
            if mod: m = o.modifiers.new("pose", "NODES"); m.node_group = pose_group(); D["mods"].append(m)
            return o
        g = np.random.default_rng(seed); tone = g.uniform(.6, 1.15) * np.array([1, g.uniform(.92, 1.04), g.uniform(.85, 1.05)]); cc = np.clip(col * tone, .004, .9); o = quads(f"deer {i} body", shear(bend(Xs, upa, dn)), Fs3, c, M["skin"]); color_attr(o, cc[near]); add(o, head_w(Xs))
        n = hairs[pair]; Q, r, C = fur(X, F, cc, n, seed + 10); w = np.repeat(head_w(Q[:, 0])[:, None], Q.shape[1], 1); Qb = bend(Q.reshape(-1, 3), upa, dn).reshape(Q.shape); add(curves(f"deer {i} coat", shear(Qb).astype(np.float32), r * (70000 / n) ** .5 * 1.25, C, c, M["hair"]), w)
        P, q = A[f"P{seed % 4}"], A[f"Q{seed % 4}"]; f_ = g.uniform(.84, 1.02); b0 = np.array([0, .705, 1.15]); P = (P - b0) * (f_, f_, f_) + b0; add(quads(f"deer {i} antlers", shear(bend(P, upa, dn, True)), q, c, M["antler"]), np.ones(len(P)))
        eo = quads(f"deer {i} ears", shear(bend(E_[0], upa, dn, True)), E_[1], c, M["skin"]); color_attr(eo, np.tile([.10, .07, .05], (len(E_[0]), 1))); add(eo, np.ones(len(E_[0])), ear=(E_[0][:, 0] > 0).astype(float))
        # harness
        V, Fs, n0 = [], [], 0
        def put(a):
            nonlocal n0
            V.append(a[0]); Fs.append(a[1] + n0); n0 += len(a[0])
        rg, nv = ring(bvh, (0, .13, .92), (0, 1, .10), .020); put(band(rg, nv, .062, .008)); gir = rg
        rc, nc = ring(bvh, (0, .36, 1.02), (0, .86, .50), .026); put(band(rc, nc, .075, .030)); 
        br, nb = ring(bvh, bend(np.array([[0, .72, 1.05]]), upa, dn, True)[0], bend(np.array([[0, 1.0, .85]]), upa, dn, True)[0] - bend(np.array([[0, .5, .85]]), upa, dn, True)[0], .012, 40); hb = len(V); put(band(br, nb, .022, .005))
        ys = np.linspace(-.62, .30, 26); sp_ = np.array([(0, a, (bvh.ray_cast(Vector((0, a, 2)), Vector((0, 0, -1)))[0] or Vector((0, a, 1.1))).z + .022) for a in ys]); put(band(sp_, (1, 0, 0), .036, .007, False)); tr = []
        for sd in (1, -1):
            pt = [(sd * .27, .30, .93)]; 
            for a in (.13, -.1, -.35, -.6): h = bvh.ray_cast(Vector((sd * 1, a, .86)), Vector((-sd, 0, 0)))[0]; pt.append(((h.x if h else sd * .25) + sd * .024, a, .86 - .02 * (a < 0)))
            pt.append((sd * .27, -1.05, .80)); put(band(spline(pt, 40), (0, 0, 1), .034, .008, False))
        HV = np.vstack(V); hw = np.zeros(len(HV)); k0 = sum(len(q) for q in V[:hb]); hw[k0:k0 + len(V[hb])] = 1; k1 = sum(len(q) for q in V[:1]); hw[k1:k1 + len(V[1])] = head_w(V[1]) * .5; add(quads(f"deer {i} harness", shear(HV), np.vstack(Fs), c, M["leather"]), hw)
        if bme is None:
            q = quads("bell", bm_[0], bm_[1], c, M["brass"]); bme = q.data; bpy.data.objects.remove(q)
        for rr, idx in ((gir, (-9, -4, 0, 4, 9)), (rc, (-12, -8, -4, 0, 4, 8, 12))):
            ct = rr.mean(0)
            for k in idx:
                p = rr[k % 72]; d = p - ct; d /= np.linalg.norm(d); b = bpy.data.objects.new(f"deer {i} bell", bme); c.objects.link(b); b.parent = e; b.location = shear(p + d * .026 + np.array([0, .0, 0])); b.rotation_euler = (g.uniform(-.3, .3), math.atan2(d[0], max(d[2], .2)) * .8 + g.uniform(-.2, .2), g.uniform(0, 3))
        # short rein from the bridle to the collar: moves with the head; and the way a long rein takes over this animal's own back
        back = []
        for j, k in enumerate((-9, 9)):
            A_, B_ = br[(-10, 10)[j]], rc[k] + (0, 0, .03); q = spline([A_, A_ * .5 + B_ * .5 + np.array([np.sign(B_[0]) * .05, 0, -.03]), B_], 40); V_, F_ = band(q, (1, 0, 0), .016, .0035, False); w_ = np.tile(np.linspace(1, float(head_w(rc[k][None])[0]) * .5, 40) ** 1.0, len(V_) // 40); add(quads(f"deer {i} short rein {j}", shear(V_), F_, c, M["leather"]), w_); x0 = B_[0]; bk = []
            for a in (.10, -.10, -.32, -.54, -.70): h = bvh.ray_cast(Vector((x0 * .8, a, 2)), Vector((0, 0, -1)))[0]; bk.append(shear(np.array([x0 * .8, a, (h.z if h else 1.0) + .040 + .022 * (a < -.5)])))
            back.append(bk)
        D["back"] = back; D.update(collar=[shear(rc[k] + (0, 0, .03)) for k in (-9, 9)], bit=[shear(br[k]) for k in (-10, 10)], top=float(Y[:, 2].max())); out.append(D)
    return out
def alive(D):
    """breath, ear, head: smooth curves from 42 s to the end, written every third picture"""
    mid = {i.name: i.identifier for i in pose_group().interface.items_tree if i.in_out == "INPUT"}
    for k, d in enumerate(D):
        g = np.random.default_rng(100 + d["seed"]); t = np.arange(42, 56.2, .05); T = g.uniform(2.9, 3.7); ph = g.uniform(0, T); d["T"], d["ph"] = T, ph; br = .028 * (.5 - .5 * np.cos(2 * np.pi * ((t + ph) / T) ** 1.0))
        yaw = .05 * np.sin(t * .37 + g.uniform(0, 6)) + .03 * np.sin(t * .83 + g.uniform(0, 6)); pit = .035 * np.sin(t * .51 + g.uniform(0, 6)); ear = np.zeros_like(t)
        if k == d.get("turner", -1): yaw += -.50 * ss(47.4, 49.6, t) + .12 * ss(50.8, 52.4, t); pit += .10 * ss(47.6, 49.4, t)
        qs = [q for q in g.uniform(43, 55.5, 4) if q < 48.7] + ([49.75] if k == d.get('turner', -1) else [])       # the last pictures are quiet: one ear only
        for q in qs:
            ear += .75 * np.exp(-((t - q) / .10) ** 2) + .45 * np.exp(-((t - q - .28) / .09) ** 2)
        d["yaw"] = (t, yaw)
        for m in d["mods"]:
            for nme, v in (("Breath", br), ("Yaw", yaw), ("Pitch", pit), ("Ear", ear)):
                p = f'.{mid[nme]}.value'; q = getattr(m.properties.inputs, mid[nme]); q.value = float(v[0]); q.keyframe_insert("value", frame=int(t[0] * 60)); fc = [f for f in fcurves(m.id_data) if f.data_path.endswith(p)][0]; fc.keyframe_points.add(len(t) - 1); co = np.empty(len(t) * 2, np.float32); co[0::2] = np.round(t * 60); co[1::2] = v; fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(t)); fc.update()
def fcurves(o):
    a = o.animation_data.action
    try: return a.layers[0].strips[0].channelbag(o.animation_data.action_slot).fcurves
    except Exception: return a.fcurves
if __name__ == "__main__":
    s = clean(); np.random.seed(1); X, F, col = body(); np.savez(HERE + "tmp/body.npz", X=X, F=F, col=col); print(X.min(0), X.max(0), len(X))
    A = [antlers(k) for k in range(4)]; np.savez(HERE + "tmp/antlers.npz", **{f"P{k}": a[0] for k, a in enumerate(A)}, **{f"Q{k}": a[1] for k, a in enumerate(A)}); print([len(a[0]) for a in A])
    c = coll("T"); M = mats(); Y = bend(X); o = quads("deer", Y, F, c, M["skin"]); color_attr(o, col)
    Q, r, C = fur(X, F, col, 60000, 3); Q = bend(Q.reshape(-1, 3)).reshape(Q.shape); curves("fur", Q, r * 1.3, C, c, M["hair"]); quads("antlers", bend(A[0][0], rigid=True), A[0][1], c, M["antler"]); E_ = ears(); eo = quads("ears", bend(E_[0], rigid=True), E_[1], c, M["skin"]); color_attr(eo, np.tile([.12, .08, .06], (len(E_[0]), 1)))
    cycles(s, 48, False); s.render.resolution_x = 760; s.render.resolution_y = 640; w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.4, .45, .55, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .5
    lamp("sun", s.collection, (0, 0, 5), 3.0, kind="SUN").rotation_euler = (.7, -.5, 0); d = bpy.data.cameras.new("c"); d.type = "ORTHO"; d.ortho_scale = 3.0; cam = bpy.data.objects.new("c", d); s.collection.objects.link(cam); s.camera = cam
    for k, v in dict(side=(1, 0, .05), back=(.1, -1, .35), q=(.8, -.8, .6)).items():
        v = Vector(v).normalized(); cam.location = Vector((0, .1, 1.15)) + v * 8; cam.rotation_euler = v.to_track_quat("Z", "Y").to_euler(); s.render.filepath = HERE + f"tmp/deer_{k}.png"; bpy.ops.render.render(write_still=True)
