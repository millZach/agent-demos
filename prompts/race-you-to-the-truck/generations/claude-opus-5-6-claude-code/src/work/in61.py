"""in61.py: pictures between pictures (RIFE, MIT licence), with the known turn of the camera taken out first, and every picture resampled only once.
  in61.py test DIR K0 K1 [nocam]          DIR has double-rate pictures; every odd one is guessed from its two neighbours and compared with the real one
  in61.py make DIR RATE OUT N0 N1 [nocam]   pictures DIR/%04d.jpg numbered by step (RATE per second, 48 or 24) -> OUT/%04d.jpg numbered by 60ths of a second, N0..N1"""
import sys, os, time, numpy as np, cv2, torch
from concurrent.futures import ThreadPoolExecutor
os.environ["FPS"] = "48"; sys.path.insert(0, "/root/collie/work"); sys.path.insert(0, "/root/collie/cache/ComfyUI"); A = sys.argv[:]; sys.argv = ["x"]
import course10 as C
from comfy_extras.frame_interpolation_models.ifnet import IFNet, detect_rife_config
from safetensors.torch import load_file
import torch.nn.functional as F
D = "cuda"; R = "/root/collie/raw/"; E = os.environ.get
def net(name):
    sd = load_file("/root/collie/dl/up/%s.safetensors" % name); sd = {k.replace("module.", "").replace("flownet.", ""): v for k, v in sd.items()}
    for i in range(5): sd = {("blocks.%d.%s" % (i, k[len("block%d." % i):]) if k.startswith("block%d." % i) else k): v for k, v in sd.items()}
    sd = {k: v for k, v in sd.items() if not k.startswith(("teacher.", "caltime."))}; h, c = detect_rife_config(sd); m = IFNet(head_ch=h, channels=c); m.load_state_dict(sd); return m.eval().to(D).float()
def quat(m):
    w = np.sqrt(max(0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2; x = np.sqrt(max(0, 1 + m[0, 0] - m[1, 1] - m[2, 2])) / 2; y = np.sqrt(max(0, 1 - m[0, 0] + m[1, 1] - m[2, 2])) / 2; z = np.sqrt(max(0, 1 - m[0, 0] - m[1, 1] + m[2, 2])) / 2
    return np.array([w, np.copysign(x, m[2, 1] - m[1, 2]), np.copysign(y, m[0, 2] - m[2, 0]), np.copysign(z, m[1, 0] - m[0, 1])])
def mat(q):
    w, x, y, z = q / np.linalg.norm(q); return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def rot(s):          # turn of the camera and focal length at any step s (48 a second, may lie between two)
    i = int(np.clip(np.floor(s), 0, C.N - 2)); a = float(np.clip(s - i, 0, 1)); p, q = quat(np.array(C.cam_rot[i])), quat(np.array(C.cam_rot[i + 1]))
    if (p * q).sum() < 0: q = -q
    return mat(p * (1 - a) + q * a), float(C.lens[i]) * (1 - a) + float(C.lens[i + 1]) * a
class Mid:
    def __init__(s, name="rife_v4.26", cam=True): s.n = net(name); s.cam = cam; s.g = None
    def grid(s, h, w):
        if s.g is None or s.g[0].shape != (h, w): y, x = torch.meshgrid(torch.arange(h, device=D, dtype=torch.float32), torch.arange(w, device=D, dtype=torch.float32), indexing="ij"); s.g = (x, y)
        return s.g
    def place(s, x, y, st, sa, h, w):          # where the point x, y of the picture at step st lies in the picture at step sa (only the turn of the camera and the focal length)
        if not s.cam: return x, y
        (Rt, lt), (Ra, la) = rot(st), rot(sa); ft, fa = lt / 36 * w, la / 36 * w; M = torch.tensor(Ra.T @ Rt, device=D, dtype=torch.float32); dx, dy = (x - (w - 1) / 2) / ft, -(y - (h - 1) / 2) / ft
        X, Y, Z = M[0, 0] * dx + M[0, 1] * dy - M[0, 2], M[1, 0] * dx + M[1, 1] * dy - M[1, 2], M[2, 0] * dx + M[2, 1] * dy - M[2, 2]; Z = torch.clamp(-Z, min=.05); return X / Z * fa + (w - 1) / 2, -Y / Z * fa + (h - 1) / 2
    @staticmethod
    def take(img, x, y, mode="bicubic"): h, w = img.shape[-2:]; return F.grid_sample(img, torch.stack([(2 * x + 1) / w - 1, (2 * y + 1) / h - 1], -1)[None], mode=mode, padding_mode="border", align_corners=False)
    @torch.inference_mode()
    def __call__(s, a, b, sa, sb, st):
        """a, b: 1x3xHxW 0..1 at steps sa, sb -> picture at step st"""
        h, w = a.shape[-2:]; x, y = s.grid(h, w); t = (st - sa) / (sb - sa); q = []
        for im, si in ((a, sa), (b, sb)): px, py = s.place(x, y, st, si, h, w); ok = ((px > -1) & (px < w) & (py > -1) & (py < h)).float()[None, None]; q.append((s.take(im, px, py, "bilinear"), ok))
        (a1, oa), (b1, ob) = q; sm = lambda o: F.avg_pool2d(o, 9, 1, 4, count_include_pad=False); ea, eb = sm(oa) * oa, sm(ob) * ob; a2 = a1 * ea + b1 * (1 - ea); b2 = b1 * eb + a1 * (1 - eb); ph, pw = (64 - h % 64) % 64, (64 - w % 64) % 64; P = lambda z: F.pad(z, (0, pw, 0, ph), mode="replicate"); a2, b2 = P(a2), P(b2)
        n = s.n; H, W = a2.shape[-2:]; ts = torch.full((1, 1, H, W), t, device=D); n._build_warp_grids(H, W, D); f0, f1 = n.encode(a2), n.encode(b2); fl = None; w0, w1 = a2, b2
        for i, bl in enumerate(n.blocks):
            if fl is None: fl, mk, ft = bl(torch.cat((a2, b2, f0, f1, ts), 1), None, scale=n.scale_list[i])
            else: d, mk, ft = bl(torch.cat((w0, w1, n.warp(f0, fl[:, :2]), n.warp(f1, fl[:, 2:4]), ts, mk, ft), 1), fl, scale=n.scale_list[i]); fl = fl + d
            w0, w1 = n.warp(a2, fl[:, :2]), n.warp(b2, fl[:, 2:4])
        fl, mk = fl[..., :h, :w], torch.sigmoid(mk[..., :h, :w]); o = []; edge = lambda px, py: torch.minimum(torch.minimum(px, w - 1 - px), torch.minimum(py, h - 1 - py))[None, None]
        pa, pb = s.place(x, y, st, sa, h, w), s.place(x, y, st, sb, h, w); both = torch.minimum(edge(*pa), edge(*pb)); lo = lambda z: F.avg_pool2d(z, 16, ceil_mode=True, count_include_pad=False); v = lo((both > 12).float()); g = lo(fl * (both > 12).float()); ext = None
        for sg in (3., 10., 30.):          # movement of the part both pictures show, spread outwards
            n_ = int(2.5 * sg) | 1; q = torch.arange(n_, device=D, dtype=torch.float32) - n_ // 2; q = torch.exp(-q * q / (2 * sg * sg)); q /= q.sum(); r_ = n_ // 2
            def bl_(z): c_ = z.shape[1]; z = F.conv2d(F.pad(z, (r_, r_, 0, 0)), q[None, None, None].expand(c_, 1, 1, -1), groups=c_); return F.conv2d(F.pad(z, (0, 0, r_, r_)), q[None, None, :, None].expand(c_, 1, -1, 1), groups=c_)
            bv = bl_(v); e_ = bl_(g) / bv.clamp(min=1e-6); ext = e_ if ext is None else torch.where(have > .02, ext, e_); have = bv if sg == 3. else torch.maximum(have, bv)
        ext = F.interpolate(ext, size=(h, w), mode="bilinear", align_corners=False); u = ((both - 12) / 60).clamp(0, 1); u = u * u * (3 - 2 * u); fl = ext * (1 - u) + fl * u if float((both <= 12).float().mean()) > 0 else fl
        for im, si, j in ((a, sa, 0), (b, sb, 2)): px, py = s.place(x + fl[0, j], y + fl[0, j + 1], st, si, h, w); e = (edge(px, py) / 110).clamp(0, 1); o.append((s.take(im, px, py), e * e * (3 - 2 * e)))
        m = mk * (o[0][1] + 1e-4); k = (1 - mk) * (o[1][1] + 1e-4); m = m + 1e-7; return ((o[0][0] * m + o[1][0] * k) / (m + k)).clamp(0, 1), fl
def rd(d, k): x = cv2.imread(R + d + "/%04d.jpg" % k) if not d.startswith("/") else cv2.imread(d + "/%04d.jpg" % k); return None if x is None else torch.from_numpy(x[..., ::-1].copy()).to(D).permute(2, 0, 1)[None].float() / 255
def im(t): return (t[0].permute(1, 2, 0) * 255 + .5).clamp(0, 255).byte().cpu().numpy()[..., ::-1]
if __name__ == "__main__":
    if A[1] == "test":
        d, k0, k1 = A[2], int(A[3]), int(A[4]); os.makedirs("/root/collie/cache/in60", exist_ok=True)
        for tag, name, cam in (("26cam", "rife_v4.26", True), ("26", "rife_v4.26", False), ("25cam", "rife_v4.25", True), ("25hcam", "rife_v4.25_heavy", True), ("26hcam", "rife_v4.26_heavy", True)):
            m = Mid(name, cam); P = []; t0 = time.time()
            for k in range(k0 | 1, k1, 2):
                a, c, b = rd(d, k - 1), rd(d, k), rd(d, k + 1)
                if a is None or b is None or c is None: continue
                p, fl = m(a, b, k - 1, k + 1, k); P.append(-10 * np.log10(float(((p - c) ** 2).mean()) + 1e-9))
                if k in [int(q) for q in E("SHOW", "").split(",") if q]: cv2.imwrite("/root/collie/cache/in60/%s_%04d_%s.jpg" % (d, k, tag), im(p), [1, 96])
            print("%-8s guessed every second picture: %.2f dB on average, worst %.2f at %d, %.3f s each" % (tag, np.mean(P), np.min(P), (k0 | 1) + 2 * int(np.argmin(P)), (time.time() - t0) / len(P)), flush=True)
    else:
        d, rate, out, n0, n1 = A[2], int(A[3]), A[4], int(A[5]), int(A[6]); m = Mid(E("NET", "rife_v4.26"), "nocam" not in A); os.makedirs(R + out, exist_ok=True); w = ThreadPoolExecutor(8); r = ThreadPoolExecutor(4); C_ = {}; q = 48 // rate; t0 = time.time(); J = []
        def get(k):
            if k not in C_: C_[k] = rd(d, k)
            for z in [z for z in C_ if z < k - 3]: del C_[z]
            return C_[k]
        for n in range(n0, n1 + 1):
            s = n * rate / 60.0; k = int(np.floor(s + 1e-9)); f = s - k; o = R + out + "/%04d.jpg" % n
            if f < 1e-6: p = get(k)
            else:
                a, b = get(k), get(k + 1)
                if b is None: p = a
                elif a is None: p = b
                else: p, _ = m(a, b, k * q, (k + 1) * q, s * q)
            if p is None: print("no picture for", n); continue
            J.append(w.submit(cv2.imwrite, o, im(p), [1, 98]))
        [j.result() for j in J]; print(out, n1 - n0 + 1, "pictures in %.0f s" % (time.time() - t0))
