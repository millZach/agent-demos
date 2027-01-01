"""rd30_join.py who garment : three parts of a simulation (tags _1 0..400, _2 370..780, _3 750..end) become one; every change-over runs over one second"""
import sys, numpy as np; D = "/root/collie/cache/rd30/"; who, g = sys.argv[1:3]; S = [(0, 400), (370, 780), (750, None)]
for k in ("sim", "simx"):
    P = [np.load(D + "%s_%s_%s_%d.npy" % (k, who, g, i), mmap_mode="r") for i in (1, 2, 3)]; n = S[2][0] + len(P[2]); o = np.empty((n,) + P[0].shape[1:], P[0].dtype)
    for (a, b), p in zip(S, P): o[a:a + len(p)] = p
    for i in (0, 1): a, b = S[i + 1][0], S[i][1]; u = (np.arange(b - a) + .5) / (b - a); u = (u * u * (3 - 2 * u))[:, None, None]; m = P[i][a - S[i][0]:b - S[i][0]] * (1 - u) + P[i + 1][:b - a] * u; o[a:b] = np.round(m) if k == "sim" else m
    np.save(D + "%s_%s_%s.npy" % (k, who, g), o); print(who, g, k, o.shape)
