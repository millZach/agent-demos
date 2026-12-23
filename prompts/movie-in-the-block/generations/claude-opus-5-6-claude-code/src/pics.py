"""Pictures from the movie, painted on the graphics card. As a tool: python src/pics.py out/sheet.jpg 0,1.5,3 [columns] [width]"""
import os, sys, numpy as np, cupy as cp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import movie
MOD = cp.RawModule(code=open(f'{HERE}/movie.cu').read(), options=('-std=c++17', '--use_fast_math')); KR = MOD.get_function('rows'); KP = MOD.get_function('paint'); i32, f32 = np.int32, np.float32; HB = movie.HB; NOWIN = cp.zeros((1, 1, 4), 'u1')
class Movie:
    def __init__(s): P, O, G = movie.table(); s.host = P; s.M, s.n = P.shape[:2]; s.P, s.O, s.G = cp.asarray(P), cp.asarray(O), cp.asarray(G); s.window = int(np.argmax(P[0, :, 21] == 3))
    def raw(s, tau, x0, y0, dx, dy, W, H, sx, sy, win=None):      # tau, x0, y0: one value for every one of the H * sy rows. win: the picture inside the window, 8 bits, stored as square roots
        R = H * sy; T = cp.empty((R, s.n, movie.NF), 'f4'); L = cp.empty((R, s.n + 1), 'i4'); g = cp.empty((R, movie.NG), 'f4'); a = [cp.asarray(np.broadcast_to(np.asarray(v, 'f4'), (R,)).copy()) for v in ((np.asarray(tau) - movie.T0) * movie.RATE, x0, y0)]; w = NOWIN if win is None else win
        KR((R // 64 + 1,), (64,), (s.P, s.O, s.G, i32(s.M), i32(s.n), *a, f32(dx), f32(dy), f32(W), i32(R), T, L, g)); out = cp.empty((H, W, 4), 'f4'); KP((W // 16 + 1, H // 16 + 1), (16, 16), (out, T, L, g, i32(s.n), a[1], a[2], f32(dx), f32(dy), i32(W), i32(H), i32(sx), i32(sy), w, i32(w.shape[1]), i32(w.shape[0]))); return out
    def face(s, tau, W=1440, ss=3, win=None):      # one cut face: tau(y) is the moment the blade passed that height; a number means one moment for all of it
        H = W * 16 // 9; y = HB - (np.arange(H * ss) + .5) / (H * ss) * 2 * HB; return s.raw(tau(y) if callable(tau) else np.full(H * ss, tau), -.5, y, 1 / W, 0, W, H, ss, ss, win)
    def side(s, which, n, depth, ss=3):      # what the sides of the block show: time runs into the depth. depth = pixels for the whole film
        t = movie.T0 + (np.arange(depth * ss) + .5) / (depth * ss) * (movie.DUR - movie.T0); e = .4995
        if which in 'lr': return s.raw(t, -e if which == 'l' else e, HB, 0, -2 * HB / n, n, depth, ss, ss)
        return s.raw(t, -.5, HB - .0005 if which == 't' else -HB + .0005, 1 / n, 0, n, depth, ss, ss)
GOLD = cp.asarray([.98, .66, .27], 'f4')
def srgb(a, gold=.80): c = a[..., :3] * (1 - a[..., 3:]) + GOLD * gold * a[..., 3:]; c = cp.clip(c, 0, 1); c = cp.where(c <= .0031308, c * 12.92, 1.055 * cp.maximum(c, 1e-6) ** (1 / 2.4) - .055); return cp.asnumpy((c * 255 + .5).astype('u1'))[..., ::-1].copy()
if __name__ == '__main__':
    import cv2, time; t0 = time.time(); m = Movie(); print(f'choreography {time.time() - t0:.1f} s, window is number {m.window}'); T = [float(v) for v in sys.argv[2].split(',')] if ':' not in sys.argv[2] else list(np.arange(*[float(v) for v in sys.argv[2].split(':')])); cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6; W = int(sys.argv[4]) if len(sys.argv) > 4 else 300; t0 = time.time(); P = []
    for t in T: p = srgb(m.face(t, W, 3)); cv2.putText(p, f'{t:g}', (6, 20), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); P.append(p)
    while len(P) % cols: P.append(np.zeros_like(P[0]))
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(P[i:i + cols]) for i in range(0, len(P), cols)]), [1, 90]); print(f'{(time.time() - t0) / len(T):.2f} s a picture')
