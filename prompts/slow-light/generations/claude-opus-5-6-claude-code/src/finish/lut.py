# Samples Blender's own AgX picture tone into tex/tone.npy so the finishing step can use it outside Blender. python tools/blend.py --who lead finish/lut.py
import bpy, numpy as np, pathlib, PyOpenColorIO as O
R = pathlib.Path(__file__).resolve().parent.parent; cfg = O.Config.CreateFromFile(str(pathlib.Path(bpy.utils.resource_path("LOCAL")) / "datafiles" / "colormanagement" / "config.ocio")); print("views", list(cfg.getViews("sRGB")), "looks", [l.getName() for l in cfg.getLooks()][:12])
n, lo, hi = 65, -13.0, 6.0; g = np.linspace(0, 1, n); a = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3); x = (2 ** (lo + a * (hi - lo))).astype("f4"); out = {}
for name, look in (("medium", "AgX - Medium High Contrast"), ("high", "AgX - High Contrast"), ("base", "")):
    t = O.LookTransform(src="Linear Rec.709", dst="Linear Rec.709", looks=look) if look else None; d = O.DisplayViewTransform(src="Linear Rec.709", display="sRGB", view="AgX"); gt = O.GroupTransform(); y = x.copy()
    vp = O.LegacyViewingPipeline(); vp.setDisplayViewTransform(d); 
    if look: vp.setLooksOverrideEnabled(True); vp.setLooksOverride(look)
    p = vp.getProcessor(cfg).getDefaultCPUProcessor(); p.applyRGB(y); out[name] = np.clip(y, 0, 1).reshape(n, n, n, 3)
np.savez(R / "tex" / "tone.npz", lo=lo, hi=hi, **out); print({k: v[40, 40, 40].tolist() for k, v in out.items()})
