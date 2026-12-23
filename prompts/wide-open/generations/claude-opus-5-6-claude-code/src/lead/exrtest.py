import os, time
os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2
p = "/root/work/wideopen/out/lidbase.exr"; print("cv2", cv2.__version__, type(cv2.imread(p, cv2.IMREAD_UNCHANGED)), os.path.getsize(p), [l.strip() for l in cv2.getBuildInformation().splitlines() if "EXR" in l])
for n in ("OpenEXR", "OpenImageIO"):
    try:
        m = __import__(n); t = time.time()
        if n == "OpenEXR":
            with m.File(p) as f: a = f.channels(); k = list(a); x = a[k[0]].pixels; print(n, m.__version__, k, x.shape, x.dtype, float(x.max()), round(time.time() - t, 3), "s")
        else:
            x = m.ImageInput.open(p).read_image("float"); print(n, m.__version__, x.shape, x.dtype, float(x.max()), round(time.time() - t, 3), "s")
    except Exception as e: print(n, "no:", repr(e)[:200])
