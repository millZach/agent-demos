"""py/bin/python frac/lens_fix.py _k   after hit.py: five glass splinters bounced off the wall and then floated for ten seconds right in front of the lens, one of them over the dummy's face. From 13 to 14 s they lose their speed along the car,
so the picture leaves them behind on the left. Once they are outside the picture they are taken away. Writes into cache/frac/hit<_k>_glass_{d,s}.npy, the old values go to hit<_k>_lens_old.npz (undo: second argument undo)"""
import sys, os; sys.path[:0] = ['src', 'frac']; v = sys.argv[1]; os.environ['HIT'] = v
import numpy as np, clock as ck, cam, move
I = [27782, 27800, 27753, 27906, 27815]; T0, FPS = 7.0, 30; H = f'cache/frac/hit{v}'; d = np.load(f'{H}_glass_d.npy', mmap_mode='r+'); s = np.load(f'{H}_glass_s.npy', mmap_mode='r+'); old = f'{H}_lens_old.npz'
if sys.argv[2:] == ['undo']: o = np.load(old); d[:, I], s[:, I] = o['d'], o['s']; d.flush(); s.flush(); os.remove(old); print('undone'); sys.exit()
assert not os.path.exists(old), 'already done'; z = move.Zone('glass'); F = np.arange(len(d)); T = T0 + F / FPS; D, S = np.array(d[:, I]), np.array(s[:, I]); np.savez(old, d=D, s=S)
b, e = int(5.9 * FPS), int(12 * FPS); F = F[b:e]; T = T[b:e]          # 12.9 to 19 s is enough: after that they are gone
X = np.stack([z.pose(t)[0][I] for t in T]); a = np.clip((T - 13.) / 1., 0, 1); k = 1 - a * a * (3 - 2 * a); V = np.diff(X[..., 0], axis=0, prepend=X[:1, :, 0]); N = X[0, :, 0] + np.cumsum(V * k[:, None], 0); E = N - X[..., 0]; X[..., 0] = N; D[b:e, :, 0] += E; D[e:, :, 0] += E[-1]
for j, i in enumerate(I):
    off = None
    for f in np.nonzero(T >= 13.)[0]:
        c, q, lens, fd, fs = cam.state(T[f]); w = (q - c) / np.linalg.norm(q - c); r = np.cross(w, [0, 0, 1]); r /= np.linalg.norm(r); e = X[f, j] - c; g = max(e @ w, .05); x = .5 + e @ r / g * lens / 36; m = z.rad[i] / g * lens / 36 + (lens / 1000) ** 2 / (fs * (fd - lens / 1000)) * abs(g - fd) / g / .036
        if x + m < -.03: off = f; break
    if off is None: print(i, 'stays in the picture'); continue
    S[b + off:, j] = 0; print(i, f'leaves the picture at {T[off]:.2f} s, largest change of place before that {np.abs(E[:off, j]).max() * 100:.0f} cm')
d[:, I], s[:, I] = D, S; d.flush(); s.flush(); print('done')
