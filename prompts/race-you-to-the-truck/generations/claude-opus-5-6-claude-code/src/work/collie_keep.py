"""CollieKeep: parts of the picture keep more of the start film (mask film: white = free, darker = stays closer).
CollieMix: in the second pass the marked parts come from the start film in full size (mask film: darker = more of it) and get only little noise."""
import torch, torch.nn.functional as F
def cells(img, n, h, w, top=.55):
    """one mask per latent picture (1, then 8 pictures each)"""
    m = img[..., 0].float().cpu(); N = m.shape[0]; g = []
    for k in range(n):
        a, b = (0, 1) if k == 0 else (1 + 8 * (k - 1), 1 + 8 * k); q = m[min(a, N - 1):max(min(b, N), min(a, N - 1) + 1)]; g.append(top * q.min(0).values + (1 - top) * q.mean(0))
    return F.interpolate(torch.stack(g)[:, None], size=(h, w), mode="area")[:, 0][None, None]
def old(latent, m):
    o = latent.get("noise_mask")
    if o is None: return m
    o = o.float().cpu(); o = o.reshape(1, 1, -1, *o.shape[-2:]) if o.ndim < 5 else o; return m * o.amax((-2, -1), keepdim=True)
class CollieKeep:
    @classmethod
    def INPUT_TYPES(s): return {"required": {"latent": ("LATENT",), "mask_images": ("IMAGE",), "share": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 1.0, "step": 0.01})}}
    RETURN_TYPES = ("LATENT",); FUNCTION = "go"; CATEGORY = "collie"
    def go(self, latent, mask_images, share=1.0):
        x = latent["samples"]; B, _, n, h, w = x.shape; m = 1 - (1 - cells(mask_images, n, h, w)) * share; m = old(latent, m.expand(B, 1, n, h, w).clone()); o = dict(latent); o["noise_mask"] = m; print("CollieKeep", tuple(m.shape), "least %.2f mean %.2f" % (float(m[:, :, 3:].min()) if n > 3 else -1, float(m.mean()))); return (o,)
class CollieMix:
    @classmethod
    def INPUT_TYPES(s): return {"required": {"latent": ("LATENT",), "source": ("LATENT",), "mask_images": ("IMAGE",), "share": ("FLOAT", {"default": .7, "min": 0.0, "max": 1.0, "step": 0.01})}}
    RETURN_TYPES = ("LATENT",); FUNCTION = "go"; CATEGORY = "collie"
    def go(self, latent, source, mask_images, share=.7):
        x = latent["samples"]; s = source["samples"].to(x.device, x.dtype); B, _, n, h, w = x.shape; q = 1 - cells(mask_images, n, h, w); q = q.expand(B, 1, n, h, w).clone(); k = q.to(x.device, x.dtype); o = dict(latent); print("CollieMix", tuple(x.shape), tuple(s.shape), "strength of the two: %.3f %.3f" % (float(x.std()), float(s.std())), "most %.2f mean %.3f" % (float(q.max()), float(q.mean())))
        o["samples"] = x * (1 - k) + s[:, :, :n] * k; o["noise_mask"] = old(latent, 1 - share * q); return (o,)
class CollieEnd:
    """the last pictures of the clip are given (8k+1 pictures; the first of them only helps the encoder)"""
    @classmethod
    def INPUT_TYPES(s): return {"required": {"latent": ("LATENT",), "vae": ("VAE",), "image": ("IMAGE",)}}
    RETURN_TYPES = ("LATENT",); FUNCTION = "go"; CATEGORY = "collie"
    def go(self, latent, vae, image):
        import comfy.utils
        x = latent["samples"].clone(); B, _, n, h, w = x.shape; r = getattr(vae, "downscale_index_formula", None); r = r[1] if r else 32; p = comfy.utils.common_upscale(image.movedim(-1, 1), w * r, h * r, "bilinear", "center").movedim(1, -1)[:, :, :, :3]; t = vae.encode(p).to(x.device, x.dtype); k = t.shape[2] - 1
        m = latent.get("noise_mask"); m = torch.ones(B, 1, n, 1, 1) if m is None else (m.float().cpu().clone() if m.ndim == 5 else m.float().cpu().reshape(1, 1, -1, *m.shape[-2:]).clone()); m = m.expand(B, 1, n, *m.shape[-2:]).clone() if m.shape[2] != n else m
        x[:, :, -k:] = t[:, :, -k:]; m[:, :, -k:] = 0; o = dict(latent); o["samples"] = x; o["noise_mask"] = m; print("CollieEnd", tuple(x.shape), tuple(t.shape), "last", k, "latent pictures given, mask", tuple(m.shape)); return (o,)
NODE_CLASS_MAPPINGS = {"CollieKeep": CollieKeep, "CollieMix": CollieMix, "CollieEnd": CollieEnd}; NODE_DISPLAY_NAME_MAPPINGS = {"CollieKeep": "Collie keep", "CollieMix": "Collie mix"}
