"""wt30_surf.py: the big puddle's surface and its foam in Blender (data from wt30_pud.py); used by wt30.py.  p = Puddle(col); p.pose(n)   n = film picture"""
import bpy, os, numpy as np, sys; sys.path.insert(0, "/root/collie/work"); import course10 as C
DD = os.environ.get("WTD", "/root/collie/cache/wt30") + "/"
def surface_mat():
    from wt30 import Nt
    t = Nt("wt30_puddle"); M = t.M; dep = t.at("dep").outputs["Fac"]; mud = t.at("mud").outputs["Fac"]; pos = t.at("sl").outputs["Vector"]; h = None; t.waves = []
    for sc, dt, hz, am in ((33., 2., 5., .0030), (90., 2., 8., .00095)):
        z = t.n("TexNoise", noise_dimensions="4D"); z.inputs["Scale"].default_value = sc; z.inputs["Detail"].default_value = dt; t.put(pos, z.inputs["Vector"]); t.waves.append((z, hz / sc)); a = M("MULTIPLY", z.outputs[0], M("MULTIPLY", M("MULTIPLY_ADD", mud, 1.0, .07), am)); h = a if h is None else M("ADD", h, a)
    bu = t.n("Bump"); bu.inputs["Strength"].default_value = 1.; bu.inputs["Distance"].default_value = 1.; t.put(h, bu.inputs["Height"]); nr = bu.outputs[0]; c = t.mixc(mud, (.0110, .0082, .0054, 1), (.056, .0415, .0275, 1))
    op = M("SUBTRACT", 1., M("EXPONENT", M("DIVIDE", M("MAXIMUM", dep, 0.), M("MULTIPLY_ADD", mud, .010, -.018)))); tr = t.sh("BsdfTransparent", (.90, .85, .76, 1)); body = t.mix(op, tr, t.sh("BsdfDiffuse", c, None, nr)); gl_ = t.n("BsdfGlossy"); t.put(nr, gl_.inputs["Normal"]); t.put(M("MULTIPLY_ADD", M("POWER", mud, .8), .36, .012), gl_.inputs["Roughness"]); t.put(t.mixc(mud, (1, 1, 1, 1), (.72, .72, .72, 1)), gl_.inputs["Color"]); gl = gl_.outputs[0]; fr = t.n("Fresnel"); fr.inputs["IOR"].default_value = 1.333; t.put(nr, fr.inputs["Normal"]); t.put(t.mix(fr.outputs[0], body, gl), t.out.inputs[0]); return t
def foam_mat():
    """a bubble: a thin skin, clear in the middle, bright round the rim, a little brown"""
    from wt30 import Nt
    t = Nt("wt30_foam"); lw = t.n("LayerWeight"); lw.inputs["Blend"].default_value = .5; e = t.M("POWER", lw.outputs["Facing"], 2.2); fr = t.n("Fresnel"); fr.inputs["IOR"].default_value = 1.333; milk = t.sh("BsdfDiffuse", (.105, .080, .055, 1)); a = t.mix(t.M("MULTIPLY_ADD", e, .62, .07), t.sh("BsdfTransparent", (.97, .95, .92, 1)), milk); t.put(t.mix(t.M("MULTIPLY", fr.outputs[0], .55, clamp=True), a, t.sh("BsdfGlossy", (1, 1, 1, 1), .0)), t.out.inputs[0]); return t.m
class Puddle:
    def __init__(s, col):
        z = np.load(DD + "pud.npz"); s.H, s.M = np.load(DD + "pud_h.npy", mmap_mode="r"), np.load(DD + "pud_m.npy", mmap_mode="r"); s.n0, s.B, g = int(z["n0"]), z["bub"], z["ground"]; nx, ny = g.shape; s.sh = (nx, ny); S, L = np.meshgrid(107.2 + .01 * np.arange(nx), -1.25 + .01 * np.arange(ny), indexing="ij"); P = C.at(S.ravel(), L.ravel()); P[:, 2] = float(z["z"]); s.zw = float(z["z"]); keep = g < .030; i = np.arange(nx * ny).reshape(nx, ny); k = keep[:-1, :-1] & keep[:-1, 1:] & keep[1:, 1:] & keep[1:, :-1]; f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)[k]; us, iv = np.unique(f, return_inverse=True); f = iv.reshape(-1, 4).astype(np.int32); s.us = us; s.P = P[us].astype(np.float32); s.soft = np.clip((.016 - g.ravel()[us]) / .034, 0, 1); me = bpy.data.meshes.new("wt30_puddle"); me.vertices.add(len(us)); me.loops.add(f.size); me.polygons.add(len(f)); me.vertices.foreach_set("co", s.P.ravel()); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32)); me.update(); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); s.t = surface_mat(); me.materials.append(s.t.m)
        from wt30 import attr
        s.attr = attr; attr(me, "dep", "FLOAT", -g.ravel()[us]); attr(me, "sl", "FLOAT_VECTOR", np.stack([L.ravel()[us], S.ravel()[us] - 107, 0 * us], 1)); attr(me, "mud", "FLOAT", 0. * us); s.me = me; s.o = bpy.data.objects.new("wt30_puddle", me); col.objects.link(s.o)
        s.pc = bpy.data.pointclouds.new("wt30_foam"); s.f = bpy.data.objects.new("wt30_foam", s.pc); s.pc.materials.append(foam_mat()); col.objects.link(s.f); s.f.visible_shadow = False; s.m = 0; a = C.at(np.array([112.])); s.org = a[0]; h = float(np.interp(112., C.S, C.theta)); s.fw, s.rt = np.array([-np.sin(h), np.cos(h)]), np.array([np.cos(h), np.sin(h)])
    def pose(s, n):
        near = 480 <= n <= 1030; s.o.hide_render = not near; s.f.hide_render = not near
        if not near: return
        i = int(np.clip(n - s.n0, 0, len(s.H) - 1)); H = np.asarray(s.H[i], np.float32); q = s.P.copy(); q[:, 2] += H.ravel()[s.us] * s.soft; s.me.vertices.foreach_set("co", q.ravel()); s.attr(s.me, "mud", "FLOAT", np.asarray(s.M[i], np.float32).ravel()[s.us] / 255); s.me.update(); s.o.update_tag(); t = float(C.tau[2 * n])
        for z, k in s.t.waves: z.inputs["W"].default_value = t * k
        B = s.B; a = t - B[:, 0]; on = (a > 0) & (a < B[:, 5]); B, a = B[on], a[on]; m = len(B); s.f.hide_render = m == 0
        if not m: return
        l = B[:, 2] + B[:, 3] * .45 * (1 - np.exp(-a / .45)); u = np.clip((B[:, 1] - 107.2) / .01, 0, s.sh[0] - 1.01); v = np.clip((l + 1.25) / .01, 0, s.sh[1] - 1.01); iu, iv = u.astype(int), v.astype(int); fu, fv = u - iu, v - iv; h = (H[iu, iv] * (1 - fv) + H[iu, iv + 1] * fv) * (1 - fu) + (H[iu + 1, iv] * (1 - fv) + H[iu + 1, iv + 1] * fv) * fu; r = B[:, 4] * np.minimum(1, a / .03); d = B[:, 1] - 112; P = np.stack([s.org[0] + d * s.fw[0] + l * s.rt[0], s.org[1] + d * s.fw[1] + l * s.rt[1], s.zw + h - .25 * r], 1)
        if m != s.m: s.pc.resize(m); s.m = m
        s.attr(s.pc, "position", "FLOAT_VECTOR", P); s.attr(s.pc, "radius", "FLOAT", r); s.pc.update_tag(); s.f.update_tag()
