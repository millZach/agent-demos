"""lays the simulated water and mud (splash9.py) over finished pictures: python3 wet_cpu.py BASE_DIR SPRAY_DIR OUT_DIR FIRST LAST [key=value ...]
works in linear light; drops take their light from the bright sky above the trail and from the blurred surroundings"""
import numpy as np, torch, sys, os
from PIL import Image
B, S, O, a, b = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); K = dict(white=.74, env=.26, power=1.0, brown=1.0, only=0); K.update({k: float(v) for k, v in (x.split("=") for x in sys.argv[6:])}); os.makedirs(O, exist_ok=True); dev = "cpu"
def blur(x, s):
    r = int(3 * s); k = torch.exp(-.5 * (torch.arange(-r, r + 1, device=dev) / s) ** 2); k /= k.sum(); x = torch.nn.functional.pad(x[:, None], (r, r, r, r), mode="replicate"); return torch.nn.functional.conv2d(torch.nn.functional.conv2d(x, k[None, None, None]), k[None, None, :, None])[:, 0]
def lin(x): return torch.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
def srgb(x): x = x.clamp(0, 1); return torch.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
V = lambda *c: torch.tensor(c, device=dev)[:, None, None]
for i in range(a, b + 1):
    im = torch.as_tensor(np.asarray(Image.open("%s/%04d.png" % (B, i)).convert("RGB")).copy(), device=dev).permute(2, 0, 1).float() / 255; L = lin(im); f = "%s/%04d.npz" % (S, i)
    if not os.path.exists(f): Image.open("%s/%04d.png" % (B, i)).save("%s/%04d.png" % (O, i)); continue
    s = torch.as_tensor(np.load(f)["s"].astype(np.float32), device=dev) * K["power"]; tau, cl, br, dk = s[:4]; gs = s[4] if len(s) > 4 else 0 * tau; T = torch.exp(-tau); den = tau.clamp_min(1e-5); thick = 1 - torch.exp(-tau / 2.2)
    small = torch.nn.functional.interpolate(L[None], scale_factor=.25, mode="area")[0]; env = torch.nn.functional.interpolate(blur(small, 14)[None], L.shape[1:], mode="bilinear")[0]; Lw = K["white"]
    c = (cl * V(.84, .77, .64) * Lw + br * V(.60, .455, .30) * Lw * (1 - .30 * thick) * K["brown"] + dk * V(.060, .040, .026)) / den; c = c * (1 - K["env"]) + env * K["env"] * ((cl + br) / den).clamp(0, 1.5) + gs / den * (env * 1.0 + V(.80, .82, .80) * Lw * .17)
    out = L * T + c * (1 - T); Image.fromarray((srgb(out).permute(1, 2, 0) * 255 + .5).byte().cpu().numpy()).save("%s/%04d.png" % (O, i))
