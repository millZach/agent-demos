"""src/render.py without a card: small pictures on 4 threads while the cards belong to others.
  python tools/farm.py --who space --get look/space/c1 -- 'bash space/cpu.sh "1776,1790-1846:7" 384x216 8 look/space/c1'"""
import os, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import look
_s = look.setup
def setup(*a, **k):
    s = _s(*a, **k); s.cycles.device = "CPU"; s.cycles.denoising_use_gpu = False; s.render.threads_mode = "FIXED"; s.render.threads = 4
    b = os.environ.get("BORDER")          # BORDER=x0,y0,x1,y1 (0..1, from the lower left): only this part of the picture, the rest stays black
    if b: s.render.use_border = True; s.render.use_crop_to_border = False; s.render.border_min_x, s.render.border_min_y, s.render.border_max_x, s.render.border_max_y = (float(v) for v in b.split(","))
    return s
look.setup = setup
exec(compile(open("/root/work/wideopen/src/render.py").read(), "render.py", "exec"))
