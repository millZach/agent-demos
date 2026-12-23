"""Our own laughing face in the cup with other strengths of the muscles, side by side:  tools/b light lead/cupface.py -- us cup now,a,b 640x360 24 _try      T=56.55 in the environment picks the moment"""
import os, sys
H = "/root/work/wideopen"; sys.path[:0] = [H + "/src", H + "/face"]
import acting
t = float(os.environ.get("T", 56.55)); v = acting.face("us", t); print("now", {k: round(x, 2) for k, x in v.items() if abs(x) > .01})
A = dict(v, wide=0., squint=.30, brow_r=.40, brow_l=.35); B = dict(v, wide=0., squint=.48, brow_r=.34, brow_l=.29, smile_r=1.05, smile_l=.95); C = dict(v, wide=0., squint=.40, brow_r=.52, brow_l=.46, smile_r=1.05, smile_l=.95)
s = open(H + "/face/shots.py").read().replace("def main():", "FACES.update(XTRA)\n\n\ndef main():", 1); exec(compile(s, "shots", "exec"), dict(__name__="shots", XTRA=dict(now=v, a=A, b=B, c=C)))
