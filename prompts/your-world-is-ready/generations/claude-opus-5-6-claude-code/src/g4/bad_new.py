"""bad_new.py <time as number> <words of bad.py ...> : tools/bad.py for the pictures newer than that moment. The minutes are counted when it really begins, not when it went into the line of W (there it can wait longer than the minutes it was given)"""
import runpy
import sys
import time

a = sys.argv[sys.argv.index("--") + 1:]                      # W starts it inside Blender: our words come after the --
at = float(a[0])
sys.argv = ["tools/bad.py", "--", *a[1:], f"since={(time.time() - at) / 60 + .2:.2f}"]
runpy.run_path("/root/worlds/tools/bad.py", run_name="__main__")
