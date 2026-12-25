"""moving look at the growth: green.crown + green.place for many seconds of the film.  -- t=3.5,3.8 | from=3.5 to=11.5 fps=12  w= h= spp= out=ride  under=1"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from green_bpy import *
import film, green, look, land, time
if 'trunk' in sys.argv[-1] or any(a.startswith('trunk') for a in sys.argv): import trunk
A = argv(); clean(); T = [float(x) for x in A['t'].split(',')] if 't' in A else [float(x) for x in np.arange(float(A['from']), float(A['to']), 1 / float(A.get('fps', 12)))]; W, H = int(A.get('w', 640)), int(A.get('h', 360)); far = float(A.get('far', 900)); t0 = time.time(); os.makedirs('out/' + A.get('out', 'ride'), exist_ok=True)
S = bpy.context.scene; look.start(res=(W, H), spp=int(A.get('spp', 32)), noise=.03, mist=(0., 4000.)); look.sky(az=float(A.get('sun', 168)), el=float(A.get('el', 48))); land.near('duff', eye=(0, 0), step=.012, r0=.002)
if 'fast' in A: S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 2; pass
G0 = bpy.data.objects['lead_ground'].data; V0 = np.empty(len(G0.vertices) * 3, np.float32); G0.vertices.foreach_get('co', V0); V0 = V0.reshape(-1, 3); R0 = np.hypot(V0[:, 0], V0[:, 1]); HI = float(A.get('near', 30)) > 0; S.render.use_persistent_data = 'persist' in A; green.library(hi=HI); print('ready', round(time.time() - t0, 1), flush=True)
for t in T:
    a = time.time(); V = V0.copy(); V[:, 2] *= 1 - (1 - green.smooth(-172, -150, film.year(t))) * (1 - green.smooth(.8, 7., R0)); G0.vertices.foreach_set('co', V.ravel()); G0.update(); eye, yaw, pit, lens = film.camera(t); y = film.year(t); green.crown(y, t, detail=int(A.get('d', 1)), stem='trunk' not in A or t < 9)
    if 'trunk' in A and t >= 9: trunk.film_build(y, eye, lens, W)
    if t > 3.4 or 'under' not in A: green.place(y, tuple(eye), near=float(A.get('near', 30)), far=far, t=t, hi=HI)
    if 'under' in A: green.under(y, tuple(eye), t=t)
    if 'beast' in A: import beasts; beasts.film(t)
    if 'seed' in A:
        import seed_film; seed_film.film_(t); [setattr(o, 'hide_render', True) for o, *_ in seed_film.C.get('lamps', [])]
    p, q = np.radians(yaw), np.radians(pit); look.camera(tuple(eye), (eye[0] + np.sin(p) * np.cos(q) * 10, eye[1] + np.cos(p) * np.cos(q) * 10, eye[2] + np.sin(q) * 10), lens=lens, fstop=float(A['f']) if 'f' in A else None, focus=float(np.hypot(eye[0], eye[1])) - float(A.get('df', 0))); b = time.time(); look.render(os.path.abspath(f"out/{A.get('out', 'ride')}/{int(round(t * 1000)):05d}.exr")); print(f't {t:.2f} year {y:.1f} build {b - a:.2f} render {time.time() - b:.1f} main memory {__import__("resource").getrusage(0).ru_maxrss / 2 ** 20:.1f} GB', flush=True)
