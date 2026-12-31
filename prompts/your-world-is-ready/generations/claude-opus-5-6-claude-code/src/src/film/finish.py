"""finish.py: drawn EXR pictures -> finished jpg pictures with the film's own look (the same colour as Blender's AgX, see join.py colour). Follows a job that is still drawing.

    ./W -m 2 -t 2 src/film/finish.py <folder with f#####.exr> <folder for the jpg> [until=<number of pictures>] [wait=<seconds without a new picture before it gives up, 120>]
"""
import glob
import os
import sys
import time

sys.path.insert(0, "/root/worlds/src")
sys.path.insert(0, "/root/worlds/src/film")
import join


def main():
    import OpenImageIO as oiio
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    o = dict(x.split("=", 1) for x in a if "=" in x)
    src, out = [x for x in a if "=" not in x][:2]
    os.makedirs(out, exist_ok=True)
    want, wait, C, last, n = int(o.get("until", 0)), float(o.get("wait", 120)), join.Colour(), time.time(), 0
    while True:
        new = 0
        for p in sorted(glob.glob(src + "/f*.exr")):
            q = f"{out}/{os.path.basename(p)[:-4]}.jpg"
            if os.path.exists(q) and os.path.getmtime(q) >= os.path.getmtime(p) or time.time() - os.path.getmtime(p) < 2:
                continue
            try:
                im = join.eight(C(join.read(p)[..., :3]), int(os.path.basename(p)[1:6]))
            except Exception as e:                        # still being written
                print("later:", p, e)
                continue
            sp = oiio.ImageSpec(im.shape[1], im.shape[0], 3, "uint8")
            sp.attribute("Compression", "jpeg:94")
            sp.attribute("jpeg:subsampling", "4:4:4")
            i = oiio.ImageOutput.create(q)
            i.open(q + ".part.jpg", sp)
            i.write_image(im)
            i.close()
            os.replace(q + ".part.jpg", q)
            os.utime(q, None)
            new, last = new + 1, time.time()
        n = len(glob.glob(out + "/f?????.jpg"))
        if new:
            print(time.strftime("%H:%M:%S"), "finished", n, flush=True)
        if want and n >= want or not want and not new or time.time() - last > wait:
            break
        time.sleep(1.5)
    print("FINISH", out, n, "pictures")


if __name__ == "__main__":
    main()
