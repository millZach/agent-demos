"""Like stage.py, for a list of times: ... -P branch/shots.py -- branch <s,s,s> <w> <h> <samples> <out folder>"""
import sys; a = sys.argv[sys.argv.index('--') + 1:]; T = [float(x) for x in a[1].split(',')]; sys.argv = sys.argv[:sys.argv.index('--') + 1] + [a[0], '0', '1', '1', *a[2:6]]; H = '/root/work/insideyou/film'; sys.path.insert(0, H); s = open(H + '/stage.py').read(); r = 'range(math.ceil(t0 * FPS - 1e-6), math.floor(t1 * FPS + 1e-6) + 1, step)'; assert r in s; s = s.replace(r, repr([int(round(t * 24)) for t in T]))
import os, numpy as np                                               # VC="az,el,d,x,y,z[,aperture];...": try cameras, all at the time of the first number
if os.environ.get('VC'):
    import path; V = [[float(x) for x in v.split(',')] for v in os.environ['VC'].split(';')]; s = s.replace(repr([int(round(t * 24)) for t in T]), repr(list(range(len(V))))).replace("t = f / FPS; S.frame_set(f)", "t = %r; NOW[0] = f; S.frame_set(f)" % T[0]); NOW = [0]
    def camera(t): v = V[NOW[0]]; a, e, d = np.radians(v[0]), np.radians(v[1]), v[2]; X = np.array(v[3:6]); return dict(pos=X + d * np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]), target=X, up=(0, 0, 1), d=d, fov=path.FOV, aperture=v[6] if len(v) > 6 else .022)
    path.camera = camera
s = s.replace('sc.at(me, t); q = light(t)', "T1 = time.time(); sc.at(me, t); q = light(t); print('  LAY %.1f s' % (time.time() - T1), flush=True)")                                    # TIME
exec(compile(s, H + '/stage.py', 'exec'))