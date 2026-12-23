"""Cut and strap on the two straitjackets with the cloth solver, into shots/sewn; copy the results to cache/.  CPU only, no rendering:
  blender -b --factory-startup -P sew_jackets.py -- new old"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bare
from assets import render

for which in sys.argv[sys.argv.index('--') + 1:]:
    t = time.time()
    render.clear()
    b, kind = bare.bird(which)
    kind(b, sew='shots/sewn')
    print('built %s sewn in %.0f s' % (which, time.time() - t), flush=True)
