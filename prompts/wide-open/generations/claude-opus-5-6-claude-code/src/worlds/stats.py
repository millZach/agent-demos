"""src/render.py with Cycles' own list of what takes the memory: tools/b worlds/stats.py -- --cycles-print-stats worlds 2580 --res 640x360 --spp 4 --force"""
import sys, runpy
sys.argv = [a for a in sys.argv if a != "--cycles-print-stats"]; runpy.run_path("/root/work/wideopen/src/render.py", run_name="__main__")
