"""when do wagon, team and troopers of 1903 come into the picture? folk_t22.py -- first last step   (real meshes and their shadows through the film's camera, T_WAGON opened)"""
import bpy, sys, os, math, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, film, ground, light, folk_lib as L, things, folk
a = [float(x) for x in sys.argv[sys.argv.index("--") + 1:]]; S = L.new(); S.render.fps = 60; things.T_WAGON = (a[0] - .1, 27.0); asp = 9 / 16
for t in np.arange(a[0], a[1] + 1e-6, a[2]):
    things.wagon(t); folk.wagon(t); S.frame_set(1); dg = bpy.context.evaluated_depsgraph_get(); at, yaw, pitch, lens = film.camera(t); y, p = math.radians(yaw), math.radians(pitch); f = np.array([math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)]); r = np.array([math.cos(y), -math.sin(y), 0]); u = np.cross(r, f); q = light.at(t); az, el = math.radians(q["az"]), math.radians(q["el"]); sun = np.array([math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)]); out = []
    V = []
    for o in S.objects:
        c = o.users_collection[0]
        if o.type != "MESH" or o.hide_render or c.hide_render or not o.name.startswith(("folk03", "wagon", "folky", "folk_y", "y1903")): continue
        v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); M = np.array(o.evaluated_get(dg).matrix_world); V.append((o.name, v.reshape(-1, 3)[::5] @ M[:3, :3].T + M[:3, 3]))
    for E in ([0.] if len(a) < 4 else a[3:]):
        out = []; X_ = -9.
        for n, v0 in V:
            d_ = np.stack([np.ones(len(v0)), .068 * v0[:, 1], 0 * v0[:, 1]], 1); v = v0 + E * d_ / np.linalg.norm(d_, axis=1)[:, None]; w = v - sun * ((v[:, 2] - ground.height(v[:, 0], v[:, 1])) / sun[2])[:, None]; R = []
            for k in (v, w): d = k - at; z = d @ f; X, Y = d @ r / np.maximum(z, 1e-6) * lens / 18, d @ u / np.maximum(z, 1e-6) * lens / 18; m = (z > .02) & (abs(X) < 1.) & (abs(Y) < asp); R.append((m.mean(), X[m].max() if m.any() else -9.))
            if R[0][0] > 0 or R[1][0] > 0: out.append((n, *(round(float(x), 2) for q_ in R for x in q_)))
        print("t %.3f offset %.2f" % (t, E), "in the picture", len(out), "(share, farthest in; the same for the shadow)", sorted(out, key=lambda x: -x[1])[:3], "shadows", sorted(out, key=lambda x: -x[3])[:2], flush=True)
