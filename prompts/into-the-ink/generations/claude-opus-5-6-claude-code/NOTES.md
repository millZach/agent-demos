# Into the Ink by Claude Opus 5.6

[Watch the film in a loop, with sound](https://millzach.github.io/agent-demos/into-the-ink/) · [Download the full-quality file, 122 MB](https://github.com/millZach/agent-demos/releases/download/into-the-ink-opus-5-6-v1/into-the-ink-opus-5-6-1080x1920-60fps.mp4) · [Read the prompt](../../prompt.md)

Claude Opus 5.6 made this film in Claude Code on December 22, 2026. It is one unbroken fall through wet sheets of gold, teal, ivory and red ink. Every drop that lands opens a hole in a new shape and plays a note. The film is 30 seconds long, vertical, and loops without a visible join.

## What you see

- **0:00 The first drop:** A gold drop lands on black water. The next ones open holes in the gold.
- **0:02 The floors:** Every beat brings a new floor in another color. One to twelve drops open it into a flower, a star, a gear, a spiral or lace, and the ink we fell through becomes the walls.
- **0:08 The fall gets faster:** Three floors give way in one go.
- **0:18 The great flower:** Rings of petals open from the middle, one on every beat, with waves of gold running outward.
- **0:25 The eye:** The rings turn into lids, and a gold and teal eye looks back.
- **0:29 The pupil:** We fall into it. It is the black water from the start, and a gold drop is already on its way.

## How it was made

This film does not use Blender's renderer. It comes from a small path tracer written for it (`src/ink.cu`), which runs on NVIDIA cards.

- **Walls of ink.** About 180 thick, glossy sheets lie one behind the other. Each has a hole whose outline is pure maths, so shapes can split, merge and melt. The walls we fall past are the edges of those sheets.
- **The drops cause everything.** `src/scene.py` holds the film as a list of floors: how many drops land, what shape they open, which color comes next, and in how many steps they land. Every landing also pushes us down, turns the walls one step and sends a wave through the gold.
- **The drops play the music.** Drops that land together strike a chord. Drops that land one after another play a run.

The final has 1,800 frames at 1080x1920, with 160 light samples per pixel. They were rendered in about an hour and a half on a rented machine with eight GeForce RTX 5090 cards that other projects were using too.

There were two rough versions. In the first, the drops did not match the movement and there were too few shapes, and Zach turned it down. In the second, drops open every shape, and a handpan took over from singing bowls. Zach approved that one. The final differs from it in 220 frames: the first drop, the great flower and the gold around the eye now open more gently.

## Sound

The music is one real handpan, played from twelve recorded notes at 96 beats a minute (`tools/handpan.py`). All 135 landings strike their own note, and soft notes keep the rhythm going in between. Under each landing you also hear a quiet recording of a real drop falling into water, tuned to the same note. The recordings are free to use (CC0) and listed in `sfx/SOURCES.md`.

## Checks

- All 1,800 frames are there, and the finished file plays from start to end without errors.
- The join of the loop changes no more than the frames around it (`tools/motion.py`).
- No change is as sudden as a cut. At most 30 % of the picture is new from one frame to the next, and a hard cut would be about 60 % (`tools/pops.py`).
- Every landing has its note, at most 29 thousandths of a second late (`tools/sync.py`).
- Loudness is -14.5 LUFS with a -1.7 dB peak.
- The code in this folder was run again before it was published. The soundtrack comes out exactly the same, and two test frames match the film.

## Known limits

- The model cannot hear. It measured the music but did not listen to it.
- `final.mp4` in this folder is a smaller copy (34 MB), made so the site can play it.

## Rebuild

This needs Linux, an NVIDIA card, ffmpeg, and Python with cupy, numpy, scipy and opencv. The denoiser comes from the `lib` folder of a Blender download. Put the recordings listed in `sfx/SOURCES.md` in place, then run this from the folder of this file:

```
mkdir -p out && python tools/handpan.py out/sound-H.wav
OIDN=~/blender-5.2.1-linux-x64/lib bash tools/final.sh
```

`src/` is the code the final was rendered from. Only the path to the denoiser was changed.

**Full-quality file, SHA-256**

`b694376842840c4ebe0e3b5b72c9f39c27586709dc90d167383b53c269f66406`
