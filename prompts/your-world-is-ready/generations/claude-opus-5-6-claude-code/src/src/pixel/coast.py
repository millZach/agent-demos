"""coast.py: the low cloud off Peru and Chile (earth.py coast_sheet) laid into the globe that hangs on the sign, nothing else of it touched.
    ./W -p -m 3 -t 4 src/pixel/coast.py try     only looks: out/pixel/coast_try.jpg (before | after, 1:1 of the globe) and coast_far.jpg (as large as at 36.8 s, two times zoom)
    ./W -p -m 3 -t 4 src/pixel/coast.py make    cache/pixel/globe_coast.npy = globe_keep.npy with the new piece. Then sign.py from it"""
import sys

import numpy as np
import torch
from PIL import Image

sys.path.insert(0, "/root/worlds/src")
from common.card import card
from pixel import earth

D, O = "/root/worlds/cache/pixel/", "/root/worlds/out/pixel/"
P, SS, EDGE = 400, 4, 60                                                    # points per metre, finer drawing, points round the piece (shadows reach in)
G = np.load(D + ("globe_before_coast.npy" if __import__("os").path.exists(D + "globe_before_coast.npy") else "globe_keep.npy"))
H = G.shape[0]
L = np.array([earth.where(a, b) for a in np.linspace(-97, -60, 30) for b in np.linspace(-43, -1, 30) if earth.ll(a, b) @ earth.C > .12])
x0, x1, y0, y1 = L[:, 0].min(), L[:, 0].max(), L[:, 1].min() - .25, L[:, 1].max()
i0, i1, j0, j1 = int((x0 + 3.3) * P), int((x1 + 3.3) * P), max(0, int((3.3 - y1) * P)), min(H, int((3.3 - y0) * P))
print("piece", i0, i1, j0, j1, "Arica at", earth.where(-70.3, -18.4), flush=True)
e, X = EDGE, {}
with card(small=True), torch.no_grad():
    for on in (False, True):
        earth.COAST = on
        im = earth.render(-3.3 + (i0 - e) / P, -3.3 + (i1 + e) / P, 3.3 - (j1 + e) / P, 3.3 - (j0 - e) / P, P * SS, log=lambda *_: None)
        im = torch.nn.functional.avg_pool2d(im.permute(2, 0, 1)[None], SS)[0].permute(1, 2, 0)[e:e + j1 - j0, e:e + i1 - i0]
        X[on] = im
    gb = torch.cuda.max_memory_allocated() / 2 ** 30
    old = torch.as_tensor(G[j0:j1, i0:i1].astype(np.float32), device=im.device)
    d = (X[False] - old).abs().max(2)[0]
    print(f"drawn again without the cloud against the globe on the sign: mean {float(d.mean()):.5f}, largest {float(d.max()):.3f}; {gb:.1f} GB", flush=True)
    dif = (X[True] - X[False])                                                # only the difference goes into the old globe
    a = dif.abs().max(2)[0] > 1e-4
    y, x = torch.nonzero(a, as_tuple=True)
    print("changed", int(a.sum()), "points, x", int(x.min()), int(x.max()), "of", i1 - i0, "y", int(y.min()), int(y.max()), "of", j1 - j0, flush=True)
    new = (old + dif).clamp_min(0)
    if "make" in sys.argv:
        B = G.copy()
        B[j0:j1, i0:i1] = new.half().cpu().numpy()
        np.save(D + "globe_coast.npy", B)
        print("saved globe_coast.npy", flush=True)
    c = earth.where(-71, -19)
    ci, cj = int((c[0] + 3.3) * P) - i0, int((3.3 - c[1]) * P) - j0
    s = (slice(max(0, cj - 330), min(j1 - j0, cj + 250)), slice(max(0, ci - 420), ci + 420))
    for k, v in (("a", old), ("b", new)):
        earth.show(v[s], O + f"coast_{k}.jpg", wide=99999)
        w = torch.nn.functional.interpolate(torch.nn.functional.avg_pool2d(v.permute(2, 0, 1)[None], 5), scale_factor=4, mode="bicubic")[0].permute(1, 2, 0)      # about the size of a 1280 picture at 37 s, times 4
        earth.show(w, O + f"coast_far_{k}.jpg", wide=99999)
for n in ("coast", "coast_far"):
    A = [Image.open(O + f"{n}_{k}.jpg") for k in "ab"]
    W = Image.new("RGB", (A[0].width, A[0].height * 2 + 8), "white")
    W.paste(A[0], (0, 0)); W.paste(A[1], (0, A[0].height + 8)); W.save(O + f"{n}_try.jpg", quality=93)
print("LOOK", flush=True)
