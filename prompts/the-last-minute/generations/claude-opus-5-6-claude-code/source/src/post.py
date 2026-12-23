"""EXR (linear) to finished picture: exposure, bloom, halation, film curve, vignette, grain. Usage: python post.py in.exr out.jpg [--ev 0] [--frame 0] [--clean]"""
import numpy as np, cv2, argparse, OpenEXR
A = np.array([[0.842479062253094, 0.0423282422610123, 0.0423756549057051], [0.0784335999999992, 0.878468636469772, 0.0784336], [0.0792237451477643, 0.0791661274605434, 0.879142973793104]], np.float32)
B = np.array([[1.19687900512017, -0.0528968517574562, -0.0529716355144438], [-0.0980208811401368, 1.15190312990417, -0.0980434501171241], [-0.0990297440797205, -0.0989611768448433, 1.15107367264116]], np.float32)
def curve(x, power=1.16, sat=1.10):
    x = np.maximum(x @ A, 1e-10); x = np.clip((np.log2(x) + 12.47393) / 16.499999, 0, 1); x2 = x * x; x4 = x2 * x2
    y = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232
    y = np.maximum(y, 0) ** power; l = (y @ np.array([.2126, .7152, .0722], np.float32))[..., None]; y = l + sat * (y - l)
    return np.clip(y @ B, 0, 1)
def finish(img, ev=0.0, frame=0, bloom=0.05, halo=0.02, vig=0.24, grain=0.007, power=1.16, sat=1.10):
    img = np.nan_to_num(np.maximum(img[..., :3], 0).astype(np.float32), posinf=1e4) * 2.0 ** ev; h, w = img.shape[:2]; s = h / 1440
    if bloom:
        hi = np.minimum(img, 60); small = cv2.resize(hi, (w // 4, h // 4), interpolation=cv2.INTER_AREA); acc = 0
        for r, k in ((3, .45), (9, .3), (27, .17), (70, .08)): acc = acc + k * cv2.GaussianBlur(small, (0, 0), max(r * s, .6))
        g = cv2.resize(acc, (w, h), interpolation=cv2.INTER_CUBIC); img = img * (1 - bloom) + g * bloom
        warm = cv2.resize(cv2.GaussianBlur(np.maximum(small - 1.2, 0), (0, 0), max(4 * s, .6)), (w, h), interpolation=cv2.INTER_CUBIC); img = img + halo * warm * np.array([1.0, .32, .10], np.float32)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); r2 = ((x - w / 2) ** 2 + (y - h / 2) ** 2) / (w * w / 4 + h * h / 4); img = img * (1 - vig * r2 ** 1.2)[..., None]
    out = curve(img, power, sat)
    if grain:
        g = np.random.default_rng(1000 + frame).normal(0, 1, (h, w, 3)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), .7 * max(s, .5)) * 1.6; g = g * .35 + g.mean(-1, keepdims=True) * .9
        l = out.mean(-1, keepdims=True); out = out + g * grain * (0.35 + 1.3 * np.sqrt(np.clip(l, 0, 1)) * (1 - l) + .15)
    return np.clip(out, 0, 1)
def read(p): c = OpenEXR.File(p).channels(); return np.asarray((c.get('RGBA') or c.get('RGB') or next(iter(c.values()))).pixels, np.float32)[..., :3]
def write(p, x, q=94):
    x = x[..., ::-1]; cv2.imwrite(p, (x * 65535 + .5).astype(np.uint16) if p.endswith('.png') else (x * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q] if p.endswith('.jpg') else [])
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('src'); a.add_argument('dst'); a.add_argument('--ev', type=float, default=0); a.add_argument('--frame', type=int, default=0); a.add_argument('--clean', action='store_true'); a.add_argument('--power', type=float, default=1.16); a.add_argument('--sat', type=float, default=1.10); a = a.parse_args(); cv2.setNumThreads(4)
    write(a.dst, finish(read(a.src), a.ev, a.frame, power=a.power, sat=a.sat, **(dict(bloom=0, grain=0, vig=0) if a.clean else {})))
