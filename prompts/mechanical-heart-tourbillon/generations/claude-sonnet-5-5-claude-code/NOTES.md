# claude-sonnet-5-5 (claude-code) — Build Notes

- **Prompt:** [`mechanical-heart-tourbillon`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-09`

A 25 s, 1080×1350, 60 fps Blender Cycles film built entirely in Python. The picture and the
soundtrack run off one clock (`timing.py`).

## Rebuild and render

The source files stay with the run; this folder holds the film, a contact sheet and these notes.

    blender -b --factory-startup -P build.py                  # writes final.blend
    blender -b final.blend -P render_final.py -- --out frames # 1500 frames, resumable
    python audio.py                                           # audio.wav
    ./encode.sh                                               # final.mp4, contact-sheet.png, target.png

`final.blend` is self-contained: all animation is baked to keyframes and every material is
procedural, so it renders with Blender 5.2.1 and `render_final.py` alone.

## Tempo

The heart runs at 60 BPM, ramps to 120 BPM from 16.4 s to 17.5 s, and settles back to 60 from
21.4 s. The escapement ticks twice per heartbeat, on "lub" and on "dub", so it beats 120 times a
minute at rest. That is how "a tourbillon beating at 120 BPM" and "settling into 60 BPM" are both
true. The first lub is on frame 1.

## Mechanism

| Part | Motion |
| --- | --- |
| Outer cage | one turn per 48 ticks, about the vertical axis |
| Inner cage | twice the outer cage, about the horizontal axis |
| Drive pinion | 12 teeth rolling on a fixed 24-tooth crown wheel |
| Chapter ring | turns opposite the inner cage, on three 14-tooth idlers in a 96-tooth ring |
| Escape wheel | 20 teeth, steps 9° per tick |
| Pallet fork | follows the balance wheel's impulse pin |

Gears are involute profiles with their tooth phase solved from the mating wheel.

## Two camera tricks

- **Into the valve.** The chamber is a separate set. A Ray Portal disk inside the iris shows it,
  and the camera moves to the chamber as it crosses the disk, so the dive reads as one shot.
- **Back to the heart (16.35 s).** The chamber ends on a 3× copy of the same tourbillon. The cut
  to the real one is matched on position, lens and cage angle.

## Sound

Synthesized in `audio.py`: sub-bass lub-dub, a three-part click per escapement tick, hinge and
crystal foley, valve whooshes and a hall reverb inside the chamber. Mixed to −16 LUFS.

## Checks

`blender -b final.blend -P checks.py -- containment overlap camera`

- No movement part reaches past the inner shell.
- 47 moving-part pairs sampled at 78 frames: none intersect. The hairspring, chamber pistons,
  atria and the 3× copy are not in that list.
- Closest the camera comes to any surface: 0.095 units (near clip 0.012).

## Critique rounds

Four rounds of self-review on rendered stills, then two rounds by a separate Claude Sonnet 5.5
(xhigh) agent that had not built the scene, judging stills against the prompt.

## Where it falls short

- The crystal window lifts into the lower frame for about half a second near 4.7 s.
- A cage rim sweeps close past the lens near 5.6 s and blurs most of the frame for about 0.15 s.
- The gear chamber reads as a deep ring tunnel more than as a cathedral.
- Nobody has watched the motion play. It was checked numerically, on stills, by a frame-to-frame
  difference scan of the final file and by looking at consecutive frames.

## Render

All 1,500 frames were rendered on a Google Colab G4 (NVIDIA RTX PRO 6000 Blackwell Server
Edition): Cycles with OptiX, up to 128 samples (adaptive), OpenImageDenoise on the GPU, motion
blur and AgX. It took 74.5 min, about 3 s a frame.

`final.mp4` is H.264 (yuv420p, BT.709) with 256 kbit/s AAC: 25.000 s, 36.2 MB, −15.9 LUFS,
true peak −2.5 dB. The difference scan of the finished file finds one isolated jump, the intended
match cut at 16.35 s, and no black frames.
