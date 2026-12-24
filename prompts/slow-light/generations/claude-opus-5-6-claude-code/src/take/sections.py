"""The film in sections. Each loads only what its stretch of our way shows, so that a scene stays small. Both ends belong to the section; neighbours share LAP pictures, which take/join.py fades into one another.
Pictures are numbered from 1, picture n shows film time (n - 1) / FPS. FPS is 30 (750 pictures), or 60 (1500) with --fps 60 behind film.py, join.py, bones.py, margin.py, unseen.py, or with SL_FPS=60 in front of any script.
At 60 every section begins and ends at the same moment as at 30: picture 2n - 1 shows what picture n of the slower film shows, and neighbours share 15 pictures instead of 8, the same quarter of a second.
Import this before plan and path: they read SL_FPS."""
import os, sys
if "--fps" in sys.argv: os.environ["SL_FPS"] = sys.argv[sys.argv.index("--fps") + 1]
FPS = int(os.environ.get("SL_FPS", 30)); K = FPS // 30; FRAMES = 750 * K; TILE = 16
if FPS not in (30, 60): raise SystemExit(f"30 or 60 pictures a second, not {FPS}")
def number(n): return K * (n - 1) + 1                                                    # picture n of the film at 30 a second -> the picture of this film that shows the same moment
def seconds(f): return (f - 1) / FPS
CUTS = (200, 312, 426, 532, 616); _LAP = 8; LAP = number(_LAP)                           # at 30: last pictures of the sections: 6.6 s we walk, 10.4 the foot of the gap, 14.2 after the blow, 17.7 on our way again, 20.5 at the rim
SECTIONS = {n: (number(a), number(b)) for n, a, b in zip("ABCDEF", (1, *(c - _LAP + 1 for c in CUTS)), (*CUTS, 750))}; SECTIONS["F"] = (SECTIONS["F"][0], FRAMES)
SECTIONS["R"] = (number(397), number(565))                                                # drawn again on 23 December: from 13.2 s, before our eyes turn to the right, to 18.8 s, when they are back on the way; take/repair.py fades it into the finished film
def section(frames):
    """The section that holds all these frames; None if there is none."""
    a, b = min(frames), max(frames); return next((n for n, (f0, f1) in SECTIONS.items() if f0 <= a and b <= f1), None)
if __name__ == "__main__":
    print(f"{FPS} pictures a second, {FRAMES} in all, neighbours share {LAP}")
    for n, (a, b) in SECTIONS.items(): print(f"{n}: frames {a} to {b} ({seconds(a):.2f} to {seconds(b):.2f} s), {b - a + 1} frames")
