"""Plain weave tile made from scratch: 512 x 512 yarns of 0.4 mm = 204.8 mm square, seamless. R = height, G = per yarn tone, B = slubs.
/root/tools/py/bin/python weave.py"""
import numpy as np, os
from PIL import Image
N = 4096; Y = 512; k = N // Y
r = np.random.RandomState(4)


def per_noise(n, m, cut, seed):
    """n rows of smooth periodic noise, m samples"""
    q = np.random.RandomState(seed).normal(0, 1, (n, m)); f = np.fft.rfft(q, axis=1); w = np.exp(-(np.arange(f.shape[1]) / cut) ** 2); y = np.fft.irfft(f * w, m, axis=1); return y / y.std()


x = (np.arange(N) + .5) / k
i = np.floor(x).astype(int); fx = x - i - .5
ii, jj = i[None, :], i[:, None]                       # ii warp index (runs vertically), jj weft index
over = ((ii + jj) % 2) * 2 - 1
wt = .36 + .045 * per_noise(Y, N, 40, 1) + .03 * r.normal(0, 1, (Y, 1)); wf = .37 + .055 * per_noise(Y, N, 40, 2) + .035 * r.normal(0, 1, (Y, 1))
wt = np.clip(wt, .24, .5); wf = np.clip(wf, .24, .5)
wx = .10 * per_noise(Y, N, 25, 3); wy = .10 * per_noise(Y, N, 25, 5)
Wt = wt[i].T; Wf = wf[i]                               # [N,N] widths of the warp / weft yarn under each pixel
dx = fx[None, :] - wx[i].T; dy = fx[:, None] - wy[i]
wave = np.cos(np.pi * fx)
hw = np.sqrt(np.clip(1 - (dx / Wt) ** 2, 0, 1)) * .5 + over * .5 * np.cos(np.pi * fx)[:, None]
hf = np.sqrt(np.clip(1 - (dy / Wf) ** 2, 0, 1)) * .5 - over * .5 * np.cos(np.pi * fx)[None, :]
hw = np.where(np.abs(dx) < Wt, hw, -1); hf = np.where(np.abs(dy) < Wf, hf, -1)
H = np.maximum(np.maximum(hw, hf), -.6); H = (H + .6) / 1.6
top = hw > hf
tw = r.normal(0, 1, Y); tf = r.normal(0, 1, Y)
tone = np.where(top, tw[ii] + .5 * per_noise(Y, N, 12, 6)[i].T, tf[jj] + .5 * per_noise(Y, N, 12, 7)[i])
slub = np.where(top, (Wt - .36) / .08, (Wf - .37) / .08)
im = np.stack([H * 255, np.clip(128 + tone * 30, 0, 255), np.clip(128 + slub * 45, 0, 255)], -1).astype('u1')
os.makedirs('/root/work/alice/tex/drs_weave', exist_ok=True)
Image.fromarray(im).save('/root/work/alice/tex/drs_weave/weave.png'); print('weave ok', H.mean())
