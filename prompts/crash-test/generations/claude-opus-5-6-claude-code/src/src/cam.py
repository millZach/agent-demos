"""The camera: one unbroken take. Keys are (t, position, target, lens mm, f-stop). World space. state(t) -> position, target, lens, focus distance, f-stop"""
import numpy as np, sys; sys.path.insert(0, '/work/crash/src')
import clock as ck; from clock import pchip
KEYS = [
 # the car races in; we stand low beside the block and follow it
 (0.00, (0.55, -2.95, 0.58), (9.50, -0.50, 0.72), 66, 8.0),
 (0.45, (0.58, -3.00, 0.58), (6.40, -0.55, 0.70), 44, 8.0),
 (0.85, (0.66, -3.10, 0.60), (2.30, -0.60, 0.66), 32, 8.0),
 (1.25, (0.80, -3.05, 0.61), (0.75, -0.55, 0.62), 32, 7.0),
 (1.90, (0.90, -2.85, 0.62), (0.52, -0.50, 0.60), 34, 5.6),
 # steel
 (4.00, (1.00, -2.35, 0.66), (0.42, -0.55, 0.60), 34, 4.0),
 (6.20, (1.12, -2.15, 0.95), (0.45, -0.45, 0.66), 33, 4.0),
 # glass: up over the hood, look into the engine
 (8.20, (1.10, -1.75, 1.62), (0.50, -0.22, 0.72), 32, 4.5),
 (10.0, (1.02, -1.55, 1.86), (0.48, -0.10, 0.68), 32, 4.5),
 (12.3, (1.10, -1.70, 1.80), (0.55, -0.16, 0.72), 32, 4.5),
 # wood: down along the driver's side to the dummy, until the wreck swallows it
 (15.0, (1.35, -2.15, 1.42), (0.78, -0.42, 0.90), 33, 4.0),
 (17.5, (1.42, -2.20, 1.18), (0.80, -0.45, 0.95), 35, 3.5),
 (19.8, (1.29, -2.17, 1.17), (0.62, -0.50, 0.99), 36, 3.5),
 (21.5, (1.25, -2.14, 1.19), (0.58, -0.50, 1.01), 36, 3.5),
 # ice: along the roof line against the lamps
 (23.4, (1.66, -1.96, 1.43), (0.78, -0.30, 1.12), 34, 4.0),
 (25.6, (1.95, -1.80, 1.42), (0.88, -0.25, 1.10), 34, 4.0),
 # butter
 (28.8, (2.00, -2.10, 1.12), (0.98, -0.60, 0.78), 35, 4.0),
 (31.5, (1.85, -2.20, 0.98), (0.95, -0.65, 0.68), 36, 4.0),
 # rubber: beside the fins
 (34.6, (2.20, -2.25, 1.08), (1.12, -0.60, 0.76), 35, 4.5),
 (37.3, (2.16, -2.40, 1.05), (1.02, -0.56, 0.72), 35, 4.5),
 # it backs away while the rubber is pressed flat: the whole wreck is in the picture, with free floor beside it, before the car shoots out
 (39.0, (2.24, -3.25, 1.06), (1.30, -0.47, 0.70), 32, 5.0),
 (40.3, (2.75, -4.95, 1.12), (2.15, -0.32, 0.70), 28, 6.3),
 # the rebound at real speed: out and along with the car
 (40.9, (3.30, -6.25, 1.17), (3.05, -0.22, 0.70), 26, 8.0),
 (41.4, (4.20, -6.85, 1.20), (5.45, -0.19, 0.72), 26, 8.0),
 (41.9, (5.05, -6.35, 1.20), (6.55, -0.22, 0.80), 26, 7.0),
 # down to the driver's window
 (42.75, (4.98, -4.30, 1.18), (6.20, -0.30, 0.97), 32, 5.6),
 (43.6, (4.72, -2.98, 1.17), (6.20, -0.40, 1.12), 47, 4.0),
 (44.35, (4.63, -2.94, 1.16), (6.20, -0.40, 1.12), 49, 4.0),
 # back and wide: the tow cable at the front and the dummy looking at us are both in the picture; then the car is dragged past and the face with it
 (46.05, (4.30, -3.65, 0.70), (4.80, -0.35, 0.86), 24, 5.6),
 (47.2, (4.10, -2.90, 0.90), (4.05, -0.35, 1.04), 31, 5.6)]
_t = np.array([k[0] for k in KEYS]); _v = np.array([[*k[1], *k[2], k[3], k[4]] for k in KEYS], float)
_f = np.arange(-1, 48.5, 1 / 120)
def _table():
    raw = np.stack([pchip(_t, _v[:, i])(_f) for i in range(8)], 1); out = raw.copy()
    # soften the corners in speed; less at the start, where the camera has to keep up with the car
    for sig, m in ((.10, _f < 1.6), (.38, _f >= 1.6)):
        w = np.arange(-int(4 * sig * 120), int(4 * sig * 120) + 1) / 120; k = np.exp(-w * w / 2 / sig ** 2); k /= k.sum(); n = len(w) // 2; pad = np.pad(raw, ((n, n), (0, 0)), 'edge'); sm = np.stack([np.convolve(pad[:, i], k, 'valid') for i in range(8)], 1); out[m] = sm[m]
    b = np.clip((_f - 1.3) / .6, 0, 1)[:, None]; b = b * b * (3 - 2 * b); a = {}
    for sig in (.10, .38): w = np.arange(-int(4 * sig * 120), int(4 * sig * 120) + 1) / 120; k = np.exp(-w * w / 2 / sig ** 2); k /= k.sum(); n = len(w) // 2; pad = np.pad(raw, ((n, n), (0, 0)), 'edge'); a[sig] = np.stack([np.convolve(pad[:, i], k, 'valid') for i in range(8)], 1)
    return a[.10] * (1 - b) + a[.38] * b
_tab = _table()
def state(t):
    """position, target, lens (mm), focus distance, f-stop"""
    v = [np.interp(t, _f, _tab[:, i]) for i in range(8)]; p, q = np.array(v[:3]), np.array(v[3:6]); d = float(np.linalg.norm(q - p)); w = float(ck.ease(t, 16.4, 17.8) * (1 - ck.ease(t, 20.4, 22.0)))
    if w > 0: f = (q - p) / d; d = d * (1 - w) + w * float((ck.head(t) - p) @ f - .09)          # the focus stays on the wooden face while it sits there
    return p, q, float(v[6]), d, float(v[7])
if __name__ == '__main__':
    P = np.array([np.concatenate(state(t)[:2]) for t in np.arange(0, 47, 1 / 60)]); v = np.linalg.norm(np.diff(P[:, :3], axis=0), axis=1) * 60; d = P[:, 3:] - P[:, :3]; d /= np.linalg.norm(d, axis=1)[:, None]; w = np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))) * 60
    for a in range(0, 47, 1 if len(sys.argv) > 1 else 3): print(f'{a:2d} s  speed max {v[a * 60:a * 60 + 60 * (1 if len(sys.argv) > 1 else 3)].max():.2f} m/s, turn max {w[a * 60:a * 60 + 60 * (1 if len(sys.argv) > 1 else 3)].max():.0f} deg/s')
