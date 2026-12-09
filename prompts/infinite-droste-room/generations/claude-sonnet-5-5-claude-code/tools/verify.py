"""Measured checks for the film: portal seams, loop closure, black frames, determinism, errors.

  python tools/verify.py            writes out/verify.json and prints a summary
"""
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from film import film, grab  # noqa: E402

W, H = 1280, 720


def img(page, t):
    return np.asarray(Image.open(io.BytesIO(grab(page, t))).convert("RGB"), dtype=np.int16)


def diff(a, b):
    d = np.abs(a - b)
    return {"mean": round(float(d.mean()), 4), "p999": float(np.percentile(d, 99.9)), "over16_pct": round(float((d.max(axis=2) > 16).mean() * 100), 4)}


def main():
    Path("out").mkdir(exist_ok=True)
    report = {}
    with film(W, H) as (page, errors):
        switches = page.evaluate("window.__film.switches")
        report["switch_times_s"] = [round(s, 4) for s in switches]

        # 1. same instant, drawn through the glass vs drawn directly
        seams = []
        for k, s in enumerate(switches):
            page.evaluate(f"window.__film.force({k})")
            through = img(page, s)
            page.evaluate(f"window.__film.force({k + 1})")
            direct = img(page, s)
            page.evaluate("window.__film.force(null)")
            seams.append({"t": round(s, 3), **diff(through, direct)})
            Image.fromarray(np.clip(np.abs(through - direct) * 8, 0, 255).astype(np.uint8)).save(f"out/seam{k}.png")
        report["seam_same_instant"] = seams

        # 2. frame-to-frame change across each pass, against the frames either side
        steps = []
        for s in switches:
            first = round(s * 60) - 3
            frames = [img(page, (first + i) / 60) for i in range(7)]
            d = [round(float(np.abs(frames[i + 1] - frames[i]).mean()), 3) for i in range(6)]
            steps.append(d)
        report["frame_steps_around_passes"] = steps

        # 3. the loop
        a, b, c = img(page, 44.0 + 59 / 60), img(page, 0), img(page, 1 / 60)
        report["loop"] = {"t0_vs_t45": diff(img(page, 0), img(page, 45)), "last_to_first": diff(a, b)["mean"], "first_to_second": diff(b, c)["mean"]}

        # 4. no black frames, no dead frames: every quarter second
        lum, dark, spread = [], [], []
        for i in range(180):
            f = img(page, i * 0.25)
            g = f.mean(axis=2)
            lum.append(float(g.mean()))
            dark.append(float((g < 6).mean()))
            spread.append(float(g.std()))
        report["frames_sampled"] = 180
        report["darkest_mean_luma"] = round(min(lum), 2)
        report["darkest_at_s"] = int(np.argmin(lum)) * 0.25
        report["max_near_black_pct"] = round(max(dark) * 100, 2)
        report["flattest_frame_std"] = round(min(spread), 2)

        # 5. determinism: revisit a time after jumping elsewhere
        x = grab(page, 13.37)
        for t in (40.2, 2.0, 27.9):
            grab(page, t)
        y = grab(page, 13.37)
        d = np.abs(np.asarray(Image.open(io.BytesIO(x)).convert("RGB"), np.int16) - np.asarray(Image.open(io.BytesIO(y)).convert("RGB"), np.int16)).max(axis=2)
        report["revisit"] = {"pixels_differing": int((d > 0).sum()), "max_difference": int(d.max())}
        report["console_errors"] = errors

    Path("out/verify.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
