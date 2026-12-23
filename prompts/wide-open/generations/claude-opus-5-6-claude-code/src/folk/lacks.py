"""bash folk/py lacks.py   who has not been through the last step of tuck.py yet (their caches have no "under")"""
import glob, os, zipfile
for f in sorted(glob.glob("/root/work/wideopen/folk/cache/*_*.npz")):
    n = os.path.basename(f)[:-4]
    if not n.startswith(("cl_", "head", "clay")) and "under.npy" not in zipfile.ZipFile(f).namelist():
        print(n, end=" ")
print()
