"""Several builders in one job: ./W -m 4 -t 4 -p src/reef/builds.py "animal_build head mantle" "doll_build" ..."""
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
for a in sys.argv[1:]:
    w = a.split()
    r = subprocess.run([sys.executable, f"{here}/{w[0]}.py"] + w[1:])
    print("DONE" if r.returncode == 0 else "FAILED", a, flush=True)
