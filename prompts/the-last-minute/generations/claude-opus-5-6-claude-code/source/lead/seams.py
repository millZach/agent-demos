"""the hidden joins: the same moment drawn from the piece before and from the piece after. python lead/seams.py run <res> <spp> [cut numbers]   then   python lead/seams.py look
run: one Blender for each side. look: compares the pairs and writes out/seam/sheet.jpg (before | after | difference x4)"""
import sys, subprocess, os
ORDER = ['roof', 'fall', 'well', 'swap', 'years', 'dive', 'stone', 'rise', 'new', 'up', 'tick', 'midnight']; CUT = [4.6, 7.86, 15.9, 24.1, 31.9, 35.4, 37.7, 40.1, 48.4, 51.8, 56.0]
if sys.argv[1] == 'run':
    res, spp = sys.argv[2], sys.argv[3]; which = [int(x) for x in sys.argv[4:]] or range(11); jobs = []
    for i in which:
        for s in (ORDER[i], ORDER[i + 1]): jobs.append(f'tools/b src/film.py -- --at {CUT[i] - .025:.4f} {CUT[i] + .025:.4f} --seg {s} --res {res} --spp {spp} --redo --out out/seam/{i:02d}_{s} > out/seam/log_{i:02d}_{s}.txt 2>&1; echo {i} {s} exit $?')
    os.makedirs('out/seam', exist_ok=True); n = int(os.environ.get('N', '2')); subprocess.run(['xargs', '-P', str(n), '-I{}', 'bash', '-c', '{}'], input='\n'.join(jobs), text=True)
else:
    import numpy as np, glob; from PIL import Image, ImageDraw
    rows = []
    for i in range(11):
        a, b = (sorted(glob.glob(f'out/seam/{i:02d}_{s}/*.jpg')) for s in (ORDER[i], ORDER[i + 1]))
        if not a or not b: continue
        for p, q in zip(a, b):
            x, y = (np.asarray(Image.open(f).convert('RGB').resize((640, 360))).astype(float) for f in (p, q)); d = np.abs(x - y); bx, by = x.mean(), y.mean(); blk = np.abs(x.reshape(18, 20, 32, 20, 3).mean((1, 3, 4)) - y.reshape(18, 20, 32, 20, 3).mean((1, 3, 4)))
            print(f'{CUT[i]:5.2f} {ORDER[i]:6s}|{ORDER[i + 1]:8s} brightness {bx:5.1f} {by:5.1f}  mean difference {d.mean():5.2f}  worst patch {blk.max():5.1f} at {tuple(int(v) for v in np.unravel_index(blk.argmax(), blk.shape))[::-1]}{"   <--" if blk.max() > 12 or abs(bx - by) > 2 else ""}')
        im = Image.new('RGB', (1920, 360)); [im.paste(Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)), (k * 640, 0)) for k, v in enumerate((x, y, d * 4))]; ImageDraw.Draw(im).text((8, 6), f'{CUT[i]} {ORDER[i]} | {ORDER[i + 1]} | difference x4', fill=(255, 255, 0)); rows.append(im)
    if rows: S = Image.new('RGB', (1920, 360 * len(rows))); [S.paste(r, (0, 360 * k)) for k, r in enumerate(rows)]; S.save('out/seam/sheet.jpg', quality=88)
