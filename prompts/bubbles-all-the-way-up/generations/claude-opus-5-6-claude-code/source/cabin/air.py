"""What floats in the cabin's air: the dust of room/place.py (it passed for stars), a little more of it near the bubble, droplets that came off the suds, crumbs near the shelf. Where they are: out/cabin/air.npz (cabin/specks.py): nothing there ever comes near her, her hair or the wire.
They move in a few groups, each as one stiff body, all very slowly: that costs nothing."""
import bpy, math
import numpy as np
from mathutils import Vector, Quaternion
from world import ROOT
from kit import material
WAKE, END = 19.6, 28.3                                                                         # before that they are stars and stand still
def gone(t):
    """seconds of drift: it begins softly"""
    u = max(min(t, END) - WAKE, 0.); return u * u / 4 if u < 2 else u - 1
def cloud(name, P, r, m):
    pc = bpy.data.pointclouds.new(name); pc.resize(len(P)); pc.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel()); (pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", r.astype(np.float32)); pc.materials.append(m); o = bpy.data.objects.new(name, pc); bpy.context.scene.collection.objects.link(o); return o
def balls(name, P, r, m, sub=3, seed=None):
    """little meshes joined into one: round drops, or lumps when there is a seed"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub); s = bpy.context.object; me = s.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); f = np.empty(len(me.polygons) * 3, np.int32); me.polygons.foreach_get("vertices", f); f = f.reshape(-1, 3); bpy.data.objects.remove(s); bpy.data.meshes.remove(me); g = np.random.default_rng(seed or 0); V = []
    for p, q in zip(P, r):
        u = v
        if seed: k = g.normal(size=(6, 3)) * (1.5, 2.2, 1.8); h = 1 + .16 * np.sin(v @ k[0] * 1.6 + g.uniform(0, 6)) + .13 * np.sin(v @ k[1] * 2.3 + g.uniform(0, 6)) + .08 * np.sin(v @ k[2] * 4 + g.uniform(0, 6)); u = v * h[:, None] * g.uniform(.6, 1.2, 3)
        V.append(p + u * q)
    V = np.concatenate(V).astype(np.float32); F = np.concatenate([f + n * i for i in range(len(P))]); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.materials.append(m); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def path_of(k):
    """how group k goes: speed (m/s), axis, turn (radians a second). The room's air has one slow current, every group its own way in it"""
    g = np.random.default_rng(900 + k); v = np.array([.0011, -.0006, .0009]) + g.normal(0, .0016, 3); a = g.normal(size=3); return v, a / np.linalg.norm(a), math.radians(g.uniform(-.22, .22))
def where(P, k, t):
    """points P of group k at time t"""
    v, a, r = path_of(k); T = gone(t); th = r * T; c = P.mean(0) if len(P) else 0; q = P - c; return c + v * T + q * math.cos(th) + np.cross(a, q) * math.sin(th) + a * (q @ a)[:, None] * (1 - math.cos(th))
def air(st):
    import os
    f = f"{ROOT}/out/cabin/air.npz"
    if not os.path.exists(f): print("NOT THERE YET:", f); return
    Z = np.load(f); old = bpy.data.objects.get("dust")
    if old: bpy.data.objects.remove(old)
    m, g = material("dust"); x = g.add("ShaderNodeMixShader"); x.inputs[0].default_value = .22; g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfDiffuse", Color=(.9 / .22, .88 / .22, .84 / .22)), x.inputs[2]); g.out(x.outputs[0])            # as bright as solid dust in the light, but where no light falls on it it is hardly there instead of a black dot
    w, g = material("droplet"); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=(.97, .985, 1.), Roughness=0., IOR=1.33, Transmission_Weight=1.)); c, g = material("crumb"); g.out(g.shader("ShaderNodeBsdfDiffuse", Color=(.50, .33, .17), Roughness=.8))
    if st.t0 < 21.6 and len(Z["stay"]): cloud("dust that stays", Z["stay"], Z["stay_r"], m)     # those that would touch her: they stand still, and are gone when everything is far out of focus
    for k in range(int(Z["groups"])):
        for nm, mat, on in (("dust", m, True), ("near", m, st.t1 > 20.8), ("drop", w, True), ("crumb", c, st.t1 > 22.)):
            i = Z[nm + "_k"] == k
            if not on or not i.any(): continue
            P, r = Z[nm][i], Z[nm + "_r"][i]; mid = P.mean(0); o = cloud(f"{nm} {k}", P - mid, r, mat) if nm in ("dust", "near") else balls(f"{nm} {k}", P - mid, r, mat, 4 if nm == "drop" else 2, None if nm == "drop" else 7 + k)
            if nm == "drop": o.visible_diffuse = o.visible_shadow = False
            v, a, rt = path_of(k); o.rotation_mode = "QUATERNION"; at, turn = (lambda t: Vector(mid) + Vector(v) * gone(t)), (lambda t: Quaternion(Vector(a), rt * gone(t)))
            if st.t1 > WAKE and st.t0 < END: st.key(o, "location", at); st.key(o, "rotation_quaternion", turn)
            else: o.location, o.rotation_quaternion = at(st.t0), turn(st.t0)
