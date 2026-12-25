"""Hold Still: a real 3D fire simulation (Blender's own gas solver), seen from the side and saved as a sheet of moving pictures.
blender -b -P src/fire_sim.py -- n=1 seed=1 res=96 wide=1.6 deep=.8 tall=2.4 frames=64 pre=40 out=/root/work/holdstill/share/fire_1
Sheet: 8 x 8 pictures. R = glowing gas along the line of sight, G = smoke along the line of sight, B = heat of the glowing gas (0..1). Loops: the last pictures melt into the ones before the first."""
import bpy, sys, os, math, time, numpy as np
K = dict(seed=1, res=96, wide=1.6, deep=.8, tall=2.4, frames=64, pre=40, blend=16, out="out/fire_1", burn=.75, vort=.5, fuel=1.0, flow=.0, temp=2.2, ign=1.35, alpha=1., beta=1.2, patch=.5, fps=30., tscale=1., cw=192, ch=288, threads=12, smoke=.6, fv=.35)
for a in sys.argv[sys.argv.index("--") + 1:]: n, v = a.split("=", 1); K[n] = type(K[n])(v)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = int(K["fps"]); N = K["pre"] + K["frames"] + K["blend"]; S.frame_start, S.frame_end = 1, N; S.render.threads_mode = "FIXED"; S.render.threads = K["threads"]
g = np.random.default_rng(K["seed"]); w, d, h = K["wide"], K["deep"], K["tall"]


def box(name, lo, hi):
    V = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]; F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; m = bpy.data.meshes.new(name); m.from_pydata(V, [], F); o = bpy.data.objects.new(name, m); S.collection.objects.link(o); return o


D = box("domain", (-w / 2, -d / 2, 0), (w / 2, d / 2, h)); D.modifiers.new("f", "FLUID").fluid_type = "DOMAIN"; s = D.modifiers["f"].domain_settings; s.domain_type = "GAS"; s.resolution_max = K["res"]; s.use_adaptive_domain = False; s.cache_type = "REPLAY"; s.cache_frame_start, s.cache_frame_end = 1, N; s.cache_directory = f"/tmp/hs_fire_{K['seed']}_{os.getpid()}"
s.alpha, s.beta, s.vorticity, s.burning_rate, s.flame_smoke, s.flame_vorticity, s.flame_ignition, s.flame_max_temp, s.time_scale = K["alpha"], K["beta"], K["vort"], K["burn"], K["smoke"], K["fv"], K["ign"], K["temp"], K["tscale"]; s.use_dissolve_smoke = True; s.dissolve_speed = 22; s.use_dissolve_smoke_log = True; s.use_adaptive_timesteps = True; s.cfl_condition = 3.; s.timesteps_max = 4
for side in ("front", "back", "left", "right", "top", "bottom"): setattr(s, f"use_collision_border_{side}", side == "bottom")
# burning litter: a handful of low, uneven patches whose fuel comes and goes
V, F = [], []
for i in range(9):
    x, y = g.uniform(-.5, .5) * w * K["patch"], g.uniform(-.5, .5) * d * .55; r = g.uniform(.05, .13) * w * K["patch"] * 1.6; k = 9; a = np.arange(k) / k * 2 * np.pi; rr = r * g.uniform(.6, 1.25, k); b = len(V)
    for z in (.015, .015 + .035 * h / 2.4): V += [(x + math.cos(q) * u, y + math.sin(q) * u * .8, z) for q, u in zip(a, rr)]
    F += [tuple(range(b, b + k))[::-1], tuple(range(b + k, b + 2 * k))] + [(b + j, b + (j + 1) % k, b + k + (j + 1) % k, b + k + j) for j in range(k)]
m = bpy.data.meshes.new("litter"); m.from_pydata(V, [], F); L = bpy.data.objects.new("litter", m); S.collection.objects.link(L); L.modifiers.new("f", "FLUID").fluid_type = "FLOW"; q = L.modifiers["f"].flow_settings; q.flow_type = "FIRE"; q.flow_behavior = "INFLOW"; q.fuel_amount = K["fuel"]; q.surface_distance = 1.0; q.volume_density = 1.; q.subframes = 1; q.temperature = 1.
t = bpy.data.textures.new("gusts", "CLOUDS"); t.noise_scale = .16 * w; t.noise_depth = 2; t.contrast = 2.4; t.intensity = 1.05; q.use_texture = True; q.noise_texture = t; q.texture_map_type = "AUTO"; q.texture_size = 1.; q.texture_offset = 0.; q.keyframe_insert("texture_offset", frame=1); q.texture_offset = N * .10; q.keyframe_insert("texture_offset", frame=N)
P = []; t0 = time.time()
for f in range(1, N + 1):
    S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = D.evaluated_get(dg).modifiers["f"].domain_settings; r = tuple(e.domain_resolution)
    if f <= K["pre"]: continue
    n = r[0] * r[1] * r[2]; a = np.empty(n, np.float32); fl = e.flame_grid
    if len(fl) != n: print("no flame at", f, len(fl), r); continue
    fl.foreach_get(a); fire = a.reshape(r[2], r[1], r[0]).copy(); de = e.density_grid; de.foreach_get(a); soot = a.reshape(r[2], r[1], r[0]).copy(); te = e.temperature_grid; te.foreach_get(a); heat = a.reshape(r[2], r[1], r[0]).copy()
    dx = w / r[0]; P.append((fire.sum(1) * dx, soot.sum(1) * dx, (fire * heat).sum(1) / np.maximum(fire.sum(1), 1e-6)))
    if f % 16 == 0: k = P[-1][0]; z = np.where(k.max(1) > .02)[0]; print(f"{f} {time.time() - t0:.0f} s flame top {(z.max() + 1) * h / r[2] if len(z) else 0:.2f} m, brightest {k.max():.3f}, smoke {P[-1][1].max():.2f}, heat {P[-1][2].max():.2f}", flush=True)
P = np.array(P, np.float32); n, b = K["frames"], K["blend"]; Q = P[b:b + n].copy(); u = (np.arange(b) + 1) / (b + 1)
for i in range(b): Q[n - b + i] = Q[n - b + i] * (1 - u[i]) + P[i] * u[i]                # last pictures melt into the ones before the first
os.makedirs(os.path.dirname(os.path.abspath(K["out"])), exist_ok=True); np.savez_compressed(K["out"] + ".npz", Q=Q.astype(np.float16), wide=w, tall=h, fps=K["fps"]); print("saved", K["out"], Q.shape, round(time.time() - t0), "s")
import shutil; shutil.rmtree(s.cache_directory, ignore_errors=True)
# contact sheet to look at
hh, ww = Q.shape[2:]; pick = np.linspace(0, n - 1, 12).astype(int); rows = []
for j in range(2): rows.append(np.concatenate([Q[i][:, ::-1] if False else Q[i][:, :] for i in pick[j * 6:j * 6 + 6]], 2))
I = np.concatenate(rows[::-1], 1); f, sm_, he = I; e = 1 - np.exp(-f * 9.); col = np.stack([e, e ** 1.9 * .62, e ** 4.2 * .30], -1) * 1.0; bgc = np.exp(-sm_ * .5)[..., None] * .05 + .0; A = np.clip(np.maximum(col, 0) + bgc * (1 - e[..., None]), 0, 1) ** (1 / 2.2); im = bpy.data.images.new("c", A.shape[1], A.shape[0]); im.pixels.foreach_set(np.concatenate([A, np.ones(A.shape[:2] + (1,), np.float32)], -1).astype(np.float32).ravel()); im.filepath_raw = os.path.abspath("out/fire_look_%d.png" % K["seed"]); im.file_format = "PNG"; os.makedirs("out", exist_ok=True); im.save()
