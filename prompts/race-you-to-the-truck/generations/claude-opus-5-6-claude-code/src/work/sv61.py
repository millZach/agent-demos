"""sv61.py IN OUT N0 N1 [CHUNK OVERLAP]: one stretch of the film sharper and larger with SeedVR2 7B (Apache 2.0, one step). raw/IN/%04d.jpg (cut to 1920x1080) -> raw/OUT/%04d.jpg, 2560x1440.
Brightness and colour of larger areas stay those of the approved picture (sigma CSIG points). env M model, SEED, CSIG"""
import sys, os, time, cv2, numpy as np, gc
A = sys.argv[:]; sys.argv = ["x"]; sys.path.insert(0, os.environ.get("COMFY", "/root/collie/cache/ComfyUI")); os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
import torch, torch.nn.functional as F
import comfy.sd, comfy.utils, comfy.model_management as mm, nodes
from comfy_extras import nodes_seedvr as sv
from concurrent.futures import ThreadPoolExecutor
E = os.environ.get; R = E("RAW", "/root/collie/raw/"); U = E("UP", "/root/collie/dl/up/"); W, H = 2560, 1440; M = E("M", "seedvr2_7b_fp16"); SEED = int(E("SEED", 7)); CS = float(E("CSIG", 14))
WHAT, i_, o_, a, b = A[1], A[2], A[3], int(A[4]), int(A[5]); CH, OV = int(E("CH", 45)), int(E("OV", 2)); os.makedirs(R + o_, exist_ok=True); os.makedirs(R + o_ + "_lat", exist_ok=True); ks = list(range(a, b + 1)); LAT = R + o_ + "_lat/%04d_%04d.pt" % (a, b); T0 = time.time()
def say(*q): print("%5.1f s" % (time.time() - T0), *q, "| card %.1f GB now, %.1f at most" % (torch.cuda.memory_allocated() / 1e9, torch.cuda.max_memory_allocated() / 1e9), flush=True)
def rd(k): x = cv2.imread(R + i_ + "/%04d.jpg" % k); h, w = x.shape[:2]; c = (h - w * 9 // 16) // 2; x = x[c:h - c] if c > 0 else x; return cv2.resize(x, (W, H), interpolation=cv2.INTER_LANCZOS4)[..., ::-1].copy()
def gk(s): n = int(3 * s) | 1; q = torch.arange(n, device="cuda", dtype=torch.float32) - n // 2; q = torch.exp(-q * q / (2 * s * s)); return q / q.sum()
def low(x):          # wide blur, done on a quarter of the size
    y = F.avg_pool2d(x, 4); k = gk(CS / 4); n = len(k) // 2; y = F.conv2d(F.pad(y, (n, n, 0, 0), mode="replicate"), k[None, None, None].expand(3, 1, 1, -1), groups=3); y = F.conv2d(F.pad(y, (0, 0, n, n), mode="replicate"), k[None, None, :, None].expand(3, 1, -1, 1), groups=3); return F.interpolate(y, size=x.shape[-2:], mode="bilinear", align_corners=False)
def read(): 
    with ThreadPoolExecutor(8) as ex: return np.stack(list(ex.map(rd, ks)))
def draw():
    raw = read(); x = torch.from_numpy(raw).to(torch.float16).div_(255); vae = comfy.sd.VAE(sd=comfy.utils.load_torch_file(U + "seedvr2_ema_vae_fp16.safetensors")); say("read", len(ks))
    n = len(ks); pad = (4 - (n - 1) % 4) % 4; x = torch.cat([x, x[-1:].expand(pad, -1, -1, -1)]) if pad else x; lat = {"samples": vae.encode(x)}; del x, raw; gc.collect(); say("packed", tuple(lat["samples"].shape)); mm.unload_all_models(); mm.soft_empty_cache()
    model = comfy.sd.load_diffusion_model(U + M + ".safetensors"); say("model read"); ch, ov = sv.SeedVR2TemporalChunk.execute(lat, OV, {"chunking_mode": "manual", "frames_per_chunk": CH}).args; out = []
    for c in ch: q = sv.SeedVR2Conditioning.execute(model, c).args; out.append(nodes.common_ksampler(model, SEED, 1, 1.0, "euler", "simple", q[0], q[1], c, denoise=1.0)[0])
    m = sv.SeedVR2TemporalMerge.execute(out, [ov]).args[0]["samples"]; torch.save(m.half().cpu(), LAT); say("DRAWN in", len(ch), "blocks", LAT)
def unpack(vae, m, tx, ty, ol): return vae.decode(m) if not tx else vae.decode_tiled(m, tile_x=tx, tile_y=ty, overlap=ol)
def save(y, raw):
    ex = ThreadPoolExecutor(8); J = []
    for j, k in enumerate(ks):
        p = y[j].to("cuda").float().permute(2, 0, 1)[None][:, :, :H, :W]; o = torch.from_numpy(raw[j]).to("cuda").permute(2, 0, 1)[None].float() / 255; p = p + low(o - p); J.append(ex.submit(cv2.imwrite, R + o_ + "/%04d.jpg" % k, (p[0].permute(1, 2, 0) * 255 + .5).clamp(0, 255).byte().cpu().numpy()[..., ::-1], [1, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]))
    [q.result() for q in J]
def opened():
    m = torch.load(LAT).float(); vae = comfy.sd.VAE(sd=comfy.utils.load_torch_file(U + "seedvr2_ema_vae_fp16.safetensors")); y = unpack(vae, m, int(E("TX", 168)), int(E("TY", 180)), int(E("OL", 16))); y = y.reshape(-1, *y.shape[-3:])[:len(ks)]; say("unpacked", tuple(y.shape)); save(y, read()); say("DONE %s %d-%d, %.2f s for each picture" % (o_, a, b, (time.time() - T0) / len(ks)))
def bench():
    m = torch.load(LAT).float(); vae = comfy.sd.VAE(sd=comfy.utils.load_torch_file(U + "seedvr2_ema_vae_fp16.safetensors")); ref = None
    for tx, ty, ol in ((168, 180, 16), (120, 180, 20), (96, 96, 12), (168, 96, 12)):
        t = time.time(); torch.cuda.reset_peak_memory_stats(); y = unpack(vae, m, tx, ty, ol); y = y.reshape(-1, *y.shape[-3:])[:len(ks)].float(); say("tiles %d x %d: %.2f s for each picture" % (tx, ty, (time.time() - t) / len(ks)), "" if ref is None else "difference to the first %.2f of 255" % (float((y - ref).abs().mean()) * 255)); ref = y if ref is None else ref
with torch.inference_mode(): {"draw": draw, "open": opened, "bench": bench}[WHAT]()
