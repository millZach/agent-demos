"""Puts the finished pictures of the sections into one folder. Where two sections share frames, the first fades into the second, so that no border can show.
  python take/join.py out/final [--need 1-750]        reads out/final/A/png ... out/final/F/png, writes out/final/png/0001.png ...; pictures that are there are left alone (--again makes them anew)
  python take/join.py out/clay2 --every 3 --mp4 out/clay2/clay.mp4 --sound out/sound/slow_light.wav        a quick look at every 3rd frame, 10 pictures a second, with the sound
  python take/join.py out/final60 --fps 60
  python take/join.py out/prev1 --from D=421        section D is only used from frame 421 on, the fade from C into D begins there
Prints how much the two versions of a shared frame differ: they should be alike to about one level."""
import argparse, os, pathlib, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); from sections import SECTIONS, FPS, FRAMES
def main():
    p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("--need", default=f"1-{FRAMES}"); p.add_argument("--fps", type=int, default=FPS, help="60: the pictures were made with film.py --fps 60"); p.add_argument("--every", type=int, default=1); p.add_argument("--again", action="store_true"); p.add_argument("--mp4"); p.add_argument("--sound"); p.add_argument("--from", dest="start", nargs="*", default=[], metavar="D=421", help="use a section only from this frame on; the fade into it begins there"); a = p.parse_args(); start = {n: int(f) for n, f in (q.split("=") for q in a.start)}; O = pathlib.Path(a.out); D = O / "png"; D.mkdir(parents=True, exist_ok=True); f0, f1 = (int(q) for q in a.need.split("-")); miss = []
    names = list(SECTIONS); worst = {}
    for f in range(f0, f1 + 1, a.every):
        g = D / f"{f:04d}.png"
        if g.exists() and not a.again: continue
        own = [n for n in names if max(SECTIONS[n][0], start.get(n, 0)) <= f <= SECTIONS[n][1]]; have = [n for n in own if (O / n / "png" / g.name).exists()]
        if len(have) < len(own): miss.append(f); continue
        tmp = g.with_suffix(".tmp.png")
        if len(own) == 1: shutil.copyfile(O / own[0] / "png" / g.name, tmp)
        else:
            A, B = (np.asarray(Image.open(O / n / "png" / g.name).convert("RGB"), "f4") for n in own); s0 = max(SECTIONS[own[1]][0], start.get(own[1], 0)); u = (f - s0 + 1) / (SECTIONS[own[0]][1] - s0 + 2); w = u * u * (3 - 2 * u); Image.fromarray(np.round(A * (1 - w) + B * w).astype("u1")).save(tmp); d = np.abs(A - B); worst.setdefault("".join(own), []).append((float(d.mean()), float(np.percentile(d, 99.9)), float(d.max())))
        os.replace(tmp, g)
    for k, v in worst.items(): v = np.array(v); print(f"{k[0]} into {k[1]}: {len(v)} shared pictures, differ by {v[:, 0].mean():.2f} levels on average, 99.9 % under {v[:, 1].max():.0f}, largest {v[:, 2].max():.0f}")
    print(f"{len(list(D.glob('[0-9]*.png')))} pictures in {D}" + (f"; {len(miss)} still missing, first {miss[:10]}" if miss else ""))
    if a.mp4:
        have = [f for f in range(f0, f1 + 1, a.every) if (D / f"{f:04d}.png").exists()]
        with tempfile.TemporaryDirectory(dir=O) as t:
            last = None
            for i, f in enumerate(range(f0, f1 + 1, a.every), 1): last = D / f"{f:04d}.png" if f in set(have) else last; last and os.symlink(last.resolve(), pathlib.Path(t) / f"{i:04d}.png")
            s = ["-ss", f"{(f0 - 1) / FPS:.4f}", "-i", a.sound] if a.sound else []; subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", f"{FPS}/{a.every}", "-i", str(pathlib.Path(t) / "%04d.png"), *s, "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", *(["-c:a", "aac", "-b:a", "256k", "-shortest"] if a.sound else []), "-movflags", "+faststart", a.mp4], check=True); print(a.mp4, f"{pathlib.Path(a.mp4).stat().st_size / 1e6:.1f} MB, {len(have)} of {len(range(f0, f1 + 1, a.every))} pictures")
    sys.exit(bool(miss) and not a.mp4)
if __name__ == "__main__": main()
