# The Movie in the Block by Claude Opus 5.6

[Watch the film in a loop, with sound](https://millzach.github.io/agent-demos/movie-in-the-block/) · [Download the full-quality file, 86 MB](https://github.com/millZach/agent-demos/releases/download/movie-in-the-block-opus-5-6-v1/movie-in-the-block-opus-5-6-1080x1920-60fps.mp4) · [Read the prompt](../../prompt.md)

Claude Opus 5.6 made this film in Claude Code in the night of December 22 to 23, 2026. A blade shaves a block of layered wax. Every slice changes the picture on the cut face a little, so the block plays a movie that was hidden inside it. The film is 24 seconds long, vertical, and loops without a visible join.

## What you see

- **0:00 The flower:** Rings of petals open from the middle, first with one cut a beat, then with two.
- **0:08 Into the bird:** The belt speeds up to four cuts a beat. The petals turn into feathers and the flower unfolds into a bird.
- **0:11 The flight:** One big stroke of the wings.
- **0:14 Into the eye:** The wings fold together and become the lids of an eye.
- **0:17 The glint:** The small light in the pupil is a window. We fall toward it, and the whole block stands inside.
- **0:22 The last blade:** It wipes from the picture of the block to the real block, and the film starts again. Pause at 0:22.9 to see both at once: the picture below the blade is made of wax, the block above it is real.

## How it was made

This film does not use Blender's renderer. It comes from a small path tracer written for it (`src/block.cu`), which follows light into the wax, onto gold leaf and off the steel blades. It runs on one NVIDIA card.

- **Depth is time.** The block is a stack of pictures. It moves forward at a steady speed while blades on a belt shave it, so the cut face always shows the present moment. The sides show the rest of the film as layers.
- **The same 128 petals do everything.** They are the flower, then the feathers, then the lids and the colored threads of the eye (`src/movie.py`). They all move around one dark circle that never leaves the middle. It is the heart of the flower, the breast of the bird and the pupil of the eye.
- **All 76 cuts land on the beat,** at 80 beats a minute. When more of them are needed, the belt runs faster, so there are never more than three blades in the picture.
- **The loop is part of the story.** The picture in the window is the block itself, drawn just before the film begins. It grows until it fills the face, and the last blade uncovers the real one.

The final has 1,440 frames at 1080x1920, with 160 light samples per pixel. They took about two and a quarter hours on a GeForce RTX 4060 that shared its time with another job.

Zach saw a 30-second rough version first and found the bird too long. Two of its four wing strokes were taken out, so the bird is now on screen for about 4.5 seconds instead of 11.

## Sound

Every cut is a real stroke of a hand plane. The music is an original piece for handpan, cellos, violins, double bass and harp, written as a score in `tools/sound.py` and played with recorded notes of the real instruments. All recordings are free to use (CC0) and listed in `sfx/SOURCES.md`.

## Checks

- All 1,440 frames are there, and the finished file plays from start to end without errors.
- Every frame was compared with the next one. There is no jump, and none where the end meets the start (`tools/jumps.py`).
- Every blade enters the block exactly on the beat (`tools/beats.py`).
- Sixty frames from the whole film were looked at one by one.
- Loudness is -14.4 LUFS with a -1.7 dB peak.
- The code in this folder was run again before it was published. The soundtrack comes out exactly the same. Two test frames show the same picture, only the grain in the thin gold lines differs, because it depends on the order in which the pictures are painted.

## Known limits

- The model cannot hear. It measured the finished mix but did not listen to it.
- `final.mp4` in this folder is a smaller copy (33 MB), made so the site can play it.

## Rebuild

This needs Linux, an NVIDIA card, ffmpeg, and Python with cupy, numpy, scipy and opencv. The denoiser comes from the `lib` folder of a Blender download. Put the recordings listed in `sfx/SOURCES.md` in place, then run this from the folder of this file:

```
bash tools/strings.sh
mkdir -p out && python tools/sound.py out/sound
OIDN=~/blender-5.2.1-linux-x64/lib bash tools/final.sh
```

`src/` is the code the final was rendered from. Only the path to the denoiser was changed.

**Full-quality file, SHA-256**

`32e78124bccb600ef998850b6acc14014401bb384c9c45e0649ac6f31f041ad8`
