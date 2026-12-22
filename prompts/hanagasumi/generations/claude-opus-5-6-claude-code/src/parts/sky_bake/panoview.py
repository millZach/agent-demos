"""Quick look at the raw strip with rough colours. panoview.py raw w el0 el1 out.jpg [az0 az1]"""
import sys, numpy as np; from PIL import Image
p, w, e0, e1, o = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]; a = np.fromfile(p, 'f4').reshape(-1, w, 3)[::-1]; h = len(a); el = np.linspace(e1, e0, h)[:, None]; az = (np.arange(w) + .5) / w * 360
if len(sys.argv) > 6: k = (az > float(sys.argv[6])) & (az < float(sys.argv[7])); a = a[:, k]; az = az[k]
t = np.clip(el / 40, 0, 1) ** .6; sky = (1 - t)[..., None] * np.array([.95, .62, .42]) + t[..., None] * np.array([.16, .26, .45]); sun = np.array([1.9, 1.02, .45]); amb = np.array([.42, .36, .54])
d = np.cos(np.radians(el)) * np.cos(np.radians(12)) * np.cos(np.radians(az - 248)) + np.sin(np.radians(el)) * np.sin(np.radians(12)); g = np.clip(d, 0, 1)[..., None]; sky = sky + np.array([1, .58, .27]) * (.35 * g ** 14 + 1.6 * g ** 220)
c = sky * (1 - a[..., 2:]) + a[..., :1] * sun * (1 + 1.2 * g ** 6) + a[..., 1:2] * amb; c = c * 1.1; c = c / (1 + c * .6) * 1.25; Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype('u1')).save(o, quality=90)
