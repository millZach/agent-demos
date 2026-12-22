"""Runs one of the sky's own preparation scripts under the shared lock: SRC=src/parts/sky_bake bash tools/still.sh <script.py> [args]"""
import sys, os, runpy
q = sys.argv[sys.argv.index('--') + 1:]; here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.dirname(here), os.path.dirname(os.path.dirname(here))]; sys.argv = q; runpy.run_path(os.path.join(here, q[0]), run_name='__main__')
