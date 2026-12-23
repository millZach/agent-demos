"""World 4 helper: what lies beyond the terraces. Eroded peaks (heights in w4_peaks.py), a sea of cloud that curves down the inside of the globe, smaller snowflake mesas, an avalanche."""
import zlib, base64
from w4_life import *
import w4_peaks
SEA = -16.4

def peaks(W, M):
    N = w4_peaks.N; raw = np.frombuffer(zlib.decompress(base64.b85decode(w4_peaks.DATA.replace('\n', ''))), 'u1').reshape(2, N, N); d = (raw[0].astype(np.int32) | (raw[1].astype(np.int32) << 8)).astype(np.int16).astype(np.int32); z = np.cumsum(d, axis=1).astype('f4') / 4095 * 32 - 20
    g = np.linspace(-40, 40, N, dtype='f4'); X, Y = np.meshgrid(g, g, indexing='ij'); r = np.hypot(X, Y);
    gx, gy = np.gradient(z, 80 / (N - 1)); steep = ss(1.0, 3.0, np.hypot(gx, gy))
    def blur(a, k):
        for ax in (0, 1): c = np.cumsum(np.concatenate([np.zeros_like(a.take([0], ax)), a], ax), ax, dtype='f8'); n = a.shape[ax]; i = np.arange(n); hi, lo = np.minimum(i + k + 1, n), np.maximum(i - k, 0); a = ((c.take(hi, ax) - c.take(lo, ax)) / (hi - lo).reshape((-1, 1) if ax == 0 else (1, -1))).astype('f4')
        return a
    cav = np.clip(.5 + (blur(z, 5) - z) * .55, 0, 1); ok = (r > 19) & (r ** 2 + z ** 2 < 39.5 ** 2) & (z > -17.6) & (Y > -20); ix = np.full(N * N, -1); ix[ok.ravel()] = np.arange(ok.sum()); I = ix.reshape(N, N); F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); F = F[(F >= 0).all(1)]
    V = np.c_[X[ok], Y[ok], z[ok]]; col = np.c_[steep[ok], cav[ok], 0 * cav[ok], np.ones(len(V))]; return W.mesh('peaks', V, F, mats=(M['peak'],), smooth=True, attrs={'col': ('FLOAT_COLOR', 'POINT', col)}), (X[:, 0], z)

def cloud_sea(W, M):
    """Billows: domed cells at three sizes, flat and quiet far off, then down the inside of the globe."""
    nr, na = 260, 900; a = np.linspace(0, TAU, na, endpoint=False); s = np.linspace(0, 1, nr); rr = np.interp(s, [0, .62, 1], [11.0, 35.4, 35.4]); dn = np.clip((s - .62) / .38, 0, 1); z0 = SEA - 21.5 * dn ** 1.0; R_ = np.where(dn > 0, np.sqrt(np.maximum(39.45 ** 2 - z0 ** 2, 0)), rr); R_ = np.where((dn > 0) & (dn < .06), np.maximum(R_, 35.4), R_)
    RR, A = np.meshgrid(R_, a, indexing='ij'); Z = np.repeat(z0[:, None], na, 1); X, Y = RR * np.cos(A), RR * np.sin(A); P = np.stack([X, Y, Z], -1); q = P.reshape(-1, 3).astype('f4'); w = np.stack([noise3(q * .16, 71), noise3(q * .16 + 9, 72), noise3(q * .16 + 17, 73)], -1) * 1.1
    b = 0
    for f, am, sd in ((.13, 1.0, 74), (.33, .55, 75), (.85, .24, 76), (2.1, .10, 77)): b = b + am * (np.abs(noise3((q + w) * f, sd)) * 2.6 - .55)
    b = b.reshape(RR.shape); up = np.stack([0 * Z, 0 * Z, np.ones_like(Z)], -1); inn = -P / np.linalg.norm(P, axis=-1)[..., None]; k = np.clip(dn * 8, 0, 1)[:, None, None]; nr_ = up * (1 - k) + inn * k; lift = (b * (1.25 - .85 * k[..., 0]) + .5 * (1 - k[..., 0]) * np.exp(-((RR - 21) / 5) ** 2)); P = P + nr_ * lift[..., None]
    n = np.linalg.norm(P, axis=-1); P = P * np.minimum(1, 39.5 / n)[..., None]; V, F = grid(P, wrap_v=True); return W.mesh('cloudsea', V, F[0], mats=(M['cloud'],), smooth=True)
