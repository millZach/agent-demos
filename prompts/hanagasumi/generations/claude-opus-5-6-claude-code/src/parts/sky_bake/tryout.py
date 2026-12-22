"""Tries sky colours and grades without Blender. Works with plain python3.
tryout.py sky out.jpg "az,el,lens;az,el,lens" key=value ...      the sky alone, with the same sums as sky.py
tryout.py grade out.jpg a.exr,b.exr key=value ...                 the view transform on linear pictures"""
import sys, os, re, math, numpy as np, PyOpenColorIO as ocio; from PIL import Image
root = os.getcwd(); here = os.path.join(root, 'src/parts/sky_bake'); src = open(os.path.join(root, 'src/parts/sky.py')).read(); P = eval(re.search(r'^P = (dict\(.*\))', src, re.M).group(1)); mode, out, what = sys.argv[1:4]
for q in sys.argv[4:]: k, v = q.split('=', 1); P[k] = v if k == 'look' else eval(v) if v[0] == '(' else tuple(map(float, v.split(','))) if ',' in v else float(v)
cfg = ocio.Config.CreateFromFile('/usr/share/blender/5.2/datafiles/colormanagement/config.ocio')
def view(a):
    lum = a @ np.array([.2126, .7152, .0722]); a = np.maximum(lum[..., None] + (a - lum[..., None]) * P['csat'], 0) * 2 ** P['exp']; t = ocio.LookTransform(src='Linear Rec.709', dst='AgX Base sRGB', looks='')
    d = ocio.DisplayViewTransform(src='Linear Rec.709', display='sRGB', view='AgX'); g = ocio.GroupTransform([ocio.LookTransform(src='Linear Rec.709', dst='Linear Rec.709', looks=P['look']), d]) if P['look'] != 'None' else d; b = np.ascontiguousarray(a.astype('f4')).reshape(-1, 3).copy(); cfg.getProcessor(g).getDefaultCPUProcessor().applyRGB(b); return np.clip(b.reshape(a.shape), 0, 1)
def bil(im, u, v, wrap=True):
    h, w = im.shape[:2]; x, y = u * w - .5, np.clip(v * h - .5, 0, h - 1.001); i, j = np.floor(x).astype(int), np.floor(y).astype(int); a, b = (x - i)[..., None], (y - j)[..., None]; i0, i1 = i % w, (i + 1) % w; j1 = np.minimum(j + 1, h - 1); return (im[j, i0] * (1 - a) + im[j, i1] * a) * (1 - b) + (im[j1, i0] * (1 - a) + im[j1, i1] * a) * b
pw = lambda x, e: np.clip(x, 0, 1) ** e
def sky(az, el, lens, w=int(P.get("SW", 720)), h=int(P.get("SH", 405))):
    X, Y = np.meshgrid((np.arange(w) + .5 - w / 2) / w * 36 / lens, -(np.arange(h) + .5 - h / 2) / w * 36 / lens); a, e = math.radians(az), math.radians(el); f = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)]); r = np.array([math.cos(a), -math.sin(a), 0]); u = np.cross(r, f); D = f + X[..., None] * r + Y[..., None] * u; D /= np.linalg.norm(D, axis=-1, keepdims=True); return shade(D)
def shade(D):
    x, y, z = D[..., 0], D[..., 1], D[..., 2]; S = np.array([math.sin(math.radians(248)) * math.cos(math.radians(12)), math.cos(math.radians(248)) * math.cos(math.radians(12)), math.sin(math.radians(12))]); k = math.sin(math.radians(P['sel'])) / S[2]; za = np.maximum(np.abs(z), .03); zz = za * (za * (1 - k) + k); el = np.degrees(np.arctan2(zz, np.hypot(x, y))); azr = (np.degrees(np.arctan2(x, y)) - 248) % 360
    lut = np.load(f"{root}/out/sky/lut/sky_{P['sel']:g}_{P.get('aer', 1.6):g}.npy").astype('f4'); c = bil(lut, (azr / 360) % 1, el / 90) * P['sky'] * np.array(P['skc']); t = D @ S; hz = np.array(P['cool']) + (np.array(P['warm']) - np.array(P['cool'])) * pw((t + 1) / 2, 5)[..., None]; b = (np.exp(-P['belt'] * np.abs(z)) * .85)[..., None]; c = c * (1 - b) + hz * b
    c = c + sum((k * P['glow'] * pw(t, e))[..., None] * np.array(col) for e, k, col in P['lobes'])
    p = np.fromfile(f'{root}/assets/raw/pano.raw', 'f4').reshape(1092, 8192, 3); e2 = np.degrees(np.arcsin(z)); s = bil(p, (np.degrees(np.arctan2(x, y)) / 360) % 1, (e2 + 6) / 48); s[(e2 < -6) | (e2 > 42)] = 0; fw = (1 + P['cfw'] * pw(t, 6))[..., None]; c = c * (1 - s[..., 2:]) + s[..., :1] * np.array(P['csun']) * fw + s[..., 1:2] * np.array(P['camb'])
    d = np.clip((t - math.cos(math.radians(.44))) / (math.cos(math.radians(.24)) - math.cos(math.radians(.44))), 0, 1); return c + (d * d * (3 - 2 * d) * P['disc'])[..., None] * np.array([1.0, .78, .50])
def sea(cam, w=int(P.get("W", 960)), h=int(P.get("H", 540))):
    import subprocess
    p = [list(map(float, q.split(','))) for q in cam.split('@')[0].split(';')]; t = float(cam.split('@')[1]) if '@' in cam else 0; f = np.array(p[1]) - p[0]; az, el = np.degrees(np.arctan2(f[0], f[1])), np.degrees(np.arctan2(f[2], np.hypot(f[0], f[1]))); vol = P.get('vols', '').split('+') if P.get('vols') else []
    st = P.get('st', (2.5, 9)); a = (['assets/raw/nearf', '-1250.7 -700.3 -270.2 610 610 69 3.2'] if P.get('light') else ['assets/raw/near', '-1250 -700 -270 780 780 88 2.5']) + [f'0 0 0 1 0 {st[0]}', 'assets/raw/mid', '-6003.3 -6001.7 -273.4 1200 1200 24 10', f'0 0 0 1 0 {st[1]}']; W = '-150 -76 -26 150 76 27 2'
    for q in SH.get(cam.split('@')[2], []) if cam.count('@') > 1 else []: a += ['assets/raw/' + q[0], W, ' '.join(str(q[1][i] + q[4][i] * t) for i in range(3)) + f' {q[2]} {q[3]} 2']
    subprocess.run(['/tmp/sakura_peek', '/tmp/sakura_peek.raw', str(w), str(h)] + [f'{v:g}' for v in p[0] + p[1] + p[2]] + ' '.join(a).split(), cwd=root, check=True); o = np.fromfile('/tmp/sakura_peek.raw', 'f4').reshape(h, w, 5); b = sky(az, el, p[2][0], w, h); wall = o[..., 4] >= 2; t3 = np.where(wall, o[..., 4] - 2, 0)[..., None]
    X, Y = np.meshgrid((np.arange(w) + .5 - w / 2) / w * 36 / p[2][0], -(np.arange(h) + .5 - h / 2) / w * 36 / p[2][0]); f = f / np.linalg.norm(f); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); D = f + X[..., None] * r + Y[..., None] * np.cross(r, f); D /= np.linalg.norm(D, axis=-1, keepdims=True); T = D @ np.array([-.9069, -.3664, .2079]); hz = np.array(P['cool']) + (np.array(P['warm']) - np.array(P['cool'])) * pw((T + 1) / 2, 5)[..., None]
    c = o[..., :1] * np.array(P['csun']) * (1 + P['cfw'] * pw(T, 6))[..., None] + o[..., 1:2] * np.array(P['camb']) + o[..., 3:4] * hz; back = np.where(wall[..., None], np.array([.10, .085, .085]) * 0 + hz * .5, b); return c + (1 - o[..., 2:3]) * np.where(wall[..., None], np.array([.11, .09, .09]) * .7 + hz * .12, b)
SH = eval(re.search(r'^SHREDS = (\{.*\})', src, re.M).group(1))
if mode == 'sea': V = [view(sea(q)) for q in what.split('/')]
elif mode == 'sky': V = [view(sky(*map(float, q.split(',')))) for q in what.split(';')]
else:
    import OpenImageIO as oiio; V = [view(np.asarray(oiio.ImageBuf(q).get_pixels(oiio.FLOAT))[..., :3]) for q in what.split(',')]
c = 2 if len(V) > 1 else 1; V += [V[0] * 0] * (-len(V) % c); Image.fromarray((np.vstack([np.hstack(V[i:i + c]) for i in range(0, len(V), c)]) * 255 + .5).astype('u1')).save(out, quality=90)
