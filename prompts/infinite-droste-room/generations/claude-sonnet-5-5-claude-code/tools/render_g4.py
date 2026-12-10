"""Render the film in segments, so a dropped session only loses one, then join them and add the music.

  python tools/render_g4.py [--w 3840] [--fps 60] [--crf 18] [--seg 5] [--only 0,4,8 | --join]
"""
import argparse
import math
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from film import DURATION, MUSIC, film, gpu_name, grab  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--w", type=int, default=3840)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--seg", type=int, default=5)
    ap.add_argument("--only", help="render just these segments, for running several processes at once")
    ap.add_argument("--join", action="store_true", help="join finished segments and add the music, render nothing")
    a = ap.parse_args()
    width, height = a.w, a.w * 9 // 16
    out = Path("out/g4")
    out.mkdir(parents=True, exist_ok=True)
    total, per = DURATION * a.fps, a.seg * a.fps
    count = math.ceil(total / per)
    segs = [(i, out / f"seg_{height}p{a.fps}_{i:02d}.mp4", i * per, min(total, (i + 1) * per)) for i in range(count)]
    wanted = {int(v) for v in a.only.split(",")} if a.only else range(count)
    todo = [] if a.join else [s for s in segs if s[0] in wanted and not s[1].exists()]
    if todo:
        with film(width, height) as (page, errors):
            gpu = gpu_name(page)
            print("GPU:", gpu, flush=True)
            if "NVIDIA" not in gpu:
                raise SystemExit("not drawing on the NVIDIA card; refusing to render")
            start, done = time.time(), 0
            for i, path, first, last in todo:
                part = path.with_name(path.stem + ".part.mp4")
                ff = subprocess.Popen(
                    ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(a.fps), "-i", "-",
                     # the captured JPEGs are full-range BT.601; HD players expect limited BT.709
                     "-vf", "scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                     "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                     "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), str(part)],
                    stdin=subprocess.PIPE,
                )
                for f in range(first, last):
                    ff.stdin.write(grab(page, f / a.fps, "image/jpeg", 0.97))
                    done += 1
                    if done % 60 == 0:
                        print(f"frame {f + 1}/{total}, {(time.time() - start) / done:.3f} s a frame", flush=True)
                ff.stdin.close()
                if ff.wait() != 0:
                    raise SystemExit("ffmpeg failed")
                part.replace(path)
                print(f"segment {i + 1}/{count} done", flush=True)
            print("console errors/warnings:", errors[:10], flush=True)

    if a.only:
        return
    missing = [path.name for _, path, _, _ in segs if not path.exists()]
    if missing:
        raise SystemExit(f"missing segments: {missing}")
    listing = out / "segments.txt"
    listing.write_text("".join(f"file '{path.name}'\n" for _, path, _, _ in segs))
    final = out / f"infinite-droste-room-{height}p{a.fps}.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
         "-ss", "0.5", "-t", str(DURATION), "-i", str(MUSIC), "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final)],
        check=True,
    )
    print("DONE", final, final.stat().st_size, "bytes", flush=True)


if __name__ == "__main__":
    main()
