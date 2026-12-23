"""CPU: turn the linear pictures build.py wrote (NNNNN.exr with NNNNN.json) into finished ones (NNNNN.png).

    blender -b --factory-startup -t 2 --python film/develop.py -- <dir> --share 3/16 [--watch] [--keep]

--share i/n: this worker's part of the frames, so n of them can run at once. --watch: keep going until <dir>/STOP is
there and nothing is left. The .exr goes once its .png is written, unless --keep.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from assets import render  # noqa: E402

arg = sys.argv[sys.argv.index('--') + 1:]
folder = Path(arg[0]).resolve()
i, n = (int(x) for x in arg[arg.index('--share') + 1].split('/')) if '--share' in arg else (0, 1)
watch, keep = '--watch' in arg, '--keep' in arg
render.clear()
done = 0
while True:
    stop = (folder / 'STOP').exists() or not watch
    left = [p for p in sorted(folder.glob('*.json')) if int(p.name[:5]) % n == i and not p.with_suffix('.png').exists()]
    for note in left:
        exr = note.with_suffix('.exr')
        if not exr.exists():
            continue
        clock, how = time.time(), json.loads(note.read_text())
        raw, part = str(note.with_suffix('.raw.png')), str(note.with_suffix('.part.png'))
        render.develop(str(exr), raw, how['exposure'])
        render.finish(raw, part, seed=how['seed'], bloom=how['bloom'])
        os.replace(part, note.with_suffix('.png'))
        os.remove(raw)
        if not keep:
            os.remove(exr)
        done += 1
        print('DEVELOPED %s %.1f s' % (note.stem, time.time() - clock), flush=True)
    if stop and not left:
        break
    if not left:
        time.sleep(2)
print('DONE developed %d' % done, flush=True)
