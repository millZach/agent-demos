"""quick shaded drawing from her eyes, no Blender: draw.py <sim> <out.png> <film seconds a,b,c> --t0 11.9 [Frames options] [--lean 8] [--pitch 70]
Also measures how much blue shows beyond the apron frill, and beyond the skirt how much petticoat, as seen by the eye (cm at the hem's distance)"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import common as C, garment as G; from frames import Frames; from PIL import Image, ImageDraw
a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d; W, H, f = 800, 450, 800 * 27 / 36
fr = Frames(a[1], valid=opt('--valid', 0), sweep=opt('--sweep', ''), first=opt('--first', 0)); T = [float(x) for x in a[3].split(',')]; sheet = Image.new('RGB', (W * 3, H * ((len(T) + 2) // 3)))
LEAN = [(0, 0), (11.8, 4), (13.0, 8), (16.6, 8), (18.0, 38), (20.0, 40), (22, 12), (29, 0), (33, 4), (34.5, 24), (35.4, 10), (36.5, -8), (40, -10)]      # copied from src/film/build.py and timeline.py at 15:24, body forward and look up/down
PITCH = [(9.8, -20), (11.2, -10), (11.8, -12), (13.3, -67), (16.4, -70), (17.6, -86), (19.6, -87), (22.4, -14), (26.0, -4), (28.8, 2), (30.5, 2), (32.9, -8), (33.5, -40), (34.6, -72), (35.4, -70), (36.2, -58), (37.6, -8), (40, -3)]
for i, s in enumerate(T):
    g = int(round((s - opt('--t0', 11.9)) * 60)); g = g % 300 if fr.sweep else g; lean, pitch = np.radians(np.interp(s, *zip(*LEAN))), -np.radians(np.interp(s, *zip(*PITCH)))
    Rl = np.array([[1, 0, 0], [0, np.cos(lean), -np.sin(lean)], [0, np.sin(lean), np.cos(lean)]]); fw = np.array([0, -np.cos(pitch), -np.sin(pitch)]); up = np.array([0, -np.sin(pitch), np.cos(pitch)]); rt = np.cross(fw, up)
    Q, D, Cc, info = [], [], [], {}
    pr = lambda P: (lambda w: np.stack([W / 2 + f * (w @ rt) / (w @ fw), H / 2 - f * (w @ up) / (w @ fw)], -1))(P @ Rl.T)
    for l, col in (('petti', (235, 230, 215)), ('skirt', (30, 90, 215)), ('apron', (250, 248, 240))):
        V = fr.verts(l, g); F, uv, st, mi = fr.topology(l); w = V @ Rl.T; z = w @ fw; q = pr(V)[F]; c = w[F].mean(1); n = np.cross(w[F[:, 2]] - w[F[:, 0]], w[F[:, 3]] - w[F[:, 1]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        sh = .35 + .65 * np.abs(n @ np.array([.55, -.35, .76])); cc = np.array(col)[None] * sh[:, None]
        if l == 'skirt': m = st.reshape(-1, 4, 2)[:, :, 1].mean(1); cc[((m > .3685) & (m < .3775)) | ((m > .386) & (m < .390))] = 245
        if l == 'apron': cc[mi == 1] *= .86
        ok = (z[F].min(1) > .05); Q.append(q[ok]); D.append(np.linalg.norm(c[ok], axis=1)); Cc.append(cc[ok])
    for sd in 'LR':
        b = G.boot(sd); M = C.leg_frames(sd, g / 60. + fr.first / 60.)[1]; V = b['V'] @ M[:3, :3].T + M[:3, 3]; w = V @ Rl.T; c = w[b['F']].mean(1); Q.append(pr(V)[b['F']]); D.append(np.linalg.norm(c, axis=1)); Cc.append(np.broadcast_to([15., 12, 10], (len(c), 3)) + 40 * (b['mi'] == 2)[:, None])
    Q, D, Cc = map(np.concatenate, (Q, D, Cc)); im = Image.new('RGB', (W, H), (60, 35, 20)); dr = ImageDraw.Draw(im)
    for k in np.argsort(-D): dr.polygon([tuple(x) for x in Q[k]], fill=tuple(int(min(255, x)) for x in Cc[k]))
    px = np.array(im).astype(int); blue = (px[..., 2] > px[..., 0] + 40); skin = (px[..., 0] > 80) & (px[..., 2] > 80) & ~blue
    dr.text((8, 6), '%.1f s  cache %d  blue %.0f%% of cloth' % (s, g + 1, 100 * blue.sum() / max(1, (blue | skin).sum())), fill=(255, 255, 0)); sheet.paste(im, (i % 3 * W, i // 3 * H))
sheet.save(a[2]); print('DRAWN', a[2])
