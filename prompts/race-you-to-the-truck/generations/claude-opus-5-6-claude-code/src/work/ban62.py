"""ban62.py OUT: three finished pictures (n 1457 to 1459, 24.28 to 24.32 s) where the bandana rushes past the camera. The video model's own picture at step 1167 has it glaring yellow with a square edge (the approved 24-a-second film never shows that one):
 orange as in the approved picture 583, soft edges, and the flying ribbon of 583 back in 1457 and 1458"""
import sys, os, cv2, numpy as np
R = "/root/collie/raw/"; O = sys.argv[1]; os.makedirs(R + O, exist_ok=True); f32 = np.float32; W, H = 2560, 1440; G = lambda x, s: cv2.GaussianBlur(x, (0, 0), s); sm = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(((v - a) / (b - a)).clip(0, 1))
def app(f):
    x = cv2.imread(R + "v20a_f/%04d.jpg" % (f + 1)); h, w = x.shape[:2]; e = (h - w * 9 // 16) // 2; return cv2.resize(x[e:h - e] if e > 0 else x, (W, H), interpolation=cv2.INTER_CUBIC).astype(f32) / 255
def dog(k):
    m = cv2.imread(R + "mr18/%04d.png" % (k + 1))[..., 1]; h, w = m.shape; e = int(round((h - w * 9 / 16) / 2)); return cv2.resize(m[e:h - e] if e > 0 else m, (W, H), interpolation=cv2.INTER_LINEAR).astype(f32) / 255
X, Y = np.meshgrid(np.arange(W, dtype=f32), np.arange(H, dtype=f32)); A = app(583)
def ribbon(z):
    """the ribbon of the approved picture 583, larger or smaller around its root"""
    cx, cy = .305 * W, .43 * H; mx, my = cx + (X - cx) / z, cy + (Y - cy) / z; a = cv2.remap(A, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); s = G(a, 3); m = np.maximum(sm(s[..., 2] - s[..., 1], .10, .24), sm(s[..., 2] - s[..., 0], .30, .46) * sm(s[..., 2], .55, .72)) * (1 - sm(X, .30 * W, .335 * W)) * sm(Y, .33 * H, .37 * H) * (1 - sm(Y, .66 * H, .70 * H)); return a, G(m, 4)[..., None]
for n in (1457, 1458, 1459):
    q = R + O + "/%04d.jpg" % n; x = cv2.imread(q if os.path.exists(q) else R + "f62/%04d.jpg" % n).astype(f32) / 255; D = np.maximum(dog(1166), dog(1167 if n > 1457 else 1165)); D = G(cv2.dilate(D, cv2.getStructuringElement(2, (91, 91))), 14).clip(0, 1); D = D * (1 - (sm(X, .455 * W, .468 * W) * (1 - sm(X, .565 * W, .58 * W)) * (1 - sm(Y, .335 * H, .36 * H))))
    if n > 1457:
        hp = (x - G(x, 1.4)).clip(-.035, .035); z = cv2.cvtColor(x.clip(0, 1), cv2.COLOR_BGR2HSV); hu, S_, V = z[..., 0], z[..., 1], z[..., 2]; k = D * sm(hu, 18, 26) * (1 - sm(hu, 84, 100)) * sm(S_, .30, .48) * sm(V, .28, .45); k = G(k, 2)
        h2 = np.where(hu > 22, 22 + (hu - 22) * .30, hu); v2 = V * (1 - .11 * sm(hu, 34, 58)); s2 = np.maximum(S_, .74); y = cv2.cvtColor(np.stack([h2, s2, v2], -1).astype(f32), cv2.COLOR_HSV2BGR); x = x * (1 - k[..., None]) + y * k[..., None]
        s = G(x, 2); F = D * sm(s[..., 2] - s[..., 1], .16, .30) * sm(s[..., 2], .35, .55); F = cv2.morphologyEx(F, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); F0 = F; F = F * (1 - sm((X - .565 * W) / (.115 * W) - (Y - .53 * H) / (.34 * H), -.10, .10)) if n == 1459 else F; r = 11. if n == 1458 else 19.; Fb = G(F, r)[..., None]; C = G(x * F[..., None], r) / np.maximum(Fb, 1e-3); C = np.where(Fb > .02, C, x); bg = G(x * (1 - F[..., None]), 34) / np.maximum(G(1 - F, 34)[..., None], 1e-3); fd = G(cv2.dilate(F0, np.ones((15, 15), np.uint8)), 3)[..., None]; bg = G(x * (1 - F0[..., None]), 34) / np.maximum(G(1 - F0, 34)[..., None], 1e-3); B = x * (1 - fd) + bg * fd; soft = C * Fb + B * (1 - Fb); near = G(cv2.dilate((np.maximum(Fb[..., 0], G(F0, 6)) > .02).astype(f32), np.ones((9, 9), np.uint8)), 6)[..., None]; x = x * (1 - near) + (soft + hp) * near
    if n < 1459: a, m = ribbon(1.0 if n == 1457 else 1.09); x = x * (1 - m) + a * m
    cv2.imwrite(R + O + "/%04d.jpg" % n, (x * 255 + .5).clip(0, 255).astype(np.uint8), [1, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); print(n, "brightness %.1f" % (x.mean() * 255))
