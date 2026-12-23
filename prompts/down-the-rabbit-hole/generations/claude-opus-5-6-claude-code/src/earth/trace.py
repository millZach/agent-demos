"""Trace leaf outlines from the CC0 LeafSet opacity maps and prepare the dry-leaf surface maps.
Runs with /root/tools/py/bin/python (cv2, scipy). Writes tex/ert_leaves/*.jpg and tex/ert_leaves/leaves.json"""
import cv2, json, os, numpy as np
from scipy import ndimage as ndi
R = '/root/work/alice/tex/'
O = R + 'ert_leaves/'
os.makedirs(O, exist_ok=True)
# set id: (kind, stalk side, which leaves to keep, length stretch, real blade length in m)
SETS = {'012': ('oak', 'right', 1.0, .105), '011': ('chestnut', 'down', 1.55, .165), '024': ('beech', 'down', 1.0, .080), '014': ('hazel', 'down', .92, .095)}
out = []
for sid, (kind, stalk, stretch, length) in SETS.items():
    p = f'{R}LeafSet{sid}/LeafSet{sid}_2K-JPG_'
    col = cv2.imread(p + 'Color.jpg'); al = cv2.imread(p + 'Opacity.jpg', 0)
    H, W = al.shape
    m = (al > 110).astype(np.uint8)
    lab, n = ndi.label(m)
    sizes = ndi.sum(m, lab, range(1, n + 1))
    keep = [i + 1 for i in range(n) if sizes[i] > 0.004 * W * H]
    clean = np.isin(lab, keep)
    # bleed colour outwards so that no dark background shows at the edge
    inner = ndi.binary_erosion(clean, iterations=3)
    idx = ndi.distance_transform_edt(~inner, return_distances=False, return_indices=True)
    col = col[idx[0], idx[1]]
    f = col.astype(np.float32) / 255
    if kind in ('beech', 'hazel'):
        # green summer leaf -> dead brown leaf: keep the photographed luminance detail, replace the hue
        g = f.mean(2); med = np.median(g[inner]); d = np.clip(g / med, .3, 1.9)
        blot = cv2.GaussianBlur(np.random.default_rng(3).random((H // 16, W // 16)).astype(np.float32), (0, 0), 3)
        blot = cv2.resize((blot - blot.min()) / (blot.max() - blot.min()), (W, H), interpolation=cv2.INTER_CUBIC)[..., None]
        A, B = (np.array([.12, .23, .42]), np.array([.07, .13, .25])) if kind == 'beech' else (np.array([.15, .27, .40]), np.array([.09, .15, .24]))
        f = (A * blot + B * (1 - blot)) * 1.25 * (d ** 1.5)[..., None]
        f = np.clip(f, 0, 1)
    elif kind == 'chestnut':
        f = np.clip(f * np.array([.60, .97, 1.0]), 0, 1)
    cv2.imwrite(O + f'{kind}_col.jpg', (f * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
    nor = cv2.imread(p + 'NormalGL.jpg')
    cv2.imwrite(O + f'{kind}_nor.jpg', nor[idx[0], idx[1]] if nor.shape[:2] == (H, W) else nor, [cv2.IMWRITE_JPEG_QUALITY, 94])
    for k in keep:
        mk = (lab == k).astype(np.uint8)
        mk = cv2.morphologyEx(mk, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        cs, hier = cv2.findContours(mk, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        big = max(range(len(cs)), key=lambda i: cv2.contourArea(cs[i]))
        L = max(cv2.boundingRect(cs[big])[2:])
        ap = lambda c, e: cv2.approxPolyDP(c, e, True)[:, 0, :].tolist()
        outer = ap(cs[big], L * .0045)
        holes = [ap(cs[i], L * .006) for i in range(len(cs)) if hier[0][i][3] == big and cv2.contourArea(cs[i]) > L * L * .0004]
        out.append(dict(kind=kind, stalk=stalk, stretch=stretch, length=length, W=W, H=H, outer=outer, holes=[h for h in holes if len(h) > 2], area=int(mk.sum()), L=L))
        print(kind, k, len(outer), [len(h) for h in holes], cv2.boundingRect(cs[big]))
json.dump(out, open(O + 'leaves.json', 'w'))
print(len(out))
