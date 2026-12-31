"""Drives ComfyUI (127.0.0.1:8188) for LTX-2.5 distilled: text to video, optional pictures at given frames.
python3 ltx2.py --name x --prompt-file p.txt --size 1280x704 --sec 5 --seed 1 [--img FILE FRAME STRENGTH ...]"""
import json, urllib.request, time, argparse, sys, os, shutil
ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--prompt-file"); ap.add_argument("--prompt"); ap.add_argument("--size", default="1280x704")
ap.add_argument("--sec", type=float, default=5); ap.add_argument("--fps", type=int, default=24); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--img", nargs=3, action="append", default=[])
ap.add_argument("--neg", default="pc game, console game, video game, cartoon, childish, ugly, cgi, 3d render"); ap.add_argument("--wait", type=int, default=0); ap.add_argument("--layout", help="rough 3D film whose camera and movement are followed (add-on Layout To Render)"); ap.add_argument("--lay-strength", type=float, default=1.0); ap.add_argument("--lay2", type=int, default=1, help="also follow it in the second pass"); ap.add_argument("--lora", type=float, default=1.0)
ap.add_argument("--init", help="film whose movement is kept (video to video)"); ap.add_argument("--start", type=float, default=0.975, help="how much noise covers the init film")
ap.add_argument("--keep", help="mask film: white = free, darker = stays closer to the init film"); ap.add_argument("--end", help="film (8k+1 pictures) the clip has to end with"); ap.add_argument("--mix", help="mask film for the second pass: dark parts come from the init film in full size"); ap.add_argument("--mixs", type=float, default=.7, help="how little noise those parts get (1 = none)"); ap.add_argument("--keep2", type=float, default=.6, help="how much of the mask counts in the second pass"); ap.add_argument("--pin", help="film (8k+1 pictures) that stays exactly at the start"); a = ap.parse_args(); W, H = map(int, a.size.split("x")); n = int(round(a.sec * a.fps / 8)) * 8 + 1; text = a.prompt or open(a.prompt_file).read().strip()
U = "http://127.0.0.1:8188"
def node(t, **k): return {"class_type": t, "inputs": k}
g = {
 "unet": node("UNETLoader", unet_name="ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors", weight_dtype="default"),
 "clip": node("CLIPLoader", clip_name="gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors", type="ltxv", device="default"),
 "vae": node("VAELoader", vae_name="ltx-2.5-video-vae-bf16.safetensors"), "avae": node("VAELoader", vae_name="ltx-2.5-audio-vae-bf16.safetensors"),
 "ups": node("LatentUpscaleModelLoader", model_name="ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors"),
 "pos": node("CLIPTextEncode", clip=["clip", 0], text=text), "neg": node("CLIPTextEncode", clip=["clip", 0], text=a.neg),
 "cond": node("LTXVConditioning", positive=["pos", 0], negative=["neg", 0], frame_rate=float(a.fps)),
 "lat": node("EmptyLTXVLatentVideo", width=W // 2, height=H // 2, length=n, batch_size=1), "alat": node("LTXVEmptyLatentAudio", audio_vae=["avae", 0], frames_number=n if n <= 1000 else (n + 1) // 2, frame_rate=a.fps if n <= 1000 else a.fps // 2, batch_size=1),
}
def guide(tag, cond, lat, imgs):
    """pictures pinned to frames (frame 0 = first)"""
    for i, (f, fr, st) in enumerate(imgs):
        k = "%s_g%d" % (tag, i); base = "in_" + os.path.basename(f); shutil.copy(f, "/root/collie/cache/ComfyUI/input/" + base)
        g[k + "i"] = node("LoadImage", image=base)
        g[k] = node("LTXVAddGuide", positive=[cond[0], cond[1]], negative=[cond[0], cond[1] + 1], vae=["vae", 0], latent=lat, image=[k + "i", 0], frame_idx=int(fr), strength=float(st)); cond = (k, 0); lat = [k, 2]
    return cond, lat
MODEL = ["unet", 0]
def keep(tag, lat, share):
    """snout and legs stay closer to the start film than the rest"""
    if not a.keep: return lat
    if "kpv" not in g:
        base = "keep_" + a.name + os.path.splitext(a.keep)[1]; shutil.copy(a.keep, "/root/collie/cache/ComfyUI/input/" + base); g["kpv"] = node("LoadVideo", file=base); g["kpc"] = node("GetVideoComponents", video=["kpv", 0])
    g[tag] = node("CollieKeep", latent=lat, mask_images=["kpc", 0], share=float(share)); return [tag, 0]
def mix(tag, lat):
    """second pass: snout and legs from the start film in full size"""
    if not a.mix: return keep("keep2", lat, a.keep2)
    base = "mix_" + a.name + os.path.splitext(a.mix)[1]; shutil.copy(a.mix, "/root/collie/cache/ComfyUI/input/" + base); g["mxv"] = node("LoadVideo", file=base); g["mxc"] = node("GetVideoComponents", video=["mxv", 0])
    g["inb"] = node("ImageScale", image=["inc", 0], upscale_method="bicubic", width=W, height=H, crop="center"); g["inB"] = node("VAEEncode", pixels=["inb", 0], vae=["vae", 0]); g[tag] = node("CollieMix", latent=lat, source=["inB", 0], mask_images=["mxc", 0], share=float(a.mixs)); return [tag, 0]
def pin(tag, lat):
    """the first pictures stay as they are, the rest continues their movement"""
    if not a.pin: return lat
    if "pnv" not in g:
        base = "pin_" + a.name + os.path.splitext(a.pin)[1]; shutil.copy(a.pin, "/root/collie/cache/ComfyUI/input/" + base); g["pnv"] = node("LoadVideo", file=base); g["pnc"] = node("GetVideoComponents", video=["pnv", 0])
    g[tag] = node("LTXVImgToVideoInplace", vae=["vae", 0], image=["pnc", 0], latent=lat, strength=1.0, bypass=False); return [tag, 0]
def end(tag, lat):
    """the last pictures are those of the part that comes next"""
    if not a.end: return lat
    if "env" not in g:
        base = "end_" + a.name + os.path.splitext(a.end)[1]; shutil.copy(a.end, "/root/collie/cache/ComfyUI/input/" + base); g["env"] = node("LoadVideo", file=base); g["enc"] = node("GetVideoComponents", video=["env", 0])
    g[tag] = node("CollieEnd", vae=["vae", 0], image=["enc", 0], latent=lat); return [tag, 0]
def follow(tag, cond, lat, w, h):
    """the rough film as a guide for the whole length"""
    g[tag + "s"] = node("ImageScale", image=["lyc", 0], upscale_method="area", width=w, height=h, crop="center")
    g[tag] = node("LTXAddVideoICLoRAGuide", positive=[cond[0], cond[1]], negative=[cond[0], cond[1] + 1], vae=["vae", 0], latent=lat, image=[tag + "s", 0], frame_idx=0, strength=a.lay_strength, latent_downscale_factor=["lora", 1], crop="disabled", use_tiled_encode=False, tile_size=256, tile_overlap=64)
    return (tag, 0), [tag, 2]
if a.layout:
    base = "lay_" + a.name + os.path.splitext(a.layout)[1]; shutil.copy(a.layout, "/root/collie/cache/ComfyUI/input/" + base)
    g["lyv"] = node("LoadVideo", file=base); g["lyc"] = node("GetVideoComponents", video=["lyv", 0]); g["lora"] = node("LTXICLoRALoaderModelOnly", model=["unet", 0], lora_name="l2r.safetensors", strength_model=a.lora); MODEL = ["lora", 0]
c1, l1 = guide("a", ("cond", 0), end("end1", pin("pin1", keep("keep1", ["lat", 0], 1.0))), a.img)
if a.layout: c1, l1 = follow("la", c1, l1, W // 2, H // 2)
g["av1"] = node("LTXVConcatAVLatent", video_latent=l1, audio_latent=["alat", 0])
g["gd1"] = node("LTXVDualCFGGuider", model=MODEL, positive=[c1[0], 0], negative=[c1[0], 1], video_cfg=1.0, audio_cfg=1.0) 
if a.init:
    base = "init_" + a.name + os.path.splitext(a.init)[1]; shutil.copy(a.init, "/root/collie/cache/ComfyUI/input/" + base)
    g["ini"] = node("LoadVideo", file=base); g["inc"] = node("GetVideoComponents", video=["ini", 0]); g["ins"] = node("ImageScale", image=["inc", 0], upscale_method="area", width=W // 2, height=H // 2, crop="center")
    g["inl"] = node("VAEEncode", pixels=["ins", 0], vae=["vae", 0]); g["lat"] = None
g["n1"] = node("RandomNoise", noise_seed=a.seed); g["n2"] = node("RandomNoise", noise_seed=42); g["smp"] = node("KSamplerSelect", sampler_name="euler_ancestral")
SG = [1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0]
if a.init: SG = [a.start] + [x for x in SG if x < a.start - 1e-4]
g["sg1"] = node("ManualSigmas", sigmas=", ".join("%g" % x for x in SG)); g["sg2"] = node("ManualSigmas", sigmas="0.85, 0.7250, 0.4219, 0.0")
g["s1"] = node("SamplerCustomAdvanced", noise=["n1", 0], guider=["gd1", 0], sampler=["smp", 0], sigmas=["sg1", 0], latent_image=["av1", 0]); g["sep1"] = node("LTXVSeparateAVLatent", av_latent=["s1", 0]); v1 = ["sep1", 0]; cc = c1
if a.img or a.layout: g["crop"] = node("LTXVCropGuides", positive=[c1[0], 0], negative=[c1[0], 1], latent=["sep1", 0]); v1 = ["crop", 2]; cc = ("crop", 0)
g["up"] = node("LTXVLatentUpsampler", samples=v1, upscale_model=["ups", 0], vae=["vae", 0]); c2, l2 = guide("b", cc, end("end2", pin("pin2", mix("mix2", ["up", 0]))), a.img)
if a.layout and a.lay2: c2, l2 = follow("lb", c2, l2, W, H)
g["av2"] = node("LTXVConcatAVLatent", video_latent=l2, audio_latent=["sep1", 1]); g["gd2"] = node("LTXVDualCFGGuider", model=MODEL, positive=[c2[0], 0], negative=[c2[0], 1], video_cfg=1.0, audio_cfg=1.0)
g["s2"] = node("SamplerCustomAdvanced", noise=["n2", 0], guider=["gd2", 0], sampler=["smp", 0], sigmas=["sg2", 0], latent_image=["av2", 0]); g["sep2"] = node("LTXVSeparateAVLatent", av_latent=["s2", 0]); v2 = ["sep2", 0]
if a.img or (a.layout and a.lay2): g["crop2"] = node("LTXVCropGuides", positive=[c2[0], 0], negative=[c2[0], 1], latent=["sep2", 0]); v2 = ["crop2", 2]
g["dec"] = node("VAEDecodeTiled", samples=v2, vae=["vae", 0], tile_size=512, overlap=64, temporal_size=64, temporal_overlap=16); g["ad"] = node("LTXVAudioVAEDecode", samples=["sep2", 1], audio_vae=["avae", 0])
g["vid"] = node("CreateVideo", images=["dec", 0], audio=["ad", 0], fps=float(a.fps)); g["save"] = node("SaveVideo", video=["vid", 0], filename_prefix="clips/" + a.name, format="auto", codec="auto")
if a.init:                       # the empty latent is replaced by the encoded film everywhere
    del g["lat"]
    for k in g.values():
        for q, v in k["inputs"].items():
            if v == ["lat", 0]: k["inputs"][q] = ["inl", 0]
def call(p, d=None): return json.loads(urllib.request.urlopen(urllib.request.Request(U + p, json.dumps(d).encode() if d else None, {"Content-Type": "application/json"}), timeout=30).read())
try: r = call("/prompt", {"prompt": g, "front": bool(os.environ.get("FRONT"))})
except urllib.error.HTTPError as e: print("REFUSED", e.read().decode()[:3000]); sys.exit(1)
pid = r["prompt_id"]; print("queued", a.name, "%dx%d %d frames" % (W, H, n), pid, flush=True); t0 = time.time()
while a.wait and time.time() - t0 < a.wait:
    h = call("/history/" + pid)
    if pid in h:
        s = h[pid]["status"]; print(s.get("status_str"), "%.0f s" % (time.time() - t0)); 
        if s.get("status_str") == "error": print(json.dumps([m for m in s["messages"] if m[0] == "execution_error"])[:1800])
        break
    time.sleep(1)
