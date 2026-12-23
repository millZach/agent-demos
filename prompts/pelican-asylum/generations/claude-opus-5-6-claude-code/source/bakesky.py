"""Trace the storm once.  blender -b -P bakesky.py -- <kind>,<kind>.. [w=2048 spl=32 b=5 out=shots]     a look
                      blender -b -P bakesky.py -- <kind>.. final=1                                    into heavens.folder()
kinds: deck scud flash0 flash1 flash2 scudflash0 scudflash1 scudflash2.  bakesky.py -- pack  joins the flash passes."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))
import bpy
import numpy as np
from assets import heavens, render

arg = sys.argv[sys.argv.index('--') + 1:]
o = dict(a.split('=', 1) for a in arg[1:])
final = 'final' in o


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


def store(path, a):
    h, w = a.shape[:2]
    img = bpy.data.images.new('s', w, h, alpha=True, float_buffer=True)
    img.pixels.foreach_set(a.astype(np.float32).ravel())
    st = bpy.context.scene.render.image_settings
    st.file_format, st.color_mode, st.color_depth, st.exr_codec = 'OPEN_EXR', 'RGBA', '16', 'DWAA'
    img.filepath_raw, img.file_format = path, 'OPEN_EXR'
    img.save_render(path, scene=bpy.context.scene) if False else img.save()
    bpy.data.images.remove(img)


out = heavens.folder(True) if final else os.path.abspath(o.get('out', 'shots'))
os.makedirs(out, exist_ok=True)
for kind in arg[0].split(','):
    t0 = time.time()
    if kind == 'pack':
        # a strike runs over four decades: squeeze them, and put its brightest cloud at 1
        ref = [np.percentile(load(os.path.join(out, 'flash%d.exr' % i))[..., 1], 99.6) for i in range(3)]
        for name in ('flash', 'scudflash'):
            p = [np.minimum((np.maximum(load(os.path.join(out, '%s%d.exr' % (name, i)))[..., 1], 0) / ref[i]) ** 0.52, 1.25) for i in range(3)]
            store(os.path.join(out, name + '.exr'), np.stack(p + [np.ones_like(p[0])], axis=-1))
        print('RENDERED packed in %.0f s: %s' % (time.time() - t0, sorted(os.listdir(out))), flush=True)
        continue
    LOOKS = dict(n=((0.0, 1.0, 0.18), 26.0), w=((-1.0, 0.12, 0.08), 35.0), up=((-0.1, 0.55, 0.6), 22.0), m=((-0.255, 0.93, 0.30), 60.0))
    kind, _, look = kind.partition('@')
    big = 8192 if kind == 'deck' else 6144 if kind == 'scud' else 4096
    sc = heavens.scene(kind, int(o.get('w', big if final else 2048)), int(o.get('spl', 160 if final else 32)), int(o.get('b', 5)), LOOKS.get(look))
    for k in ('volume_step_rate',):
        if k in o:
            setattr(sc.cycles, k, float(o[k]))
    st = sc.render.image_settings
    st.file_format, st.color_mode, st.color_depth, st.exr_codec = 'OPEN_EXR', 'RGBA', '16', 'DWAA'
    path = os.path.join(out, 'sky-' * (not final) + kind + look + o.get('tag', '') + '.exr')
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    a = load(path)
    print('RENDERED %s in %.0f s, mean %.4f, 99%% %.4f, cover %.2f' % (os.path.basename(path), time.time() - t0, a[..., :3].mean(),
                                                                    np.percentile(a[..., 1], 99), a[..., 3].mean()), flush=True)
    if not final:
        k = float(o.get('gain', 0.55 / max(np.percentile(a[..., 1], 99), 1e-9)))
        x = np.clip(a[..., :3] * k, 0, None)
        x = (x / (1 + x)) ** (1 / 2.2)
        render.write_png(path[:-4] + '.png', (np.clip(x[::-1], 0, 1) * 255).astype(np.uint8))
